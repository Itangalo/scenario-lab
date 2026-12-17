"""Data models for Scenario Lab V4."""

from .event_groups import EventGroup  # noqa: F401  (typing)
from .store import Store, StoreSchema  # noqa: F401  (typing)
from dataclasses import dataclass, field
from typing import Callable, Iterable, Optional, Union, List
import json


@dataclass
class ModelRoute:
    """A (provider, model) pair identifying where to send an LLM request."""

    provider: str
    model: str

    def __str__(self) -> str:
        return f"{self.provider}:{self.model}"

    def __hash__(self) -> int:
        return hash((self.provider, self.model))

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ModelRoute):
            return NotImplemented
        return self.provider == other.provider and self.model == other.model


def humanize_id(identifier: str) -> str:
    """Turn a snake_case or kebab-case id into a readable label.

    ``northlight_automation`` -> ``Northlight automation``.
    """
    words = identifier.replace("-", "_").split("_")
    text = " ".join(word for word in words if word)
    return text[:1].upper() + text[1:]


@dataclass
class Metric:
    """A single quantitative metric."""

    id: str
    description: str
    value: float
    min_value: float
    max_value: float
    unit: str
    reference_points: dict[float, str] = field(default_factory=dict)
    # Optional plain-language name for human-facing text (live-game handouts).
    # Never rendered into a prompt: prompts address metrics by id.
    name: str = ""

    @property
    def display_name(self) -> str:
        """Readable name: the declared ``**Name:**``, else derived from the id."""
        return self.name or humanize_id(self.id)

    def validate(self) -> bool:
        """Ensure value is within bounds."""
        return self.min_value <= self.value <= self.max_value

    def clamp(self) -> None:
        """Clamp value to valid range."""
        self.value = max(self.min_value, min(self.max_value, self.value))


@dataclass
class Metrics:
    """Collection of all metrics."""

    metrics: dict[str, Metric]

    def to_json(self) -> str:
        """Export as simple JSON for prompts."""
        return json.dumps({m.id: m.value for m in self.metrics.values()}, indent=2)

    def to_env(self) -> dict[str, float]:
        """Metric id -> current value, for expression evaluation."""
        return {m_id: m.value for m_id, m in self.metrics.items()}

    def update_from_json(self, json_str: str) -> None:
        """Update values from LLM response."""
        data = json.loads(json_str)
        for metric_id, value in data.items():
            if metric_id in self.metrics:
                self.metrics[metric_id].value = value
                self.metrics[metric_id].clamp()

    def update_from_dict(self, data: dict) -> None:
        """Update values from dictionary."""
        for metric_id, value in data.items():
            if metric_id in self.metrics:
                self.metrics[metric_id].value = value
                self.metrics[metric_id].clamp()


def build_expression_env(scenario: "Scenario", turn: Optional[int] = None) -> dict[str, float]:
    """Variable environment for event eligibility gates: metrics, regime flags, turn.

    Gate expressions may reference metric ids directly and one flag per known
    trajectory regime (`is_fast`, `is_plateau`, `is_rlvr_limited`). The regime
    is read from the run's starting-state context ("REGIME: FAST." etc.), which
    apply_initial_state folds into scenario.context; without a draw all flags
    are 0. Flags are floats so the sandboxed evaluator needs nothing beyond its
    arithmetic vocabulary.

    When `turn` is given it is exposed as `turn`, so a single event can be
    bound to specific turns (`turn == 1 or turn == 3`). Without it a gate that
    names `turn` raises NameError, which callers already treat as a defect.
    """
    env = scenario.metrics.to_env()
    import re

    match = re.search(r"REGIME:\s*([A-Z\-]+)\.", scenario.context or "")
    regime = match.group(1).strip().upper() if match else ""
    env["is_fast"] = 1.0 if regime == "FAST" else 0.0
    env["is_plateau"] = 1.0 if regime == "PLATEAU" else 0.0
    env["is_rlvr_limited"] = 1.0 if regime == "RLVR-LIMITED" else 0.0
    if turn is not None:
        env["turn"] = float(turn)
    return env


