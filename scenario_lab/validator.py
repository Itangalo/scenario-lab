"""Scenario validator."""

from pathlib import Path
from typing import List, Set, Any, Tuple
import re
import ast
import operator
from datetime import datetime
from .models import Scenario
from .loader import load_scenario
from .model_audit import collect_model_hygiene_warnings


class ValidationResult:
    def __init__(self, errors: List[str] = None, warnings: List[str] = None):
        self.errors = errors or []
        self.warnings = warnings or []

    @property
    def is_valid(self) -> bool:
        return len(self.errors) == 0


# Helper functions

_TEMPLATE_SYNTAX_RE = re.compile(r"\{\{.*?\}\}|\{%.*?%\}|\{#.*?#\}", re.DOTALL)


def strip_template_expressions(text: str) -> str:
    """Remove Jinja expressions before scanning prose for metric references.

    Identifiers inside a template expression belong to a different namespace:
    `{{ store.sum('measures', 'cost_per_turn') }}` names a store column, not a
    metric, and reading it as one reports an error for correct text. Each
    namespace is checked by the validator that owns it -- store references by
    `validate_store`, metric references here.
    """
    return _TEMPLATE_SYNTAX_RE.sub(" ", text)


def extract_metric_references(text: str) -> Set[str]:
    """Extract metric ID references from text.

    Looks for patterns like:
    - metric_name
    - Common metric naming patterns (lowercase with underscores)
    """
    # Match words that look like metric IDs (lowercase_with_underscores)
    # This is a heuristic - we'll check against actual metric IDs
    pattern = r'\b([a-z][a-z0-9_]*)\b'
    potential_refs = set(re.findall(pattern, text))
    return potential_refs


def is_static_probability(prob_str: str) -> bool:
    """Check if probability is static (e.g., '10 procent per runda')."""
    # Check for common static patterns
    static_patterns = [
        r'\d+\s*%',  # "10%"
        r'\d+\s*procent',  # "10 procent"
        r'\d+\s*percent',  # "10 percent"
        r'0\.\d+',  # "0.1"
    ]

    for pattern in static_patterns:
        if re.search(pattern, prob_str.lower()):
            return True
    return False


def parse_static_probability(prob_str: str) -> float:
    """Parse static probability string to float [0, 1]."""
    # Extract number
    match = re.search(r'(\d+(?:\.\d+)?)', prob_str)
    if not match:
        return 0.0

    value = float(match.group(1))

    # If it looks like a percentage, convert to [0, 1]
    if '%' in prob_str or 'procent' in prob_str.lower() or 'percent' in prob_str.lower():
        value = value / 100.0

    # If already decimal, use as-is
    if 0 <= value <= 1:
        return value

    # If > 1, assume percentage
    if value > 1:
        return value / 100.0

    return value


class SafeExpressionEvaluator(ast.NodeVisitor):
    """AST-based safe expression evaluator for probability formulas.

    Allows only:
    - Arithmetic operators: +, -, *, /, //, %, **
    - Comparison operators: <, <=, >, >=, ==, !=
    - Boolean operators: and, or, not
    - Functions: min(), max()
    - Literals: numbers
    - Variables: metric names from context

    Rejects:
    - Imports, attribute access, subscripting
    - Assignments, control flow
    - Function definitions
    - Any other potentially dangerous operations
    """

    # Allowed operators
    ALLOWED_OPS = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
        ast.USub: operator.neg,
        ast.UAdd: operator.pos,
    }

    ALLOWED_COMPARISONS = {
        ast.Lt: operator.lt,
        ast.LtE: operator.le,
        ast.Gt: operator.gt,
        ast.GtE: operator.ge,
        ast.Eq: operator.eq,
        ast.NotEq: operator.ne,
    }

    ALLOWED_BOOL_OPS = {
        ast.And: lambda x, y: x and y,
        ast.Or: lambda x, y: x or y,
    }

    ALLOWED_FUNCTIONS = {
        'min': min,
        'max': max,
    }

    def __init__(self, context: dict):
        """Initialize evaluator with variable context.

        Args:
            context: Dict mapping variable names to values
        """
        self.context = context

    def eval(self, expression: str) -> Any:
        """Evaluate an expression safely.

        Args:
            expression: String expression to evaluate

        Returns:
            Result of evaluation

        Raises:
            ValueError: If expression contains unsafe operations
            SyntaxError: If expression has invalid syntax
        """
        try:
            tree = ast.parse(expression, mode='eval')
        except SyntaxError as e:
            raise SyntaxError(f"Invalid syntax in expression: {e}")

        return self.visit(tree.body)

    def visit_BinOp(self, node):
        """Handle binary operations (+, -, *, /, etc.)."""
        op_type = type(node.op)
        if op_type not in self.ALLOWED_OPS:
            raise ValueError(f"Operation {op_type.__name__} not allowed")

        left = self.visit(node.left)
        right = self.visit(node.right)
        op_func = self.ALLOWED_OPS[op_type]

        return op_func(left, right)

    def visit_UnaryOp(self, node):
        """Handle unary operations (-, +)."""
        op_type = type(node.op)
        if op_type not in self.ALLOWED_OPS:
            raise ValueError(f"Unary operation {op_type.__name__} not allowed")

        operand = self.visit(node.operand)
        op_func = self.ALLOWED_OPS[op_type]

        return op_func(operand)

    def visit_Compare(self, node):
        """Handle comparison operations (<, >, ==, etc.)."""
        left = self.visit(node.left)

        for op, comparator in zip(node.ops, node.comparators):
            op_type = type(op)
            if op_type not in self.ALLOWED_COMPARISONS:
                raise ValueError(f"Comparison {op_type.__name__} not allowed")

            right = self.visit(comparator)
            op_func = self.ALLOWED_COMPARISONS[op_type]

            if not op_func(left, right):
                return False
            left = right

        return True

    def visit_BoolOp(self, node):
        """Handle boolean operations (and, or)."""
        op_type = type(node.op)
        if op_type not in self.ALLOWED_BOOL_OPS:
            raise ValueError(f"Boolean operation {op_type.__name__} not allowed")

        op_func = self.ALLOWED_BOOL_OPS[op_type]
        values = [self.visit(value) for value in node.values]

        result = values[0]
        for value in values[1:]:
            result = op_func(result, value)

        return result

    def visit_Call(self, node):
        """Handle function calls (min, max only)."""
        if not isinstance(node.func, ast.Name):
            raise ValueError("Only simple function calls are allowed")

        func_name = node.func.id
        if func_name not in self.ALLOWED_FUNCTIONS:
            raise ValueError(f"Function '{func_name}' not allowed")

        # Evaluate arguments
        args = [self.visit(arg) for arg in node.args]

        # Call the function
        func = self.ALLOWED_FUNCTIONS[func_name]
        return func(*args)

    def visit_Name(self, node):
        """Handle variable names (metric IDs from context)."""
        var_name = node.id
        if var_name not in self.context:
            raise NameError(f"Variable '{var_name}' not defined in context")

        return self.context[var_name]

    def visit_Constant(self, node):
        """Handle numeric constants."""
        return node.value

    # Python 3.7 compatibility - ast.Num is deprecated in 3.8+
    def visit_Num(self, node):
        """Handle numeric constants (Python 3.7 compatibility)."""
        return node.n

    def generic_visit(self, node):
        """Reject any node types not explicitly handled."""
        raise ValueError(
            f"Expression contains unsupported operation: {type(node).__name__}. "
            f"Only arithmetic, comparisons, min/max functions, and variable references are allowed."
        )