@dataclass
class Event:
    """An external event that can occur."""

    id: str
    description: str
    condition: str  # Natural language condition
    probability: str  # Can be formula like "2 * unemployment / 100"
    can_repeat: bool = False
    occurred: bool = False
    # Optional deterministic eligibility gate, e.g. "public_sentiment_to_ai < 30".
    # Evaluated by Python against current metric values (same sandboxed evaluator
    # as termination conditions); a false gate removes the event from the events
    # prompt entirely and rejects any candidate for it that turn. Prose
    # conditions the metrics cannot express stay in `condition` for the LLM.
    eligible: str = ""
    # Optional forecasting anchor: a Metaculus, Manifold or Polymarket
    # question tracking the same outcome, snapshotted (never fetched during a
    # run). A silent property for the people building the scenario: it is
    # never rendered into any prompt, so the Game Master prices events
    # without seeing the market (which keeps `market-check` an honest
    # comparison) and the pointer lets the update skill re-check the market
    # consistently. Market odds are unconditional and dated, scenario events
    # conditional and per-turn, so the figure informs the author's
    # probabilities; it is not the probability.
    market_url: str = ""
    market_retrieved: str = ""  # YYYY-MM-DD
    market_probability: str = ""  # community figure at retrieval, e.g. "34%"
    # The `## Event Name` heading in events.md. Human-facing text only
    # (live-game handouts); prompts address events by id.
    name: str = ""

    @property
    def display_name(self) -> str:
        """Readable title: the events.md heading, else derived from the id."""
        return self.name or humanize_id(self.id)


STATEMENT_TIERS = ("position", "commitment", "identity")


@dataclass
class Statement:
    """One adjustable thing an actor holds: a goal, a value, or a stance.

    The three are deliberately one category. What governs whether a statement
    can move is its ``tier`` -- what the actor has staked on it -- not which
    grammatical kind of thing it is.
    """

    id: str
    tier: str
    text: str

    def __post_init__(self) -> None:
        if self.tier not in STATEMENT_TIERS:
            raise ValueError(
                f"Statement '{self.id}' has tier '{self.tier}'; "
                f"expected one of {', '.join(STATEMENT_TIERS)}"
            )


@dataclass
class Actor:
    """A stakeholder in the scenario."""

    id: str
    name: str
    short_description: str
    long_description: str
    initial_statements: list[Statement] = field(default_factory=list)
    behavioral_traits: list[str] = field(default_factory=list)

    # The live ledger. Carried forward verbatim between turns; only an accepted
    # change proposal alters it, so a diff between turns is empty unless the
    # actor deliberately changed something.
    statements: list[Statement] = field(default_factory=list)
    last_actions: str = ""

    def __post_init__(self):
        if not self.statements:
            self.statements = [
                Statement(s.id, s.tier, s.text) for s in self.initial_statements
            ]

    def statement(self, statement_id: str) -> Optional[Statement]:
        """Return the live statement with this id, or None."""
        for stmt in self.statements:
            if stmt.id == statement_id:
                return stmt
        return None


@dataclass
class ResearchQuestion:
    """A question the scenario exists to answer.

    Declared in ``scenario.yaml`` so that cross-run synthesis has something
    specific to answer instead of producing generic summaries. ``metrics`` and
    ``events`` name the parts of the scenario that bear on the question; they
    are validated against the scenario's actual metrics and events, which is
    what catches a question the scenario cannot answer before runs are spent
    on it.
    """

    id: str
    question: str
    metrics: list[str] = field(default_factory=list)
    events: list[str] = field(default_factory=list)
    notes: str = ""


@dataclass
class WorldState:
    """The narrative state of the world."""

    narrative: str
    turn: int
    time_period: str  # e.g., "January-June 2026"
    historical_summary: str = ""  # Concise summary of previous turns


@dataclass
class TurnResult:
    """Results from a single turn."""

    turn: int
    time_period: str
    triggered_events: list[dict]  # [{"id": "...", "probability": 0.1}, ...]
    actor_outputs: dict[str, str]  # actor_id -> markdown output
    metric_rules: str  # Markdown numbered list
    metrics: dict[str, float]  # metric_id -> value
    narrative: str  # World state narrative
    notepad: str  # Game Master notes


@dataclass
class ModelLimits:
    """Per-model floors for call limits.

    A reasoning model needs a large token budget and a long deadline whatever
    step it runs; a fast instruct model needs neither. Entries here say what a
    model cannot work *below* – they compose with task-scoped limits as lower
    bounds, never as caps (see ``LLMConfig.resolve_limits``).
    """

    max_tokens: Optional[int] = None
    call_timeout_seconds: Optional[int] = None


@dataclass
class LLMConfig:
    """LLM configuration with per-task model selection and fallback lists.

    Each model field supports:
    - Single ModelRoute: ModelRoute("openrouter", "meta/muse-spark-1.3-contributor")
    - Fallback list: [ModelRoute(...), ModelRoute(...)]
    - Dict for actors: {"actor1": ModelRoute(...), "actor2": [ModelRoute(...), ...]}
    """

    # Per-task model selection (ModelRoute or list for fallback)
    events: Union[ModelRoute, List[ModelRoute]] = field(
        default_factory=lambda: ModelRoute("openrouter", "meta/muse-spark-1.3-contributor")
    )
    actors: Union[ModelRoute, List[ModelRoute], dict] = field(
        default_factory=lambda: ModelRoute("openrouter", "meta/muse-spark-1.3-contributor")
    )
    rules: Union[ModelRoute, List[ModelRoute]] = field(
        default_factory=lambda: ModelRoute("openrouter", "meta/muse-spark-1.3-contributor")
    )
    metrics: Union[ModelRoute, List[ModelRoute]] = field(
        default_factory=lambda: ModelRoute("openrouter", "meta/muse-spark-1.3-contributor")
    )
    summary: Union[ModelRoute, List[ModelRoute]] = field(
        default_factory=lambda: ModelRoute("openrouter", "meta/muse-spark-1.3-contributor")
    )
    analysis: Union[ModelRoute, List[ModelRoute]] = field(
        default_factory=lambda: ModelRoute("openrouter", "meta/muse-spark-1.3-contributor")
    )
    referee: Union[ModelRoute, List[ModelRoute]] = field(
        default_factory=lambda: ModelRoute("openrouter", "meta/muse-spark-1.3-contributor")
    )

    # Global settings
    temperature: float = 0.7
    max_tokens: int = 3000
    max_tokens_by_task: dict[str, int] = field(default_factory=dict)

    # Reasoning level for models that emit reasoning tokens, passed to
    # providers that accept it (currently OpenRouter). The default is
    # "minimal": the default model (muse-spark) reasons mandatorily, and at
    # its default effort it spends ~5x the tokens and wall clock for the same
    # answer – and can exhaust max_tokens on reasoning alone, returning
    # nothing parseable. Scenarios pinning non-reasoning instruct models are
    # unaffected in practice (there is nothing to economise), and a scenario
    # can still set any provider-named level explicitly.
    #
    # It matters more than its size suggests. A model whose reasoning is
    # mandatory spends output tokens on it whether or not the step needs
    # thinking, and reasoning tokens are billed as completion tokens: on one
    # events-shaped prompt, meta/muse-spark-1.3-contributor ran 1 599 output
    # tokens at its default effort and 304 at "minimal", which is 4.5x the cost
    # and 5.5x the wall clock for the same answer. It is also what decides
    # whether such a model fits llm.max_tokens at all -- at 3000 the events
    # step exhausted the budget on reasoning and returned nothing parseable.
    reasoning_effort: Optional[str] = "minimal"

    # Provider-native structured outputs for the events step.
    #   "auto"  – try structured; on "unsupported" fall back silently to the
    #             legacy parse + format-fix path and remember it for the run.
    #   "true"  – structured required; hard error if the model doesn't support it.
    #   "false" – legacy parse path only (never attempt structured output).
    structured_outputs: str = "auto"

    # Wall-clock deadline for a single LLM call, in seconds. Bounds the whole
    # request rather than each read, so a provider that trickles bytes cannot
    # block a run indefinitely.
    call_timeout_seconds: int = 300

    # Per-model limit floors keyed by canonical route string
    # ("provider:model", e.g. "openrouter:stealth/ox-alpha"). Resolved per
    # route attempt so fallback lists can mix models with different needs.
    model_limits: dict[str, ModelLimits] = field(default_factory=dict)

    # How many times the events step elicits the candidate-event list per turn.
    # With N > 1, per-event probabilities are aggregated (mean, absent-as-zero)
    # before the dice roll, and per-sample values are persisted.
    probability_samples: int = 1

    def __post_init__(self) -> None:
        allowed = {"auto", "true", "false"}
        if self.structured_outputs not in allowed:
            raise ValueError(
                f"llm.structured_outputs must be one of {sorted(allowed)}, "
                f"got {self.structured_outputs!r}"
            )
        if not isinstance(self.probability_samples, int) or self.probability_samples < 1:
            raise ValueError(
                f"llm.probability_samples must be an integer >= 1, "
                f"got {self.probability_samples!r}"
            )
        if not isinstance(self.call_timeout_seconds, int) or self.call_timeout_seconds < 1:
            raise ValueError(
                f"llm.call_timeout_seconds must be an integer >= 1, "
                f"got {self.call_timeout_seconds!r}"
            )

    def get_actor_routes(self, actor_id: str) -> Union[ModelRoute, List[ModelRoute]]:
        """Get route(s) for a specific actor.

        Returns:
            ModelRoute or list of ModelRoute (for fallback)
        """
        if isinstance(self.actors, (ModelRoute, list)):
            return self.actors

        # Dict case
        default_route = ModelRoute("openrouter", "meta/muse-spark-1.3-contributor")
        result = self.actors.get(actor_id, self.actors.get("default", default_route))
        return result

    # Keep old name as alias for backward compatibility with any call sites not yet updated
    def get_actor_models(self, actor_id: str) -> Union[ModelRoute, List[ModelRoute]]:
        return self.get_actor_routes(actor_id)

    def normalize_to_list(self, value: Union[ModelRoute, List[ModelRoute]]) -> List[ModelRoute]:
        """Convert a route value to a list (for fallback processing)."""
        return [value] if isinstance(value, ModelRoute) else value

    def get_task_max_tokens(self, task: str, default: Optional[int] = None) -> int:
        """Get max_tokens for a task, falling back to global max_tokens.

        Args:
            task: Task name (events, actors, rules, metrics, summary, analysis, referee)
            default: Optional fallback if task-specific value is not set
        """
        if task in self.max_tokens_by_task:
            return self.max_tokens_by_task[task]
        if default is not None:
            return default
        return self.max_tokens

    @staticmethod
    def canonical_limit_key(route: Union[ModelRoute, str]) -> str:
        """Canonical dict key for a model-limits entry: "provider:model"."""
        if isinstance(route, str):
            # Local import: loader imports this module at load time.
            from .loader import parse_route

            route = parse_route(route)
        return f"{route.provider}:{route.model}"

    def _with_model_floors(
        self, route: ModelRoute, max_tokens: int, timeout: int
    ) -> "ResolvedLimits":
        """Compose task-derived limits with the route's model floors (larger wins)."""
        entry = self.model_limits.get(self.canonical_limit_key(route))
        if entry is not None:
            if entry.max_tokens is not None:
                max_tokens = max(max_tokens, entry.max_tokens)
            if entry.call_timeout_seconds is not None:
                timeout = max(timeout, entry.call_timeout_seconds)
        return ResolvedLimits(max_tokens=max_tokens, call_timeout_seconds=timeout)

    def resolve_limits(
        self, route: ModelRoute, task: Optional[str] = None
    ) -> "ResolvedLimits":
        """Resolve the call limits for one route attempt.

        Task-scoped and model-scoped entries are lower bounds, so each resolved
        value is the *larger* of the applicable floors. A task entry says "this
        step needs room"; a model entry says "this model cannot work below
        this" – taking the max means no one has to remember which key wins,
        which matters because fallback route lists make the model vary within
        one task.

        Args:
            route: The route about to be attempted.
            task: Task name for ``max_tokens_by_task`` lookup, when known.

        Returns:
            ResolvedLimits with the max_tokens and call_timeout_seconds to use.
        """
        max_tokens = (
            self.get_task_max_tokens(task) if task is not None else self.max_tokens
        )
        return self._with_model_floors(route, max_tokens, self.call_timeout_seconds)

    def limits_resolver(
        self,
        task: Optional[str] = None,
        *,
        max_tokens_default: Optional[int] = None,
    ) -> "Callable[[ModelRoute], ResolvedLimits]":
        """Return a per-route limit resolver bound to a task.

        Used by FallbackRouter so limits are resolved at call time for the
        route actually being attempted. ``max_tokens_default`` replaces the
        task/global lookup as the starting token budget (callers with their own
        precedence chain, such as synthesis falling back to analysis tokens).
        """

        def resolve(route: ModelRoute) -> ResolvedLimits:
            if max_tokens_default is not None:
                max_tokens = max_tokens_default
            elif task is not None:
                max_tokens = self.get_task_max_tokens(task)
            else:
                max_tokens = self.max_tokens
            return self._with_model_floors(route, max_tokens, self.call_timeout_seconds)

        return resolve