def eval_probability_formula(formula: str, context: dict) -> float:
    """Safely evaluate a probability formula using AST parsing.

    Args:
        formula: Mathematical expression (may reference metrics)
        context: Dict of metric_id -> value

    Returns:
        Evaluated result as float

    Raises:
        ValueError: If formula contains unsafe operations
        SyntaxError: If formula has invalid syntax
        NameError: If formula references undefined variables

    Examples:
        >>> eval_probability_formula("10 + 5", {})
        15.0
        >>> eval_probability_formula("unemployment / 100", {"unemployment": 8.5})
        0.085
        >>> eval_probability_formula("min(unemployment, 50) / 100", {"unemployment": 60})
        0.5
    """
    evaluator = SafeExpressionEvaluator(context)
    result = evaluator.eval(formula)
    return float(result)


def eval_boolean_expression(expression: str, context: dict) -> bool:
    """Evaluate a boolean expression over metric values, safely.

    Uses the same AST-based evaluator as probability formulas, so termination
    conditions cannot execute code any more than a probability formula can.

    Args:
        expression: Expression such as "snap_election_risk >= 100"
        context: Mapping of metric id to current value

    Returns:
        The expression's truth value

    Raises:
        ValueError: If the expression is unsafe or malformed
        NameError: If it references a variable that is not a known metric
    """
    evaluator = SafeExpressionEvaluator(context)
    return bool(evaluator.eval(expression))


def is_valid_model_route(value: object) -> bool:
    """Check a configured model entry, which is a ModelRoute after loading.

    Config values are parsed into ``ModelRoute(provider, model)`` before
    validation runs, so checking them as raw strings does not work. Doing so
    had two silent consequences: single-model entries matched neither the
    ``str`` nor the ``list`` branch and were never checked at all, while every
    fallback list failed with "invalid model in fallback list" regardless of
    what it contained.

    The ``vendor/model`` shape is an OpenRouter convention, not a universal
    one: Anthropic model ids such as ``claude-sonnet-4-6`` carry no slash, so
    the check is applied per provider rather than to every route.
    """
    from .models import ModelRoute

    if isinstance(value, ModelRoute):
        if not value.provider or not value.model:
            return False
        if value.provider == "openrouter":
            return is_valid_model_string(value.model)
        return True
    if isinstance(value, str):
        # A literal that has not been through the loader.
        provider, sep, remainder = value.partition(":")
        if sep:
            if provider == "openrouter":
                return is_valid_model_string(remainder)
            return bool(provider and remainder)
        return is_valid_model_string(value)
    return False


def is_valid_model_string(model: str) -> bool:
    """Check if a bare model name follows the expected ``vendor/name`` format.

    Examples: google/gemini-3-flash-preview, qwen/qwen3-235b-a22b-2507
    """
    if not isinstance(model, str):
        return False

    # Must contain a slash
    if '/' not in model:
        return False

    parts = model.split('/')
    if len(parts) != 2:
        return False

    provider, model_name = parts

    # Both parts should be non-empty
    if not provider or not model_name:
        return False

    return True


# Validation functions

def validate_metric_references(scenario: Scenario) -> List[str]:
    """Check that all metric references are valid.

    Checks:
    - Actor descriptions reference valid metrics
    - Event conditions reference valid metrics
    - Event probabilities reference valid metrics
    - Metric rules reference valid metrics

    Returns:
        List of validation errors
    """
    errors = []
    valid_metric_ids = set(scenario.metrics.metrics.keys())

    # Check actor descriptions
    # Prose in rules and actor files may legitimately name an event as well as a
    # metric -- "once snap_election_date_announced has fired" is exactly the kind
    # of rule the events system exists to support. Check against both, or such a
    # rule cannot be written using the event's own id.
    # Event group ids are legitimate references too: a member's condition names
    # the family that resolves it, and that family is not itself an event.
    group_ids = {group.id for group in getattr(scenario.config, "event_groups", []) or []}
    # Declared store tables and columns are identifiers too, and a rule that
    # explains a charge naturally names the column it is computed from
    # ("the `cost_per_turn` column added up"). Reading those as metric
    # references reports an error for correct text. They are checked against
    # the schema by validate_store.
    store_names: set[str] = set()
    store_schema = getattr(scenario.config, "store", None)
    if store_schema:
        for table_name, table in store_schema.tables.items():
            store_names.add(table_name)
            store_names.update(table.columns)
    valid_identifiers = (
        set(valid_metric_ids) | {event.id for event in scenario.events} | group_ids | store_names
    )

    for actor_id, actor in scenario.actors.items():
        text = f"{actor.short_description} {actor.long_description}"
        referenced_metrics = extract_metric_references(text)

        # Only flag if the reference looks like a metric ID AND exists in our metrics
        for metric in referenced_metrics:
            # Skip common English words that aren't metrics
            if metric in ['the', 'a', 'an', 'and', 'or', 'to', 'of', 'in', 'for', 'on', 'with', 'as', 'by', 'at', 'from', 'is', 'are', 'be', 'has', 'have', 'will', 'can', 'may']:
                continue
            # Only check metrics that could plausibly be metric IDs (contain underscore or match a known metric pattern)
            if '_' in metric or metric in valid_identifiers:
                if metric not in valid_identifiers:
                    errors.append(
                        f"Actor '{actor_id}' may reference unknown metric or event '{metric}'"
                    )

    # Check events
    for event in scenario.events:
        # Check conditions - look for metric-like patterns. Conditions may name
        # other events as well as metrics: a gated event whose condition is
        # "open if cyber_recon_wave occurred in the previous 3 turns" is exactly
        # the kind of precursor/escalation pair the events system supports, and
        # checking against metrics alone would make it unwritable.
        referenced_metrics = extract_metric_references(event.condition)
        for metric in referenced_metrics:
            if '_' in metric and metric not in valid_identifiers:
                errors.append(
                    f"Event '{event.id}' condition references unknown metric or event '{metric}'"
                )

        # Eligibility gates are evaluated by Python, so their identifiers must
        # be metrics, regime flags or `turn` (events cannot be expressed), the
        # expression must parse, and it must evaluate against the starting
        # values in turn 1.
        if event.eligible:
            gate_metrics = extract_metric_references(event.eligible)
            allowed_gate_names = valid_metric_ids | {"is_fast", "is_plateau", "is_rlvr_limited", "turn"}
            for metric in gate_metrics:
                if '_' in metric and metric not in allowed_gate_names:
                    errors.append(
                        f"Event '{event.id}' eligibility gate references unknown "
                        f"metric '{metric}' (gates may only reference metrics)"
                    )
            try:
                from .models import build_expression_env

                eval_boolean_expression(event.eligible, build_expression_env(scenario, turn=1))
            except (NameError, ValueError, TypeError, SyntaxError, ZeroDivisionError) as exc:
                errors.append(
                    f"Event '{event.id}' eligibility gate '{event.eligible}' could not be "
                    f"evaluated against starting values: {exc}"
                )

        # Check probability formulas - only if it looks like a formula (not natural language or static)
        if not is_static_probability(event.probability) and is_formula_probability(event.probability, valid_metric_ids):
            referenced_metrics = extract_metric_references(event.probability)
            for metric in referenced_metrics:
                # Skip mathematical keywords
                if metric in ['min', 'max', 'abs']:
                    continue
                if metric not in valid_metric_ids:
                    errors.append(f"Event '{event.id}' probability references unknown metric '{metric}'")

    # Check metric rules for cross-references
    if scenario.metric_rules:
        referenced_metrics = extract_metric_references(
            strip_template_expressions(scenario.metric_rules)
        )
        for metric in referenced_metrics:
            if '_' in metric and metric not in valid_identifiers:
                errors.append(
                    f"Metric rules reference unknown metric or event '{metric}'"
                )

    return errors