@dataclass(frozen=True)
class ResolvedLimits:
    """Call limits resolved for one route attempt."""

    max_tokens: int
    call_timeout_seconds: int


@dataclass
class EmergentEventsConfig:
    """Policy for Game Master-proposed events not listed in events.md.

    When enabled, the events step may propose up to ``max_per_turn`` novel
    exogenous events per turn. Python only applies guardrails: shape
    validation, a probability cap, and the per-turn limit. The proposals
    themselves come from the LLM, keeping the pure LLM architecture.

    When ``track_unfired`` is also enabled (opt-in), a proposal that does not
    fire is carried forward as an emerging development for up to
    ``window_turns`` consecutive listed turns: it is rendered into the tracked
    notepad section, and the events step is instructed to re-list it with an
    escalating probability until it fires or its window closes. Off by default,
    so enabling emergent events alone preserves one-shot proposal semantics.
    """

    enabled: bool = False
    max_per_turn: int = 1
    max_probability: float = 0.35
    track_unfired: bool = False
    window_turns: int = 3


@dataclass
class NegotiationsConfig:
    """Optional private rounds before actors describe their actions.

    Off by default: each round costs one LLM call per participating actor, so
    turning this on multiplies the actors phase's time and cost. When enabled,
    actors exchange short private notes (only the recipients see each one)
    for at least ``rounds`` rounds and at most ``max_rounds``; past the
    planned rounds a silent round ends the loop early. Notes are appended to
    what each recipient sees -- the VERSION 5 mechanism -- and a recipient
    may quote one to a third actor, so leaking is possible by design, not by
    accident.

    ``contacts`` optionally restricts who may write to whom (actor id to
    reachable actor ids); absent means any actor may write to any other.
    ``actor_rounds`` optionally sets how many rounds one actor joins (default
    ``rounds``); 0 means the actor skips negotiations and only sees the final
    actions. Python owns delivery lists and persistence only; content is never
    judged.
    """

    enabled: bool = False
    rounds: int = 1
    max_rounds: int = 1
    contacts: dict[str, list[str]] = field(default_factory=dict)
    actor_rounds: dict[str, int] = field(default_factory=dict)


@dataclass
class RuleEvolutionConfig:
    """Guardrails for how freely metric rules may evolve."""

    freeze_until_turn: int = 0
    max_changes_per_turn: int = 6


@dataclass
class WorkshopConfig:
    """Who the generated language is for, in free text.

    ``audience`` names the readers (e.g. "non-expert colleagues, no AI
    background") and ``tone`` the register (e.g. "plain, jargon-free,
    brisk"). Rendered verbatim into generating prompts (menus, turn
    narrative) so handout language fits the room. Empty by default, in
    which case prompts render exactly as before. This is presentation
    metadata, not world rules: Python formats the declaration, the LLM
    judges what it means.
    """

    audience: Optional[str] = None
    tone: Optional[str] = None
    # Most actions a model-played actor takes per turn. Human players pick
    # one option per turn in a live game; without a cap the model writes
    # three to five actions per actor, so model-played actors outweigh the
    # humans. Set it in a live variant only: it changes the actor prompt.
    actor_actions: Optional[int] = None

    def render_guidance(self) -> str:
        """Combined instruction lines, or "" when nothing is declared."""
        lines = []
        if self.audience and self.audience.strip():
            lines.append(f"Audience: {self.audience.strip()}")
        if self.tone and self.tone.strip():
            lines.append(f"Tone: {self.tone.strip()}")
        return "\n".join(lines)