_TURN_EQUALS_RE = re.compile(r"\bturn\s*==\s*(\d+)\b")


def validate_turn_gates(scenario: Scenario) -> List[str]:
    """Warn when an eligibility gate pins `turn ==` a turn the run never reaches.

    Such a clause can never be true, which usually means the gate was written
    for a different max_turns. Only literal `turn == N` is checked.
    """
    warnings: List[str] = []
    max_turns = scenario.config.max_turns
    for event in scenario.events:
        if not event.eligible:
            continue
        for match in _TURN_EQUALS_RE.finditer(event.eligible):
            value = int(match.group(1))
            if value < 1 or value > max_turns:
                warnings.append(
                    f"Event '{event.id}' eligibility gate names turn {value}, "
                    f"outside 1..{max_turns}; that clause can never be true"
                )
    return warnings


def is_formula_probability(prob_str: str, valid_metrics: Set[str]) -> bool:
    """Check if probability string looks like a mathematical formula.

    A formula is:
    - Contains only metric IDs, numbers, and operators
    - No complex natural language

    Examples of formulas:
    - "unemployment / 100"
    - "2 * unemployment / 100"
    - "min(unemployment, 50) / 100"

    Examples of natural language (not formulas):
    - "Double the value of unemployment, in percent"
    - "15 percent rounds 1-2, 10 percent rounds 3-4"
    """
    # If it contains words like "the", "of", "value", "round", it's natural language
    natural_language_words = ['the', 'of', 'value', 'round', 'double', 'triple', 'half', 'twice']
    for word in natural_language_words:
        if re.search(rf'\b{word}\b', prob_str.lower()):
            return False

    # If it contains metric IDs and math operators, it's likely a formula
    # Extract all word-like tokens
    tokens = re.findall(r'\b[a-z_][a-z0-9_]*\b', prob_str.lower())

    # Check if all tokens are either metrics or math functions
    math_functions = {'min', 'max', 'abs'}
    for token in tokens:
        if token not in valid_metrics and token not in math_functions:
            # Unknown token - probably natural language
            return False

    # If we got here, it looks like a formula
    return True


def validate_event_probabilities(scenario: Scenario) -> Tuple[List[str], List[str]]:
    """Validate that probability formulas are evaluable.

    Checks:
    - Static probabilities are in valid format
    - Formulas are valid Python expressions
    - Natural language descriptions are accepted (LLM will interpret)

    Returns:
        Tuple of (errors, warnings)
    """
    errors = []
    warnings = []
    valid_metric_ids = set(scenario.metrics.metrics.keys())

    # Regime-flag gates (is_fast etc.) resolve from the run's starting context.
    # Without a draw they are all 0, so a flag gate in a scenario that no longer
    # takes draws would silently make the event permanently ineligible.
    if not scenario.config.requires_initial_state and "REGIME:" not in (
        scenario.context or ""
    ):
        _FLAG_RE = re.compile(r"\bis_(?:fast|plateau|rlvr_limited)\b")
        for event in scenario.events:
            if event.eligible and _FLAG_RE.search(event.eligible):
                warnings.append(
                    f"Event '{event.id}' gate references a regime flag "
                    f"(is_fast/is_plateau/is_rlvr_limited) but the scenario runs "
                    "without starting-state draws – the gate will always be false"
                )

    for event in scenario.events:
        prob = event.probability

        # Check if it's a static probability (e.g., "10 percent", "5%", "0.1")
        if is_static_probability(prob):
            try:
                value = parse_static_probability(prob)
                if not 0 <= value <= 1:
                    errors.append(f"Event '{event.id}' static probability {value} outside valid range [0, 1]")
                elif value < 0.001:
                    warnings.append(f"Event '{event.id}' has very low probability ({value:.1%})")
            except Exception as e:
                # If it fails to parse but has "percent" in it, it might be natural language
                if 'percent' in prob.lower() or '%' in prob:
                    # Skip - LLM will interpret
                    continue
                errors.append(f"Event '{event.id}' has unparseable probability: {e}")
            continue

        # Check if it looks like a formula (vs. natural language)
        if not is_formula_probability(prob, valid_metric_ids):
            # Natural language - LLM will interpret, skip validation
            continue

        # It's a formula - validate it
        try:
            # Create test context with sample metric values (50 for all)
            test_context = {m_id: 50.0 for m_id in valid_metric_ids}

            # Try to evaluate
            result = eval_probability_formula(prob, test_context)

            # Check result is valid
            if not isinstance(result, (int, float)):
                errors.append(f"Event '{event.id}' probability formula doesn't return a number")
            elif result < 0:
                errors.append(f"Event '{event.id}' probability formula returns negative value: {result}")
            elif result > 1:
                # Could be percentage - warn but don't error
                warnings.append(f"Event '{event.id}' probability formula returns value > 1: {result} (remember to use 0-1 range, not 0-100)")

        except NameError as e:
            # Likely undefined metric reference
            errors.append(f"Event '{event.id}' probability formula references undefined metric: {e}")
        except SyntaxError as e:
            errors.append(f"Event '{event.id}' has invalid probability formula syntax: {e}")
        except Exception as e:
            errors.append(f"Event '{event.id}' probability formula error: {e}")

    return errors, warnings


def validate_llm_config(scenario: Scenario) -> Tuple[List[str], List[str]]:
    """Validate LLM configuration.

    Checks:
    - Model strings follow OpenRouter format
    - Temperature is in valid range [0, 2]
    - Max tokens is reasonable (> 100, < 100000)
    - Model-scoped limit floors are in range and referenced by some task

    Returns:
        (errors, warnings) – hard config mistakes are errors; entries that
        would silently do nothing or look unintended are warnings.
    """
    errors: List[str] = []
    warnings: List[str] = []
    config = scenario.config.llm

    # Validate temperature
    if not 0 <= config.temperature <= 2:
        errors.append(f"Temperature {config.temperature} outside valid range [0, 2]")

    # Validate max_tokens
    if config.max_tokens < 100:
        errors.append(f"max_tokens {config.max_tokens} is too low (minimum 100)")
    elif config.max_tokens > 100000:
        errors.append(f"max_tokens {config.max_tokens} is unusually high (maximum 100000)")

    # Validate probability sampling
    if not isinstance(config.probability_samples, int) or config.probability_samples < 1:
        errors.append(
            f"probability_samples {config.probability_samples!r} must be an integer >= 1"
        )
    elif config.probability_samples > 10:
        errors.append(
            f"probability_samples {config.probability_samples} is unusually high (maximum 10); "
            "each sample repeats the full events call"
        )

    # Validate the per-call wall-clock deadline
    timeout = getattr(config, "call_timeout_seconds", 300)
    if not isinstance(timeout, int) or timeout < 10:
        errors.append(
            f"llm.call_timeout_seconds {timeout!r} must be an integer >= 10 seconds"
        )
    elif timeout > 3600:
        errors.append(
            f"llm.call_timeout_seconds {timeout} is unusually high (maximum 3600); "
            f"a single call blocking for an hour will stall a whole batch"
        )

    # Validate emergent events policy
    emergent = scenario.config.emergent_events
    if not isinstance(emergent.max_per_turn, int) or emergent.max_per_turn < 1:
        errors.append(
            f"emergent_events.max_per_turn {emergent.max_per_turn!r} must be an integer >= 1"
        )
    elif emergent.max_per_turn > 5:
        errors.append(
            f"emergent_events.max_per_turn {emergent.max_per_turn} is unusually high (maximum 5)"
        )
    if not isinstance(emergent.max_probability, (int, float)) or not 0 < emergent.max_probability <= 1:
        errors.append(
            f"emergent_events.max_probability {emergent.max_probability!r} must be in (0, 1]"
        )
    if not isinstance(emergent.track_unfired, bool):
        errors.append(
            f"emergent_events.track_unfired {emergent.track_unfired!r} must be a boolean"
        )
    if not isinstance(emergent.window_turns, int) or emergent.window_turns < 1:
        errors.append(
            f"emergent_events.window_turns {emergent.window_turns!r} must be an integer >= 1"
        )
    elif emergent.track_unfired and emergent.window_turns > 10:
        errors.append(
            f"emergent_events.window_turns {emergent.window_turns} is unusually high "
            "(maximum 10); a development tracked that long without firing is not emerging"
        )

    # Validate per-task max_tokens overrides
    valid_tasks = {"events", "actors", "rules", "metrics", "summary", "analysis", "synthesis", "referee"}
    for task, value in config.max_tokens_by_task.items():
        if task not in valid_tasks:
            errors.append(f"max_tokens_by_task has invalid task '{task}'")
            continue
        if not isinstance(value, int):
            errors.append(f"max_tokens_by_task['{task}'] must be an integer, got {type(value).__name__}")
            continue
        if value < 100:
            errors.append(f"max_tokens_by_task['{task}']={value} is too low (minimum 100)")
        elif value > 100000:
            errors.append(f"max_tokens_by_task['{task}']={value} is unusually high (maximum 100000)")

    # Validate per-model limit floors
    from .models import LLMConfig, ModelRoute

    def _collect_route_keys(value: object) -> None:
        if isinstance(value, ModelRoute):
            configured_routes.add(LLMConfig.canonical_limit_key(value))
        elif isinstance(value, list):
            for item in value:
                _collect_route_keys(item)
        elif isinstance(value, dict):
            for item in value.values():
                _collect_route_keys(item)

    configured_routes: set[str] = set()
    for task in ["events", "actors", "rules", "metrics", "summary", "analysis", "referee"]:
        _collect_route_keys(getattr(config, task))

    for model_key, limits in config.model_limits.items():
        if model_key not in configured_routes:
            warnings.append(
                f"model_limits has entry '{model_key}' but no task is configured to use "
                f"that model – the limits apply only when selected via --model"
            )
        if limits.max_tokens is not None:
            if limits.max_tokens < 100:
                errors.append(
                    f"model_limits['{model_key}'].max_tokens={limits.max_tokens} is too low (minimum 100)"
                )
            elif limits.max_tokens > 200000:
                warnings.append(
                    f"model_limits['{model_key}'].max_tokens={limits.max_tokens} is unusually high "
                    "(maximum 200000); reasoning models legitimately need large budgets, "
                    "but check this is intended"
                )
        if limits.call_timeout_seconds is not None:
            if limits.call_timeout_seconds < 10:
                errors.append(
                    f"model_limits['{model_key}'].call_timeout_seconds "
                    f"{limits.call_timeout_seconds} must be an integer >= 10 seconds"
                )
            elif limits.call_timeout_seconds > 3600:
                warnings.append(
                    f"model_limits['{model_key}'].call_timeout_seconds "
                    f"{limits.call_timeout_seconds} is unusually high (maximum 3600); "
                    "a single call blocking for an hour will stall a whole batch"
                )

    # Validate model strings for each task
    task_fields = ["events", "rules", "metrics", "summary", "analysis", "referee"]

    for task in task_fields:
        model_value = getattr(config, task)

        if isinstance(model_value, list):
            for m in model_value:
                if not is_valid_model_route(m):
                    errors.append(f"Task '{task}' has invalid model in fallback list: '{m}'")
        elif not is_valid_model_route(model_value):
            errors.append(f"Task '{task}' has invalid model string: '{model_value}'")

    # Validate actors field (can be a route, a fallback list, or a per-actor dict)
    if isinstance(config.actors, list):
        for m in config.actors:
            if not is_valid_model_route(m):
                errors.append(f"Actors model has invalid model in fallback list: '{m}'")
    elif isinstance(config.actors, dict):
        for actor_id, model_value in config.actors.items():
            if isinstance(model_value, list):
                for m in model_value:
                    if not is_valid_model_route(m):
                        errors.append(f"Actor '{actor_id}' has invalid model in fallback list: '{m}'")

    return errors, warnings


def validate_prompt_overrides(scenario: Scenario) -> Tuple[List[str], List[str]]:
    """Validate scenario prompt overrides against the render context they get.

    Prompt overrides are Jinja templates, and Jinja renders an undefined
    variable as an empty string rather than raising. A typo, or a variable the
    prompt type does not receive, therefore produces a silently degraded prompt
    that still looks fine in the file. This check surfaces those before a run.

    Returns:
        (errors, warnings) – syntax problems are errors, unknown variables are
        warnings, since a template may legitimately define its own via ``set``.
    """
    from jinja2 import TemplateSyntaxError, meta
    from jinja2.sandbox import SandboxedEnvironment

    from .prompts import PromptBuilder

    errors: List[str] = []
    warnings: List[str] = []

    if not scenario.custom_system_prompts and not scenario.custom_user_prompts:
        return errors, warnings

    env = SandboxedEnvironment()
    builder = PromptBuilder(scenario)

    # The union of names any actor could see, so an actor-branching prompt
    # validates against the same vocabulary the renderer will supply.
    known: Set[str] = set(builder._get_system_prompt_context(None))
    for actor_id in scenario.actors:
        known |= set(builder._get_system_prompt_context(actor_id))

    for name, source in sorted(scenario.custom_system_prompts.items()):
        try:
            parsed = env.parse(source)
        except TemplateSyntaxError as exc:
            errors.append(f"system-prompts/{name}.md has invalid Jinja syntax: {exc}")
            continue

        unknown = sorted(meta.find_undeclared_variables(parsed) - known)
        if unknown:
            warnings.append(
                f"system-prompts/{name}.md references undefined variable(s) "
                f"{', '.join(unknown)}; Jinja renders these as empty text"
            )

    for name, source in sorted(scenario.custom_user_prompts.items()):
        try:
            env.parse(source)
        except TemplateSyntaxError as exc:
            errors.append(f"user-prompts/{name}.md has invalid Jinja syntax: {exc}")

    return errors, warnings