@dataclass
class ConstitutionalEnforcementConfig:
    """Guardrails for how constitutional referee failures are handled."""

    max_attempts: int = 2
    on_failure: str = "accept_with_violations"


@dataclass
class LoggingConfig:
    """Optional logging behavior for a run."""

    llm_io: bool = False


@dataclass(frozen=True)
class EventOverride:
    """One forced or suppressed event, scoped to one turn."""

    event_id: str
    turn: int


@dataclass
class EventOverrides:
    """Events forced or suppressed in specific turns of a run.

    Set at run time from ``--force-event EVENT_ID@TURN`` /
    ``--suppress-event EVENT_ID@TURN`` (``run``, ``batch-run``, ``branch``),
    never declared in YAML. A forced event fires in its turn whatever its
    condition, eligibility gate, probability and one-shot status; a suppressed
    event never fires in its turn. Suppression wins if both name the same event
    and turn (the CLI rejects that combination up front).
    """

    force: list[EventOverride] = field(default_factory=list)
    suppress: list[EventOverride] = field(default_factory=list)

    @classmethod
    def single_turn(
        cls, turn: int, force: Iterable[str] = (), suppress: Iterable[str] = ()
    ) -> "EventOverrides":
        """Overrides that all apply to one turn (a branch's first turn)."""
        return cls(
            force=[EventOverride(event_id, turn) for event_id in force],
            suppress=[EventOverride(event_id, turn) for event_id in suppress],
        )

    def is_empty(self) -> bool:
        return not self.force and not self.suppress

    def for_turn(self, turn: int) -> tuple[set[str], set[str]]:
        """Return (forced ids, suppressed ids) for one turn."""
        force = {o.event_id for o in self.force if o.turn == turn}
        suppress = {o.event_id for o in self.suppress if o.turn == turn}
        return force, suppress

    def to_dict(self) -> dict:
        """The ``config.json`` shape: ``{"force": [{"id", "turn"}], "suppress": [...]}``."""
        return {
            "force": [{"id": o.event_id, "turn": o.turn} for o in self.force],
            "suppress": [{"id": o.event_id, "turn": o.turn} for o in self.suppress],
        }

    @classmethod
    def from_dict(cls, data: object) -> Optional["EventOverrides"]:
        """Read a recorded ``event_overrides`` block, current or legacy shape.

        Legacy branch runs recorded ``{"turn": N, "force": [ids], "suppress":
        [ids]}``; current runs record per-entry turns. Anything unreadable
        returns None rather than failing a resume.
        """
        if not isinstance(data, dict):
            return None
        legacy_turn = data.get("turn")

        def entries(key: str) -> list[EventOverride]:
            out: list[EventOverride] = []
            for item in data.get(key) or []:
                if isinstance(item, str) and isinstance(legacy_turn, int):
                    out.append(EventOverride(item, legacy_turn))
                elif isinstance(item, dict):
                    event_id, turn = item.get("id"), item.get("turn")
                    if isinstance(event_id, str) and isinstance(turn, int):
                        out.append(EventOverride(event_id, turn))
            return out

        overrides = cls(force=entries("force"), suppress=entries("suppress"))
        return None if overrides.is_empty() else overrides