def validate_event_groups(scenario: Scenario) -> Tuple[List[str], List[str]]:
    """Validate mutually exclusive event families against the event catalogue.

    Every failure here is one that would otherwise show up as a group silently
    doing nothing: a member id that matches no event, a member claimed by two
    groups, a due turn past the end of the run. Each of those degrades the
    family back to independent dice, which is the failure the mechanism exists
    to prevent, and does so without an error at run time.

    Returns:
        (errors, warnings)
    """
    errors: List[str] = []
    warnings: List[str] = []

    groups = getattr(scenario.config, "event_groups", [])
    if not groups:
        return errors, warnings

    known = {event.id: event for event in scenario.events}
    seen_groups: set = set()
    claimed: dict = {}

    for group in groups:
        if group.id in seen_groups:
            errors.append(f"event_groups: duplicate group id '{group.id}'")
        seen_groups.add(group.id)

        for member in group.members:
            if member not in known:
                errors.append(
                    f"event group '{group.id}': member '{member}' is not an event in events.md"
                )
                continue
            if member in claimed and claimed[member] != group.id:
                errors.append(
                    f"event group '{group.id}': member '{member}' already belongs to "
                    f"group '{claimed[member]}'; a member may belong to one group only"
                )
            claimed[member] = group.id

            if known[member].can_repeat and group.resolution == "exactly_one":
                warnings.append(
                    f"event group '{group.id}': member '{member}' is repeatable, which "
                    f"sits oddly with an exactly-one family that resolves once"
                )

        for turn in group.due_turns:
            if turn < 1 or turn > scenario.config.max_turns:
                errors.append(
                    f"event group '{group.id}': due_turn {turn} is outside the run "
                    f"(1..{scenario.config.max_turns})"
                )

        if group.select_by is not None:
            for source in group.select_by.mapping:
                if source not in known:
                    warnings.append(
                        f"event group '{group.id}': select_by reads '{source}', which is "
                        f"not an event in events.md, so it can never elect anything"
                    )

    return errors, warnings


def validate_termination(scenario: Scenario) -> Tuple[List[str], List[str]]:
    """Validate termination conditions against the metrics they reference.

    A condition that cannot be evaluated is worse than none: it fires a warning
    every turn and the run silently plays out to max_turns anyway. Catching it
    here costs nothing; catching it after a paid batch costs the batch.

    Returns:
        (errors, warnings)
    """
    errors: List[str] = []
    warnings: List[str] = []

    conditions = scenario.config.termination
    if not conditions:
        return errors, warnings

    seen: set = set()
    context = {m.id: m.value for m in scenario.metrics.metrics.values()}
    context["turn"] = 1

    for condition in conditions:
        if condition.id in seen:
            errors.append(f"termination: duplicate condition id '{condition.id}'")
        seen.add(condition.id)

        try:
            eval_boolean_expression(condition.when, context)
        except Exception as exc:
            errors.append(
                f"termination['{condition.id}']: cannot evaluate \"{condition.when}\" – {exc}. "
                f"Available metrics: {', '.join(sorted(context))}"
            )
            continue

        # A condition already true at the start values would end every run at
        # turn 1, which is almost always a mistake rather than an intention.
        try:
            if eval_boolean_expression(condition.when, context):
                warnings.append(
                    f"termination['{condition.id}'] is already true at the scenario's "
                    f"starting metric values, so every run would end at turn 1"
                )
        except Exception:
            pass

    return errors, warnings


def validate_research_questions(scenario: Scenario) -> Tuple[List[str], List[str]]:
    """Validate declared research questions against what the scenario measures.

    The point of this check is to catch a question the scenario cannot answer
    before runs are spent on it: a question hinging on a metric that does not
    exist, or on an event that was never defined, will produce a confident but
    ungrounded answer during synthesis.

    Returns:
        (errors, warnings)
    """
    errors: List[str] = []
    warnings: List[str] = []

    questions = scenario.config.research_questions
    if not questions:
        return errors, warnings

    valid_metrics = set(scenario.metrics.metrics.keys())
    valid_events = {event.id for event in scenario.events if event.id}

    seen_ids: Set[str] = set()
    for rq in questions:
        if not rq.id:
            errors.append("Research question found without an id")
            continue
        if rq.id in seen_ids:
            errors.append(f"Duplicate research question id: '{rq.id}'")
        seen_ids.add(rq.id)

        if not rq.question.strip():
            errors.append(f"Research question '{rq.id}' has no question text")

        for metric_id in rq.metrics:
            if metric_id not in valid_metrics:
                errors.append(
                    f"Research question '{rq.id}' references unknown metric "
                    f"'{metric_id}' (defined metrics: {', '.join(sorted(valid_metrics)) or 'none'})"
                )

        for event_id in rq.events:
            if event_id not in valid_events:
                errors.append(
                    f"Research question '{rq.id}' references unknown event '{event_id}'"
                )

        if not rq.metrics and not rq.events:
            warnings.append(
                f"Research question '{rq.id}' names no metrics or events; "
                f"synthesis can only answer it qualitatively"
            )

    return errors, warnings


def validate_actor_sections(scenario_path: Path) -> List[str]:
    """Warn about actor-file text that `load_actor` reads and then discards.

    `load_actor` tracks one current section. `## Short description`,
    `## Long description`, `### Statements` and `### Behavioral traits` open
    one; every other heading closes the open one, and the prose beneath an
    unrecognised heading is read, matched by nothing, and dropped. Nothing
    errors, the file still looks complete, and the actor simply never learns
    what it says -- which is why five actor files across three scenarios lost
    content without anyone noticing.

    This reports the loss rather than repairing it. Folding the orphaned text
    back into the long description would change what every affected scenario
    sends its actors, and some of them have since restated that content in
    their prompt overrides, where repairing it here would say it twice.
    """
    warnings: List[str] = []
    actors_dir = scenario_path / "background" / "actors"
    if not actors_dir.is_dir():
        return warnings

    opens_a_section = (
        "## short description",
        "## long description",
        "### statements",
        "### behavioral traits",
        "### behavioural traits",
        "### traits",
    )

    for actor_file in sorted(actors_dir.glob("*.md")):
        dropped: list[tuple[str, int]] = []
        heading: str | None = None
        lines_under = 0

        for line in actor_file.read_text(encoding="utf-8").split("\n"):
            stripped = line.strip()
            lower = stripped.lower()
            if stripped.startswith("#"):
                if heading and lines_under:
                    dropped.append((heading, lines_under))
                heading = None if lower.startswith(opens_a_section) or stripped.startswith("# ") else stripped
                lines_under = 0
            elif heading and stripped:
                lines_under += 1
        if heading and lines_under:
            dropped.append((heading, lines_under))

        if dropped:
            detail = ", ".join(f"'{h}' ({n} line{'s' if n != 1 else ''})" for h, n in dropped)
            warnings.append(
                f"Actor file '{actor_file.name}': load_actor drops {len(dropped)} heading(s) "
                f"and the text under them: {detail}. It keeps only '## Short description', "
                f"'## Long description', '### Statements' and '### Behavioral traits'. "
                f"Dropped text reaches the model only if a prompt override restates it, so "
                f"check the sign-off documents before assuming any of it is in play."
            )

    return warnings


def validate_actor_references(scenario: Scenario) -> List[str]:
    """Validate that scenario.yaml actors match actor files.

    Checks:
    - All actors in config have corresponding files
    - No orphaned actor files (already in base validator)

    Returns:
        List of validation errors
    """
    errors = []

    # Check all configured actors have definitions
    for actor_id in scenario.config.actor_ids:
        if actor_id not in scenario.actors:
            errors.append(f"Actor '{actor_id}' defined in config but missing description file")

    return errors


def validate_time_config(scenario: Scenario) -> List[str]:
    """Validate start_date and time_scale.

    Checks:
    - start_date is in valid format (YYYY-MM-DD, YYYY-MM, or YYYY)
    - time_scale includes a supported unit (days/weeks/months/years)
    - max_turns doesn't exceed reasonable limits

    Returns:
        List of validation errors
    """
    errors = []

    # Validate start_date format
    start_date = scenario.config.start_date
    if start_date:
        # Accept YYYY-MM-DD, YYYY-MM, or YYYY formats
        if not re.match(r'^\d{4}(-\d{2}){0,2}$', start_date):
            errors.append(
                f"start_date '{start_date}' has invalid format "
                f"(expected YYYY-MM-DD, YYYY-MM, or YYYY)"
            )
        else:
            parts = start_date.split("-")
            try:
                if len(parts) == 1:
                    datetime.strptime(start_date, '%Y')
                elif len(parts) == 2:
                    datetime.strptime(start_date, '%Y-%m')
                else:
                    datetime.strptime(start_date, '%Y-%m-%d')
            except ValueError:
                errors.append(f"start_date '{start_date}' is not a valid date")

    time_scale = (scenario.config.time_scale or "").lower()
    if not re.search(r'\b\d+\s*(day|days|week|weeks|month|months|year|years)\b', time_scale):
        errors.append(
            f"time_scale '{scenario.config.time_scale}' is not parseable "
            f"(expected forms like '2 weeks per turn' or '6 months')"
        )

    # Validate max_turns
    if scenario.config.max_turns < 1:
        errors.append(f"max_turns must be at least 1, got {scenario.config.max_turns}")
    elif scenario.config.max_turns > 100:
        errors.append(f"max_turns {scenario.config.max_turns} exceeds reasonable limit (100)")

    return errors


def validate_event_fields(scenario_path: Path) -> List[str]:
    """Warn about `**Field:**` labels in events.md that the loader discards.

    Silent discard is this codebase's characteristic bug: the text sits in the
    file looking operative, reaches no prompt, and nothing errors. Author intent
    that must reach the model belongs in a field the parser reads or in the
    metric rules, which are sent every turn.
    """
    from .loader import collect_unknown_event_fields

    events_file = scenario_path if scenario_path.is_dir() else scenario_path.parent
    while not (events_file / "metrics.md").exists() and events_file != events_file.parent:
        events_file = events_file.parent
    events_file = events_file / "events.md"
    if not events_file.exists():
        return []

    unknown = collect_unknown_event_fields(events_file)
    if not unknown:
        return []

    labels = sorted({label for labels_ in unknown.values() for label in labels_})
    return [
        f"events.md: {len(unknown)} event(s) carry field(s) the parser discards "
        f"({', '.join(repr(label) for label in labels)}); they reach no prompt"
    ]


def validate_store(scenario: Scenario) -> Tuple[List[str], List[str]]:
    """Check every ``store.…`` reference in the scenario's own templates.

    Validating the schema is not enough. An undefined Jinja variable renders as
    empty text, so a mistyped column silently zeroes an arithmetic term and the
    rule stops applying with nothing recording it -- the same shape of failure
    as the ``model_limits`` key that matches no route, and as
    ``openweight_frontier_release``, where the correct instruction was written,
    reviewed, and never sent to anything. References are checked *to* the
    schema, not only the schema itself.
    """
    from .store import check_store_references

    errors: List[str] = []
    warnings: List[str] = []
    schema = scenario.config.store

    sources: List[Tuple[str, str]] = [("metric-rules.md", scenario.metric_rules)]
    for key, text in scenario.custom_user_prompts.items():
        sources.append((f"user-prompts/{key}.md", text))
    for key, text in scenario.custom_system_prompts.items():
        sources.append((f"system-prompts/{key}.md", text))

    referenced = False
    for where, text in sources:
        if not text:
            continue
        source_errors, source_warnings = check_store_references(schema, text, where)
        errors.extend(source_errors)
        warnings.extend(source_warnings)
        if "store." in text:
            referenced = True

    if not schema:
        return errors, warnings

    if not referenced:
        warnings.append(
            "A `store:` block is declared but no template reads it. The records "
            "will be kept and persisted, and nothing will ever see them."
        )

    # The rules step rewrites the rule set from its own output, so an
    # expression living in a rule survives only as long as a model reproduces
    # it verbatim -- which is the failure mode this whole mechanism exists to
    # remove, reintroduced one level up.
    policy = scenario.config.rule_evolution
    if "{{" in scenario.metric_rules and policy.freeze_until_turn < scenario.config.max_turns:
        warnings.append(
            f"metric-rules.md contains store expressions, but rule evolution is live "
            f"from turn {policy.freeze_until_turn + 1} of {scenario.config.max_turns}. "
            "The rules step rewrites the rule set from its own output, so an expression "
            "survives only if the model copies it back verbatim. Freeze rule evolution, "
            "or keep the expressions out of the rules."
        )

    for name, table in schema.tables.items():
        if name == "metrics" and table.scope == "world":
            if not table.reporting_required and not any(
                c.reporting_required for c in table.columns.values()
            ):
                warnings.append(
                    "store table 'metrics' sets no `reporting_required`: without it an "
                    "omitted metric persists silently, which is the defect the metrics "
                    "table exists to remove. Set it on the table."
                )
            continue
        if table.scope == "world":
            continue
        writable = table.writable()
        if len(writable) == 1:
            warnings.append(
                f"store table '{name}' has one writable column ('{writable[0]}'). "
                "A table the actor can barely describe is usually a sign the state "
                "belongs in a statement instead."
            )

    return errors, warnings