@dataclass
class TerminationCondition:
    """A condition that ends a run early when it becomes true.

    Some scenarios have a definite finish: a government forms, a war ends, a
    deadline passes. Without this the loop runs every turn regardless, spending
    money on a world whose answer is already settled and inviting the model to
    contradict it.

    ``when`` is evaluated in Python against current metric values using the same
    sandboxed AST evaluator as event probability formulas. It is deliberately not
    an LLM judgement: whether a run is over should be reproducible.
    """

    id: str
    when: str  # Safe expression over metric ids, e.g. "snap_election_risk >= 100"
    description: str = ""


@dataclass
@dataclass
class ResourcePatch:
    """A partial override of one base-scenario resource, declared by a variant.

    `resource` names the patchable resource ("events", "metric_rules"); `path`
    points at the patch file, resolved absolute relative to the YAML file that
    declared it. Patches apply in order after the base resources load; a variant
    inherits its base's patches and appends its own.
    """

    resource: str
    path: str


@dataclass
class ScenarioConfig:
    """Scenario configuration with optional inheritance."""

    name: str
    description: str
    start_date: str
    time_scale: str  # e.g., "6 months per turn"
    max_turns: int
    actor_ids: list[str]
    output_language: Optional[str] = None

    # Questions the scenario exists to answer; consumed by cross-run synthesis.
    research_questions: list[ResearchQuestion] = field(default_factory=list)

    # LLM settings
    llm: LLMConfig = None
    emergent_events: EmergentEventsConfig = field(default_factory=EmergentEventsConfig)
    negotiations: NegotiationsConfig = field(default_factory=NegotiationsConfig)
    rule_evolution: RuleEvolutionConfig = field(default_factory=RuleEvolutionConfig)
    # Who generated language is for (audience/tone for menus and narrative).
    # Presentation metadata; empty means prompts render as before.
    workshop: WorkshopConfig = field(default_factory=WorkshopConfig)
    constitutional_enforcement: ConstitutionalEnforcementConfig = field(
        default_factory=ConstitutionalEnforcementConfig
    )
    logging: LoggingConfig = field(default_factory=LoggingConfig)

    # Conditions that end a run before max_turns (evaluated after each turn).
    termination: list[TerminationCondition] = field(default_factory=list)

    # Mutually exclusive event families ("exactly one of these happens").
    # See scenario_lab/event_groups.py.
    event_groups: list["EventGroup"] = field(default_factory=list)

    # Declared persistent state: the tables the framework holds on the actors'
    # behalf, from the `store:` block. Empty for scenarios that declare none,
    # which is every scenario that predates the mechanism.
    # See scenario_lab/store.py and docs/ARCHITECTURE.md.
    store: StoreSchema = field(default_factory=StoreSchema)

    # Variant resource patches (set from YAML `patches:`, paths resolved
    # absolute during loading). Applied in order after the base scenario's
    # resources load; a variant inherits its base's patches and appends its own.
    patches: List["ResourcePatch"] = field(default_factory=list)

    # Some scenarios are incoherent without a starting-state draw (for example
    # one whose world begins with an election result supplied per run). Setting
    # this makes running without --initial-state a hard error instead of a
    # silently broken simulation.
    requires_initial_state: bool = False

    # Randomness: seed for the derived dice RNG (set at run time if None).
    random_seed: Optional[int] = None

    # Event forcing/suppression per turn (set at run time from the CLI, not in YAML).
    event_overrides: Optional[EventOverrides] = None

    # Inheritance (set during loading, not in YAML)
    base: Optional[str] = None  # Path to base scenario (relative to current)

    def __post_init__(self):
        # Ensure llm config exists
        if self.llm is None:
            self.llm = LLMConfig()