def validate_scenario(scenario_path: Path) -> ValidationResult:
    """Run all validation checks on a scenario.

    Performs comprehensive validation including:
    - Structural validation (config, actors, metrics, events)
    - Metric reference validation
    - Event probability validation
    - LLM configuration validation
    - Actor reference validation
    - Time configuration validation
    """
    errors = []
    warnings = []

    try:
        scenario = load_scenario(scenario_path)
    except Exception as e:
        return ValidationResult(errors=[f"Failed to load scenario: {str(e)}"])

    # 1. Basic Config Validation
    if not scenario.config.name:
        errors.append("Scenario name is missing")
    if not scenario.config.actor_ids:
        errors.append("No actors defined in config")

    # 2. Basic Actor Validation
    for actor_id in scenario.config.actor_ids:
        if actor_id not in scenario.actors:
            errors.append(f"Actor '{actor_id}' defined in config but missing description file")
        else:
            actor = scenario.actors[actor_id]
            if not actor.name:
                warnings.append(f"Actor '{actor_id}' has no display name")
            if not actor.short_description:
                warnings.append(f"Actor '{actor_id}' has no short description")
            if not actor.initial_statements:
                warnings.append(
                    f"Actor '{actor_id}' has no statements "
                    f"(consider adding '### Statements' under '## Long description')"
                )
            # Deliberately not checked here: whether a commitment-tier statement
            # duplicates a constitution clause. A constitution that *references*
            # an actor's commitment is correct and common -- the metric cap has
            # to name what it caps -- while a constitution that *owns* what
            # should be adjustable is a design error. Telling those apart is a
            # judgement about authority, not a string comparison, and a word-
            # overlap heuristic flags the correct case as loudly as the wrong
            # one. It belongs in review, not in the validator.
            if not actor.behavioral_traits:
                warnings.append(
                    f"Actor '{actor_id}' has no behavioral traits "
                    f"(consider adding '### Behavioral traits' under '## Long description')"
                )

    # 3. Basic Metrics Validation
    if not scenario.metrics.metrics:
        warnings.append("No metrics defined")

    for m_id, metric in scenario.metrics.metrics.items():
        if metric.min_value >= metric.max_value:
            errors.append(f"Metric '{m_id}': min value must be less than max value")
        if not (metric.min_value <= metric.value <= metric.max_value):
            errors.append(f"Metric '{m_id}': start value {metric.value} outside range [{metric.min_value}, {metric.max_value}]")

    # 4. Basic Events Validation
    if not scenario.events:
        warnings.append("No events defined")

    for event in scenario.events:
        if not event.id:
            errors.append("Event found without ID")
        if not event.condition:
            warnings.append(f"Event '{event.id}' has no condition")

    # 5. Basic Content Validation
    if not scenario.context.strip():
        warnings.append("Context description is empty")

    if not scenario.metric_rules.strip():
        warnings.append("Metric rules are empty")

    # 6. Comprehensive Validation (New)
    warnings.extend(validate_event_fields(scenario_path))
    errors.extend(validate_metric_references(scenario))
    warnings.extend(validate_turn_gates(scenario))
    event_probability_errors, event_probability_warnings = validate_event_probabilities(scenario)
    errors.extend(event_probability_errors)
    warnings.extend(event_probability_warnings)
    llm_errors, llm_warnings = validate_llm_config(scenario)
    errors.extend(llm_errors)
    warnings.extend(llm_warnings)
    warnings.extend(collect_model_hygiene_warnings(scenario.config.llm, scope=scenario_path.name))
    errors.extend(validate_actor_references(scenario))
    warnings.extend(validate_actor_sections(scenario_path))
    errors.extend(validate_time_config(scenario))
    rq_errors, rq_warnings = validate_research_questions(scenario)
    errors.extend(rq_errors)
    warnings.extend(rq_warnings)
    term_errors, term_warnings = validate_termination(scenario)
    errors.extend(term_errors)
    warnings.extend(term_warnings)
    group_errors, group_warnings = validate_event_groups(scenario)
    errors.extend(group_errors)
    warnings.extend(group_warnings)
    prompt_errors, prompt_warnings = validate_prompt_overrides(scenario)
    errors.extend(prompt_errors)
    warnings.extend(prompt_warnings)
    store_errors, store_warnings = validate_store(scenario)
    errors.extend(store_errors)
    warnings.extend(store_warnings)
    info_errors, info_warnings = validate_store_info_files(scenario, scenario_path)
    errors.extend(info_errors)
    warnings.extend(info_warnings)
    nego_errors, nego_warnings = validate_negotiations(scenario)
    errors.extend(nego_errors)
    warnings.extend(nego_warnings)
    anchor_errors, anchor_warnings = validate_market_anchors(scenario)
    errors.extend(anchor_errors)
    warnings.extend(anchor_warnings)
    warnings.extend(validate_markdown_structure(scenario_path))

    return ValidationResult(errors, warnings)


def _scenario_dir(scenario_path: Path) -> Path:
    """The scenario directory for a scenario path, yaml file, or variant.

    `validate` accepts all three spellings, but resource files resolve
    against the directory holding `metrics.md` -- never against the variants/
    folder a variant yaml happens to sit in.
    """
    scenario_dir = scenario_path if scenario_path.is_dir() else scenario_path.parent
    while not (scenario_dir / "metrics.md").exists() and scenario_dir != scenario_dir.parent:
        scenario_dir = scenario_dir.parent
    return scenario_dir


def validate_markdown_structure(scenario_path: Path) -> List[str]:
    """Warn about sub-H2 headers in files the loader segments by H2.

    `metrics.md` and `events.md` are split into records at `##` headings; a
    `###` heading inside a record is not structure the parser sees -- it is
    folded into the surrounding prose and rendered to prompts as-is. That is
    sometimes deliberate emphasis, but usually an author expecting sections,
    so it warns rather than errors. One H1 title plus H2 sections is the
    standard; anything deeper is prose formatting, not structure.
    """
    scenario_dir = _scenario_dir(scenario_path)

    warnings: List[str] = []
    for filename in ("metrics.md", "events.md"):
        path = scenario_dir / filename
        if not path.is_file():
            continue
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        deep = sorted({line.strip() for line in lines if line.strip().startswith("###")})
        if deep:
            shown = ", ".join(repr(h) for h in deep[:3])
            more = f" (+{len(deep) - 3} more)" if len(deep) > 3 else ""
            warnings.append(
                f"{filename}: {len(deep)} sub-H2 heading(s) ({shown}{more}) are "
                "folded into surrounding prose, not parsed as structure"
            )
    return warnings