@dataclass
class InitialState:
    """Starting-state overrides applied to a scenario before turn 1.

    Supplied as a JSON data file via ``--initial-state``. This lets a batch of
    runs explore a distribution of starting worlds (a Monte Carlo over initial
    conditions) rather than only over event dice.

    Scenario Lab reads this file as *data* and never executes scenario-supplied
    code. Producing the file is a deliberate, separate step owned by the user,
    which keeps the code-execution guarantees described in
    ``docs/ARCHITECTURE.md`` intact.
    """

    metrics: dict[str, float] = field(default_factory=dict)
    context: str = ""
    notes: str = ""
    source: Optional[str] = None  # Path the state was loaded from, for provenance

    def to_dict(self) -> dict:
        """Serialize for persistence alongside run artifacts."""
        return {
            "metrics": dict(self.metrics),
            "context": self.context,
            "notes": self.notes,
            "source": self.source,
        }


@dataclass
class EmergingDevelopment:
    """An emergent proposal that did not fire and is carried forward.

    Python tracks only existence, wording and age (persistence); what the
    development means and how likely it is stay with the LLM steps, which see
    these entries through the tracked section of the notepad.
    """

    id: str
    description: str
    first_turn: int
    last_turn: int

    @property
    def appearances(self) -> int:
        return self.last_turn - self.first_turn + 1


@dataclass
class Scenario:
    """Complete scenario state."""

    config: ScenarioConfig
    metrics: Metrics
    events: list[Event]
    actors: dict[str, Actor]
    metric_rules: str  # Current rules as markdown
    world_state: WorldState
    context: str  # Background context
    # Optional compact restatement of the fixed facts in `context`, from
    # background/fixed-facts.md. The full context is the world state in turn 1
    # and is replaced by the Game Master's narrative afterwards, so from turn 2
    # this is what keeps the scenario's fixed facts in front of every prompt
    # without carrying the whole opening description every turn. Empty means
    # the full context is used instead.
    fixed_facts: str = ""
    notepad: str = ""  # Game Master notes that persist across turns
    constitution: Optional[str] = None  # Constitutional constraints (optional)
    custom_system_prompts: dict[str, str] = field(default_factory=dict)  # Optional scenario-specific system prompts
    custom_user_prompts: dict[str, str] = field(default_factory=dict)  # Optional scenario-specific user prompts

    # Starting-state overrides applied before turn 1 (via --initial-state).
    initial_state: Optional[InitialState] = None

    # History
    turn_history: list[TurnResult] = field(default_factory=list)
    occurred_events: set[str] = field(default_factory=set)
    # Turn-stamped companion to occurred_events: [{"turn": int, "id": str}, ...]
    # in fire order. Gate conditions are written in terms of windows ("in any of
    # the previous 4 completed turns"), which a set cannot answer, so the events
    # step is given this rather than being left to recall dates from prose.
    event_log: list[dict] = field(default_factory=list)

    # Emergent proposals that have not fired yet and are being carried forward
    # as emerging developments (see ARCHITECTURE.md).
    emerging_developments: list[EmergingDevelopment] = field(default_factory=list)

    # The live records of the declared store. Owned by Python: actors propose
    # deltas under `## Store changes` and never restate the contents, which is
    # what makes silent loss structurally impossible rather than merely rare.
    # None when the scenario declares no `store:` block.
    store: Optional[Store] = None

    # The YAML this scenario was loaded from, as an absolute path. Recorded in a
    # run's config.json so `resume` and `branch` can reload the same variant.
    # Without it they fall back to the base scenario.yaml, which silently swaps
    # a variant's actors and resource patches for the base ones.
    source_path: Optional[str] = None