def validate_market_anchors(scenario: Scenario) -> Tuple[List[str], List[str]]:
    """Check the optional market anchors on events (Metaculus, Manifold, Polymarket).

    An anchor is a silent property for scenario builders: a question URL, a
    retrieval date and the figure at that date. It is a snapshot, never a live
    fetch, and never rendered into a prompt. A mistyped URL or a figure no
    parser can read silently breaks the update skill's re-check, so malformed
    anchors are errors, not warnings. An event without an anchor is fine --
    most events have no matching market question.
    """
    from .market_sources import check_url

    errors: List[str] = []
    warnings: List[str] = []
    for event in scenario.events:
        url = event.market_url.strip()
        retrieved = event.market_retrieved.strip()
        figure = event.market_probability.strip()
        if not url and not retrieved and not figure:
            continue
        if not url:
            errors.append(
                f"Event '{event.id}' has market data but no market question URL"
            )
            continue
        problem = check_url(url)
        if problem:
            errors.append(f"Event '{event.id}': {problem}")
        if not retrieved:
            errors.append(f"Event '{event.id}' has a market URL but no retrieval date")
        else:
            try:
                datetime.strptime(retrieved, "%Y-%m-%d")
            except ValueError:
                errors.append(
                    f"Event '{event.id}' retrieval date '{retrieved}' is not YYYY-MM-DD"
                )
        if not figure:
            warnings.append(
                f"Event '{event.id}' has a market URL but no figure: "
                "record one (e.g. '34%') so updates can compare against it"
            )
        else:
            try:
                value = float(figure.rstrip("%").strip())
            except ValueError:
                errors.append(
                    f"Event '{event.id}' market probability '{figure}' does not parse"
                )
            else:
                if not 0 <= value <= 100:
                    errors.append(
                        f"Event '{event.id}' market probability '{figure}' "
                        "is outside 0-100%"
                    )
    return errors, warnings


def validate_negotiations(scenario: Scenario) -> Tuple[List[str], List[str]]:
    """Check the optional negotiations block against the actor list.

    Rounds multiply the actors phase's LLM calls (one per participant per
    round, plus the action write-up), so enabling them warns about cost even
    when everything is well-formed. A custom actor template that predates
    negotiations silently drops every inbox -- Jinja renders the unknown
    variable as empty text -- which is warned about, not errored: the run
    still works, the notes just never arrive.
    """
    errors: List[str] = []
    warnings: List[str] = []
    cfg = scenario.config.negotiations
    if not cfg.enabled:
        unknown_on = [
            key
            for key in ("contacts", "actor_rounds")
            if getattr(cfg, key)
        ]
        if unknown_on or cfg.rounds != 1 or cfg.max_rounds != 1:
            warnings.append(
                "negotiations declares rounds/contacts while disabled: "
                "nothing runs until 'enabled: true'."
            )
        return errors, warnings

    actors = set(scenario.config.actor_ids)
    if not isinstance(cfg.rounds, int) or cfg.rounds < 1:
        errors.append("negotiations 'rounds' must be an integer of at least 1")
    if not isinstance(cfg.max_rounds, int) or cfg.max_rounds < 1:
        errors.append("negotiations 'max_rounds' must be an integer of at least 1")
    elif isinstance(cfg.rounds, int) and cfg.max_rounds < cfg.rounds:
        errors.append("negotiations 'max_rounds' must cover 'rounds'")
    for sender, reachable in cfg.contacts.items():
        if sender not in actors:
            errors.append(f"negotiations contacts names unknown actor '{sender}'")
        for other in reachable:
            if other not in actors:
                errors.append(
                    f"negotiations contacts for '{sender}' names unknown actor '{other}'"
                )
            elif other == sender:
                warnings.append(
                    f"negotiations contacts for '{sender}' includes itself: "
                    "self-sends are rejected at delivery"
                )
    for actor_id, actor_rounds in cfg.actor_rounds.items():
        if actor_id not in actors:
            errors.append(f"negotiations actor_rounds names unknown actor '{actor_id}'")
        elif not isinstance(actor_rounds, int) or actor_rounds < 0:
            errors.append(
                f"negotiations actor_rounds for '{actor_id}' must be an integer of 0 or more"
            )
    if isinstance(cfg.rounds, int) and isinstance(cfg.max_rounds, int):
        # The loop runs up to max(rounds, max_rounds) on non-silent turns, so
        # headline the worst case, not the planned rounds.
        worst_rounds = max(cfg.rounds, cfg.max_rounds, 1)
        calls = len(actors) * worst_rounds
        warnings.append(
            f"negotiations enabled: roughly {calls} extra LLM calls per turn "
            f"({len(actors)} actors x up to {worst_rounds} round(s): "
            f"{cfg.rounds} planned, {cfg.max_rounds} max), "
            "plus the action write-up. Expect multiplied time and cost."
        )
    actor_template = scenario.custom_user_prompts.get("actor", "")
    if actor_template:
        for variable in ("negotiation_messages", "negotiation_instructions", "negotiation_outbox"):
            if variable not in actor_template:
                warnings.append(
                    "negotiations enabled but the custom user-prompts/actor.md "
                    f"never renders '{variable}': "
                    + (
                        "inboxes will be silently empty. "
                        if variable == "negotiation_messages"
                        else "message rounds will carry the action write-up "
                        "format instead of the messages format. "
                        if variable == "negotiation_instructions"
                        else "actors cannot tell an ignored note from one "
                        "that never arrived. "
                    )
                    + "Add the block from the default template."
                )
        if "negotiation_round" not in actor_template:
            warnings.append(
                "negotiations enabled but the custom user-prompts/actor.md "
                "never branches on 'negotiation_round': rendering the "
                "variables without the branch still sends the action "
                "write-up format in message rounds. Add the block from the "
                "default template."
            )
    for key in ("actor", *(f"actor_{actor_id}" for actor_id in actors)):
        system_template = scenario.custom_system_prompts.get(key, "")
        if system_template and "negotiation_round" not in system_template:
            warnings.append(
                f"negotiations enabled but the custom system-prompts/{key}.md "
                "never branches on 'negotiation_round': message rounds will "
                "carry the action write-up tasks. Add the block from the "
                "default template."
            )
    metrics_template = scenario.custom_user_prompts.get("metrics_update", "")
    if metrics_template and "negotiation_record" not in metrics_template:
        warnings.append(
            "negotiations enabled but the custom user-prompts/metrics-update.md "
            "never renders 'negotiation_record': the Game Master will judge "
            "actions without seeing the private agreements behind them. Add "
            "the block from the default template."
        )
    return errors, warnings


def validate_store_info_files(scenario: Scenario, scenario_path: Path) -> Tuple[List[str], List[str]]:
    """Check each table's ``info_file`` resolves inside the scenario directory.

    Existence is an error (a dangling pointer breaks the custody split: the
    prose the prompt was meant to render is silently absent). A file with no
    H2 sections is a warning (readable, but no per-record slice exists to
    render, so turn prompts cannot address a single record).
    """
    from .store import read_info_sections, resolve_info_path

    errors: List[str] = []
    warnings: List[str] = []
    scenario_dir = _scenario_dir(scenario_path)
    for name, table in scenario.config.store.tables.items():
        if not table.info_file:
            continue
        try:
            target = resolve_info_path(scenario_dir, table.info_file)
        except ValueError as err:
            errors.append(f"store table '{name}': {err}")
            continue
        if not target.is_file():
            errors.append(
                f"store table '{name}': info_file '{table.info_file}' not found "
                f"in scenario directory"
            )
            continue
        try:
            sections = read_info_sections(target)
        except OSError as err:
            errors.append(
                f"store table '{name}': cannot read info_file "
                f"'{table.info_file}': {err}"
            )
            continue
        if not sections:
            warnings.append(
                f"store table '{name}': info_file '{table.info_file}' has no "
                f"'## ' sections, so no per-record slice can be rendered"
            )
    return errors, warnings
