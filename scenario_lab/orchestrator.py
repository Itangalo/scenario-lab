"""Orchestrator for executing simulation turns."""

import json
import random
import re
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Protocol, Optional, Union, TYPE_CHECKING
from .models import Scenario, TurnResult, WorldState, ModelRoute, EmergingDevelopment, build_expression_env
from .prompts import PromptBuilder
from .llm import LLMResponse, LLMParseError, LLMError, LLMUnsupportedStructuredError
from .router import FallbackRouter
from .providers.registry import ProviderRegistry
from .store import (
    StoreCommand,
    StoreOutcome,
    commands_from_documents,
    metrics_table,
    metrics_value_column,
    parse_store_changes,
    read_metric_levels,
    render_store_file,
    render_world_store_file,
)
from .statements import (
    ProposalOutcome,
    apply_proposal,
    check_structure,
    parse_statement_changes,
    render_statements_file,
    requires_trigger,
)


def _parse_relevance_result(raw: str) -> Optional[dict]:
    """Extract the relevance verdict JSON from a referee response."""
    text = raw.strip()
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fenced:
        text = fenced.group(1)
    else:
        brace = re.search(r"\{.*\}", text, re.DOTALL)
        if not brace:
            return None
        text = brace.group(0)

    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        return None

    if not isinstance(parsed, dict):
        return None

    verdict = str(parsed.get("verdict", "")).strip().upper()
    parsed["verdict"] = verdict if verdict in {"BEARS", "UNRELATED"} else "UNRELATED"
    if not parsed.get("found", True):
        parsed["verdict"] = "UNRELATED"
    return parsed

if TYPE_CHECKING:
    from .output import OutputManager


class LLMClientProtocol(Protocol):
    """Protocol for LLM clients (real or mock)."""

    def complete(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        ...

    def complete_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema: dict,
        schema_name: str,
    ) -> LLMResponse:
        ...

    def close(self):
        ...


class _RecordingClient:
    """Thin wrapper around an LLM client that records each call as a transcript.

    It defers all behavior to the wrapped client and, after each ``complete``
    call, asks the orchestrator to persist the prompt/response transcript. The
    task name and turn are resolved from the orchestrator's thread-local call
    context, which lets a single shared client (for example a router reused by
    several actors running in parallel) still log the correct task name.
    """

    def __init__(self, inner: "LLMClientProtocol", orchestrator: "Orchestrator"):
        self._inner = inner
        self._orchestrator = orchestrator
        # Expose ``models`` if the inner client has it (used by reuse logic/tests).
        self.models = getattr(inner, "models", None)

    def complete(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        response = self._inner.complete(system_prompt, user_prompt)
        # Buffer the call so the orchestrator can persist it from the single
        # `_record_llm_call` point, which knows the turn and task name.
        self._orchestrator._buffer_llm_io(system_prompt, user_prompt, response)
        return response

    def complete_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema: dict,
        schema_name: str,
    ) -> LLMResponse:
        response = self._inner.complete_structured(
            system_prompt, user_prompt, schema, schema_name
        )
        # Structured calls are buffered and persisted the same way as text calls.
        self._orchestrator._buffer_llm_io(system_prompt, user_prompt, response)
        return response

    def close(self) -> None:
        # The underlying client/router is owned and closed elsewhere.
        pass


# The v5 turn cycle: three phases, not a start-to-end pipeline. Every phase
# persists before the next starts, so a crash between phases resumes mid-turn
# (``run_turn(turn, from_phase=...)``) instead of replaying it. The world
# phase still runs rules, metrics, referee and summary as sub-steps; merging
# those prompts is separate work that changes run quality, while grouping
# them changes only where a run can stop and continue.
PHASE_EVENTS = "events"
PHASE_ACTORS = "actors"
PHASE_WORLD = "world"
PHASES = (PHASE_EVENTS, PHASE_ACTORS, PHASE_WORLD)


class Orchestrator:
    """Executes the simulation turn loop with per-task LLM selection."""

    def __init__(
        self,
        scenario: Scenario,
        llm_client: Optional[Union[LLMClientProtocol, dict[str, LLMClientProtocol]]] = None,
        output_manager: Optional["OutputManager"] = None,
        progress_tracker: Optional["ProgressTracker"] = None,
    ):
        """Initialize orchestrator.

        Args:
            scenario: The scenario to run
            llm_client: Either:
                - Single LLM client (uses same for all tasks, backward compatible)
                - Dict of clients {"events": client, "actors": {...}, "rules": client, "metrics": client}
                - None (creates clients based on scenario.config.llm)
            output_manager: Optional OutputManager for incremental writing
            progress_tracker: Optional ProgressTracker for progress display
        """
        self.scenario = scenario
        self.prompt_builder = PromptBuilder(scenario)
        self.output_manager = output_manager
        self.progress_tracker = progress_tracker
        self._owned_routers: list[FallbackRouter] = []
        self._owned_registries: list[ProviderRegistry] = []

        # Resolve the random seed for the dice RNG. If unset, generate a
        # 64-bit seed so that every run records a concrete, reproducible seed.
        if self.scenario.config.random_seed is None:
            self.scenario.config.random_seed = random.getrandbits(64)
        self.random_seed: int = self.scenario.config.random_seed

        # Structured-output state for the events step. In "auto" mode, once the
        # events model rejects structured output we stop retrying it for the run.
        self._structured_events_mode: str = self.scenario.config.llm.structured_outputs
        self._structured_events_unsupported: bool = False

        # LLM I/O transcript logging state.
        self._log_llm_io: bool = bool(self.scenario.config.logging.llm_io)
        self._llm_io_context = threading.local()
        self._llm_io_lock = threading.Lock()
        self._llm_io_sequences: dict[int, int] = {}

        # Initialize cost tracking
        from .cost import CostTracker
        self.cost_tracker = CostTracker()

        # Setup LLM routers
        if llm_client is None:
            self.llm_clients = self._create_routers_from_config()
        elif isinstance(llm_client, dict):
            self.llm_clients = llm_client
        else:
            # Single client/router for all tasks (backward compatible with MockLLMClient)
            self.llm_clients = {
                "events": llm_client,
                "actors": {},
                "rules": llm_client,
                "metrics": llm_client,
                "summary": llm_client,
                "referee": llm_client,
            }

        # Wrap clients for transcript logging if enabled.
        if self._log_llm_io and self.output_manager is not None:
            self.llm_clients = self._wrap_clients_for_io(self.llm_clients)

    @staticmethod
    def _primary_route_key(routes: "ModelRoute | list[ModelRoute]") -> str:
        """Return the string key for the primary route, used for reuse deduplication."""
        primary = routes[0] if isinstance(routes, list) else routes
        return str(primary)

    @staticmethod
    def _routes_match(
        a: "ModelRoute | list[ModelRoute]",
        b: "ModelRoute | list[ModelRoute]",
    ) -> bool:
        """True if both route specs share the same primary route."""
        return Orchestrator._primary_route_key(a) == Orchestrator._primary_route_key(b)

    def _make_router(
        self,
        routes: "ModelRoute | list[ModelRoute]",
        registry: ProviderRegistry,
        temperature: float,
        max_tokens: int,
        task: Optional[str] = None,
    ) -> FallbackRouter:
        """Build a FallbackRouter and register it for cleanup.

        Limits resolve per route attempt (model floors from
        ``llm.model_limits`` compose with the task's token budget), so a
        fallback list can pair models with different needs.
        """
        route_list = routes if isinstance(routes, list) else [routes]
        router = FallbackRouter(
            routes=route_list,
            registry=registry,
            temperature=temperature,
            max_tokens=max_tokens,
            limits_resolver=self.scenario.config.llm.limits_resolver(task),
        )
        self._owned_routers.append(router)
        return router

    def _create_routers_from_config(self) -> dict:
        """Create FallbackRouters based on scenario configuration."""
        config = self.scenario.config.llm
        # The dice seed is unique per run, so it doubles as OpenRouter's
        # sticky-routing key: a run's requests pin to one provider endpoint
        # and the cached system prompt stays warm across turns.
        registry = ProviderRegistry(
            call_timeout_seconds=config.call_timeout_seconds,
            session_id=f"scenario-lab-{self.random_seed}",
            reasoning_effort=config.reasoning_effort,
        )
        self._owned_registries.append(registry)

        router_cache: dict[str, FallbackRouter] = {}

        def get_or_create(
            routes: "ModelRoute | list[ModelRoute]",
            temperature: float,
            max_tokens: int,
            task: str,
        ) -> FallbackRouter:
            key = self._primary_route_key(routes)
            if key in router_cache:
                return router_cache[key]
            router = self._make_router(routes, registry, temperature, max_tokens, task=task)
            router_cache[key] = router
            return router

        events_router = get_or_create(
            config.events, config.temperature, config.get_task_max_tokens("events"),
            task="events",
        )

        actor_routers: dict[str, FallbackRouter] = {}
        for actor_id in self.scenario.config.actor_ids:
            routes = config.get_actor_routes(actor_id)
            actor_routers[actor_id] = get_or_create(
                routes, config.temperature, config.get_task_max_tokens("actors"),
                task="actors",
            )

        rules_router = get_or_create(
            config.rules, config.temperature, config.get_task_max_tokens("rules"),
            task="rules",
        )
        metrics_router = get_or_create(
            config.metrics, config.temperature, config.get_task_max_tokens("metrics"),
            task="metrics",
        )
        summary_router = get_or_create(
            config.summary, 0.3, config.get_task_max_tokens("summary"),
            task="summary",
        )
        referee_router = get_or_create(
            config.referee, 0.3, config.get_task_max_tokens("referee", default=1000),
            task="referee",
        )

        return {
            "events": events_router,
            "actors": actor_routers,
            "rules": rules_router,
            "metrics": metrics_router,
            "summary": summary_router,
            "referee": referee_router,
        }

    def close(self):
        """Close all owned routers and registries.

        Registries own provider lifecycle (HTTP clients, spawned servers such
        as ``opencode serve``); routers are no-ops on close by design.
        """
        for router in self._owned_routers:
            router.close()
        for registry in self._owned_registries:
            registry.close_all()

    def _wrap_clients_for_io(self, clients: dict) -> dict:
        """Wrap every per-task client in a recording wrapper for transcripts."""
        wrapped: dict = {}
        for task, value in clients.items():
            if isinstance(value, dict):
                wrapped[task] = {
                    actor_id: _RecordingClient(client, self)
                    for actor_id, client in value.items()
                }
            elif value is None:
                wrapped[task] = value
            else:
                wrapped[task] = _RecordingClient(value, self)
        return wrapped

    def _buffer_llm_io(
        self, system_prompt: str, user_prompt: str, response: LLMResponse
    ) -> None:
        """Stash the latest LLM call on the current thread for later persistence."""
        self._llm_io_context.pending = (system_prompt, user_prompt, response)

    def _next_llm_io_sequence(self, turn: int) -> int:
        """Return the next per-turn sequence number for transcript files."""
        with self._llm_io_lock:
            seq = self._llm_io_sequences.get(turn, 0) + 1
            self._llm_io_sequences[turn] = seq
            return seq

    def client_for_actor(self, actor_id: str):
        """Resolve the LLM client for one actor.

        Actors may be routed per id; anything unrouted falls back to the shared
        client. Public so that actor sampling resolves models exactly as a
        simulated turn does.
        """
        if "actors" in self.llm_clients and actor_id in self.llm_clients["actors"]:
            return self.llm_clients["actors"][actor_id]
        return self.llm_clients["events"]

    def _record_llm_call(self, turn: int, task_name: str, response: LLMResponse):
        """Record token usage and cost from an LLM call.

        When LLM I/O logging is enabled, this is also the single point where the
        prompt/response transcript is persisted, using the call buffered by the
        recording client wrapper on this thread.

        Args:
            turn: Turn number
            task_name: Task identifier (e.g., "events", "actor:government", "rules")
            response: LLM response with usage data
        """
        from .cost import CostCalculator

        usage = response.get_usage()
        cost_details = None
        if usage:
            cost_details = CostCalculator.calculate_cost(usage)
            self.cost_tracker.record_call(turn, task_name, cost_details)

        if self._log_llm_io and self.output_manager is not None:
            self._persist_llm_io(turn, task_name, response, usage, cost_details)

    def _persist_llm_io(
        self,
        turn: int,
        task_name: str,
        response: LLMResponse,
        usage,
        cost_details,
    ) -> None:
        """Write the buffered transcript for the current call, if any."""
        pending = getattr(self._llm_io_context, "pending", None)
        if pending is None:
            return
        system_prompt, user_prompt, buffered_response = pending
        self._llm_io_context.pending = None

        # Guard against a stale buffer from an unrelated call.
        if buffered_response is not response:
            return

        record = {
            "task": task_name,
            "model": usage.model if usage else response.raw_response.get("model", "unknown"),
            "system": system_prompt,
            "user": user_prompt,
            # Recorded by the prompt builder while it assembled these, and
            # looked up by content so a parallel multi-actor turn cannot mix two
            # prompts up. Lets the sign-off documents say where each part of a
            # prompt came from instead of inferring it from the finished text.
            "system_provenance": self.prompt_builder.provenance_for(system_prompt),
            "user_provenance": self.prompt_builder.provenance_for(user_prompt),
            "response": response.content,
            "prompt_tokens": usage.prompt_tokens if usage else None,
            "completion_tokens": usage.completion_tokens if usage else None,
            "total_tokens": usage.total_tokens if usage else None,
            "cost_usd": round(cost_details.total_cost_usd, 6) if cost_details else None,
        }
        sequence = self._next_llm_io_sequence(turn)
        self.output_manager.save_llm_io(turn, sequence, task_name, record)

    def get_run_costs(self):
        """Get complete cost summary for this run.

        Returns:
            RunCosts object with all cost aggregations
        """
        return self.cost_tracker.get_run_costs()

    def check_termination(self, turn: int = 0) -> Optional["TerminationCondition"]:
        """Return the first termination condition that now holds, if any.

        Evaluated in Python against current metric values, not by an LLM: whether
        a run is over must be reproducible from the artifacts. A malformed or
        unevaluable condition is reported and treated as not met, so a bad
        expression cannot silently end every run at turn 1.
        """
        conditions = self.scenario.config.termination
        if not conditions:
            return None

        from .validator import eval_boolean_expression

        context: dict = {m.id: m.value for m in self.scenario.metrics.metrics.values()}
        context["turn"] = turn
        for condition in conditions:
            try:
                if eval_boolean_expression(condition.when, context):
                    return condition
            except (ValueError, TypeError, NameError, ZeroDivisionError, SyntaxError) as exc:
                print(f"  ⚠️  Termination condition '{condition.id}' could not be evaluated: {exc}")
        return None

    def run_turn(self, turn: int, from_phase: str = PHASE_EVENTS) -> TurnResult:
        """Execute one turn of the three-phase cycle.

        Args:
            turn: Turn number (1-indexed)
            from_phase: Phase to start from (default: "events"). Later phases
                reload their inputs from this turn's persisted artifacts instead
                of rerunning LLM calls, so a run interrupted between phases
                continues mid-turn. Requires an output manager whose run
                directory holds the earlier phases' files.

        Returns:
            TurnResult with all outputs from the turn
        """
        if from_phase not in PHASES:
            raise ValueError(
                f"Unknown phase '{from_phase}' (phases: {', '.join(PHASES)})"
            )
        start_at = PHASES.index(from_phase)
        from .loader import get_time_period

        time_period = get_time_period(
            self.scenario.config.start_date, turn, self.scenario.config.time_scale
        )

        # Start turn tracking
        if self.progress_tracker:
            self.progress_tracker.start_turn(turn, time_period)
        else:
            print(f"\n{'='*60}")
            print(f"TURN {turn}: {time_period}")
            print(f"{'='*60}")

        # Phase 1: Events. The previous world state goes in, a list of
        # triggered events (possibly with prose) comes out. Nothing is
        # resolved into metrics yet; actors react to the events in prose.
        if start_at <= 0:
            if self.progress_tracker:
                with self.progress_tracker.start_step(1, "") as step:
                    triggered_events = self._run_events_step(turn)
                    step.update(f"{len(triggered_events)} events triggered")
            else:
                print("\n[1/3] Determining external events...")
                triggered_events = self._run_events_step(turn)
                print(f"  → {len(triggered_events)} events triggered")

            if self.output_manager:
                self.output_manager.save_events(turn, triggered_events)
                self._record_phase(turn, PHASE_EVENTS)
        else:
            triggered_events = self._load_events_phase(turn)
            print(f"\n[1/3] Events reloaded ({len(triggered_events)} triggered)")

        # Phase 2: Actor actions. The previous world state plus the triggered
        # events goes in, one action description per actor comes out. When
        # negotiations are enabled, private rounds run first: each recipient's
        # inbox and each sender's outbox join its action prompt, and the full
        # record rides into the world phase so the Game Master can hold actors
        # to agreements and price leaks.
        from .negotiations import render_record

        negotiation_record = ""
        if start_at > 1:
            negotiation_record = self._load_negotiation_record(turn)
        if start_at <= 1:
            negotiation_inboxes, negotiation_outboxes, delivered_all = (
                self._run_negotiations(turn, triggered_events)
            )
            negotiation_record = render_record(delivered_all)
            if self.progress_tracker:
                with self.progress_tracker.start_step(2, "") as step:
                    actor_outputs = self._run_actors_step(
                        turn, triggered_events,
                        negotiation_inboxes, negotiation_outboxes,
                    )
                    step.update(f"{len(actor_outputs)} actors responded")
            else:
                print("\n[2/3] Getting actor actions...")
                actor_outputs = self._run_actors_step(
                    turn, triggered_events,
                    negotiation_inboxes, negotiation_outboxes,
                )
                print(f"  → {len(actor_outputs)} actors responded")

            self._apply_actor_phase_state(turn, actor_outputs, triggered_events)
            self._record_phase(turn, PHASE_ACTORS)
        else:
            actor_outputs = self._load_actors_phase(turn)
            print(f"\n[2/3] Actor actions reloaded ({len(actor_outputs)} actors)")

        # Phase 3: World update. Triggered events, actor actions and world
        # rules go in; action success, ledger updates, new world state and
        # narrative come out. Rules are adjusted rarely, not rewritten.
        if self.progress_tracker:
            with self.progress_tracker.start_step(3, "") as step:
                new_rules = self._run_rules_step(turn, actor_outputs, triggered_events)
                self.scenario.metric_rules = new_rules
                step.update("Rules updated")
        else:
            print("\n[3/3] Updating world: rules, metrics, narrative...")
            new_rules = self._run_rules_step(turn, actor_outputs, triggered_events)
            self.scenario.metric_rules = new_rules
            print(f"  → Rules updated")

        if self.output_manager:
            self.output_manager.save_metric_rules(turn, new_rules)

        # Update metrics and generate narrative
        if self.progress_tracker:
            with self.progress_tracker.start_step(3, "") as step:
                new_metrics, narrative, notepad = self._run_metrics_step(
                    turn, actor_outputs, triggered_events, negotiation_record
                )
                step.update("Metrics and narrative updated")
        else:
            print("  Updating metrics and generating narrative...")
            new_metrics, narrative, notepad = self._run_metrics_step(
                turn, actor_outputs, triggered_events, negotiation_record
            )
            print(f"  → Metrics and narrative updated")

        if self.output_manager:
            self.output_manager.save_metrics_and_narrative(turn, new_metrics, narrative)
            self.output_manager.save_notepad(turn, notepad)
            self.output_manager.update_summary(turn, new_metrics)

        # Constitutional referee (optional sub-step of the world phase)
        if self.scenario.constitution:
            if self.progress_tracker:
                with self.progress_tracker.start_step(3, "") as step:
                    new_metrics, narrative = self._run_constitutional_referee_step(
                        turn, new_metrics, narrative, notepad=notepad
                    )
                    step.update("Constitution validated")
            else:
                print("  Validating against constitutional constraints...")
                new_metrics, narrative = self._run_constitutional_referee_step(
                    turn, new_metrics, narrative, notepad=notepad
                )
                print(f"  → Constitution validated")

            # Update saved metrics/narrative if they were corrected
            if self.output_manager:
                self.output_manager.save_metrics_and_narrative(turn, new_metrics, narrative)
                self.output_manager.update_summary(turn, new_metrics)

        # Update historical summary (sub-step of the world phase)
        if self.progress_tracker:
            with self.progress_tracker.start_step(3, "") as step:
                new_historical_summary = self._run_summarization_step(turn, narrative)
                step.update("Summary updated")
        else:
            print("  Updating historical summary...")
            new_historical_summary = self._run_summarization_step(turn, narrative)
            print(f"  → Summary updated")

        if self.output_manager:
            self.output_manager.save_historical_summary(turn, new_historical_summary)
            self._record_phase(turn, PHASE_WORLD)

        # Update scenario state
        self._update_scenario_state(new_metrics, narrative, new_historical_summary, notepad, turn, time_period)

        # Display turn costs
        turn_costs = self.cost_tracker.get_turn_costs(turn)
        if turn_costs:
            if self.progress_tracker:
                self.progress_tracker.complete_turn(turn, turn_costs.total_cost_usd, turn_costs.total_tokens)
            else:
                print(f"\n💰 Turn {turn} cost: ${turn_costs.total_cost_usd:.4f} ({turn_costs.total_tokens:,} tokens)")

        # Build and return result
        return TurnResult(
            turn=turn,
            time_period=time_period,
            triggered_events=triggered_events,
            actor_outputs=actor_outputs,
            metric_rules=new_rules,
            metrics=new_metrics,
            narrative=narrative,
            notepad=notepad,
        )

    def _record_phase(self, turn: int, phase: str) -> None:
        """Persist a completed phase, when there is somewhere to persist to."""
        if self.output_manager is not None:
            self.output_manager.record_phase(turn, phase)

    def _turn_dir(self, turn: int):
        """This turn's artifact directory, without creating it.

        Loading a skipped phase must never conjure an empty turn directory
        into existence: that would look like progress to resume detection.
        """
        from pathlib import Path

        if self.output_manager is None or self.output_manager.run_dir is None:
            raise ValueError(
                "Resuming from a later phase needs an output manager with a "
                "run directory holding this turn's earlier phases"
            )
        return Path(self.output_manager.run_dir) / f"turn-{turn:02d}"

    def _apply_actor_phase_state(
        self,
        turn: int,
        actor_outputs: dict[str, str],
        triggered_events: list[dict],
    ) -> None:
        """Apply what the actors wrote, so the world phase sees it.

        Statement ledgers and store records are Python-owned: they change only
        here, never inside the world phase. Runs before the rules step so the
        rest of the turn sees the updated ledgers.
        """
        statement_outcomes = self._process_statement_changes(
            turn, actor_outputs, triggered_events
        )
        applied = sum(
            1
            for outcomes in statement_outcomes.values()
            for outcome in outcomes
            if outcome.verdict == "applied"
        )
        if applied:
            print(f"  → {applied} statement change(s) applied")

        store_outcomes = self._process_store_changes(turn, actor_outputs)
        store_applied = sum(
            1
            for outcomes in store_outcomes.values()
            for outcome in outcomes
            if outcome.verdict == "applied"
        )
        if store_applied:
            print(f"  → {store_applied} store change(s) applied")

    def _load_events_phase(self, turn: int) -> list[dict]:
        """Reload a skipped events phase from this turn's artifacts.

        Re-enters each triggered event into the run's history, An interrupted
        turn never reached the metrics write that would have persisted them,
        so without this the rerun's event log silently drops the turn. Entries
        already present (a second resume of the same turn) are not duplicated.
        """
        import json

        events_file = self._turn_dir(turn) / "1-events.json"
        if not events_file.is_file():
            raise ValueError(
                f"Cannot resume turn {turn} after the events phase: "
                f"{events_file} is missing"
            )
        triggered: list[dict] = json.loads(events_file.read_text(encoding="utf-8"))
        # Emerging developments are bookkeeping over the evaluations, so the
        # persisted evaluations replay exactly: without this a resumed turn
        # renders and persists the previous turn's list (stale) instead of
        # this turn's. The update is idempotent over identical evaluations.
        evaluations_file = self._turn_dir(turn) / "1-event-evaluations.json"
        if evaluations_file.is_file():
            try:
                evaluations = json.loads(evaluations_file.read_text(encoding="utf-8"))
            except ValueError:
                evaluations = None
            if isinstance(evaluations, list):
                self._update_emerging_developments(turn, evaluations)
        elif self.scenario.config.emergent_events.track_unfired:
            print(
                f"  Warning: {evaluations_file.name} missing, emerging "
                "developments stay as restored"
            )
        known = {event.id: event for event in self.scenario.events}
        for entry in triggered:
            event_id = entry.get("id")
            if not event_id or any(
                log.get("turn") == turn and log.get("id") == event_id
                for log in self.scenario.event_log
            ):
                continue
            event_obj = known.get(event_id)
            repeatable = (
                event_id.startswith("emergent_")
                or event_obj is None
                or event_obj.can_repeat
            )
            self._record_occurrence(turn, event_id, repeatable=repeatable)
        return triggered

    def _load_negotiation_record(self, turn: int) -> str:
        """Reload the Game Master negotiation record from this turn's artifacts.

        Round prompts are never rerun on a resume into the world phase, so the
        record is rebuilt from the persisted messages rather than going empty:
        the rerun's metrics prompt then sees what the original saw.
        """
        import json

        try:
            messages_file = (
                self._turn_dir(turn) / "2-negotiations" / "messages.json"
            )
            entries = json.loads(messages_file.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            return ""
        if not isinstance(entries, list):
            return ""
        lines = [
            f"{entry.get('from')} → {entry.get('to')} "
            f"(round {entry.get('round')}): {entry.get('text')}"
            for entry in entries
            if isinstance(entry, dict)
        ]
        return "\n".join(lines)

    def _load_actors_phase(self, turn: int) -> dict[str, str]:
        """Reload a skipped actors phase and restore its Python-owned state.

        Actor responses are read back verbatim; statement ledgers, last
        responses and store records are restored from this turn's files with
        the same readers resume uses, so the world phase sees exactly what it
        would have seen had the actors just answered.
        """
        import json

        from .statements import parse_ledger_file

        actors_dir = self._turn_dir(turn) / "2-actors"
        outputs: dict[str, str] = {}
        for actor_id, actor in self.scenario.actors.items():
            response_file = actors_dir / f"{actor_id}.md"
            if not response_file.is_file():
                raise ValueError(
                    f"Cannot resume turn {turn} after the actors phase: "
                    f"{response_file} is missing"
                )
            outputs[actor_id] = response_file.read_text(encoding="utf-8")
            actor.last_actions = outputs[actor_id]
            ledger_file = actors_dir / f"{actor_id}-statements.md"
            if ledger_file.is_file():
                loaded = parse_ledger_file(ledger_file.read_text(encoding="utf-8"))
                if loaded:
                    actor.statements = loaded
        if self.scenario.store is not None:
            # Actor files are saved sequentially as each actor's writes apply,
            # so each holds the cumulative state: restore in actor order and
            # let the last file present win (a crash mid-step leaves exactly
            # the writes that had applied). Never touch 4-world-store.json
            # here: it holds post-world state, and the world phase is about
            # to rerun -- restoring it would apply every adjustment twice.
            restored = False
            for actor_id in self.scenario.actors:
                state_file = actors_dir / f"{actor_id}-store.json"
                if state_file.is_file():
                    self.scenario.store.restore(
                        json.loads(state_file.read_text(encoding="utf-8"))
                    )
                    restored = True
            if restored:
                self.scenario.store.current_turn = turn
        return outputs

    def _event_roll(self, turn: int, event_id: str) -> float:
        """Return a deterministic dice roll in [0, 1) for one event this turn.

        The roll is derived from the run seed, turn, and event id, so it is
        stable given the seed and independent of call order. This lets resume
        and branch reproduce identical rolls without persisting RNG state.
        """
        return random.Random(f"{self.random_seed}:{turn}:{event_id}").random()

    def _record_occurrence(self, turn: int, event_id: str, repeatable: bool) -> None:
        """Enter a fired event into the run's history and one-shot bookkeeping."""
        self.scenario.occurred_events.add(event_id)
        self.scenario.event_log.append({"turn": turn, "id": event_id})
        if not repeatable:
            self._mark_event_occurred(event_id)

    def _resolve_event_groups(
        self,
        turn: int,
        groups: list,
        pending_groups: dict,
        group_weights: dict,
        force_ids: set,
        triggered: list,
        evaluations: list,
        suppress_ids: Optional[set] = None,
    ) -> None:
        """Settle every mutually exclusive family that is live this turn.

        A group consumes one seeded roll whatever its size, keyed on the group
        id rather than an event id, so adding a member does not shift the dice
        for the others. An ``exactly_one`` group resolves even when the events
        step listed none of its members: that is the whole point of declaring
        one, and the default member carries it.

        A forced member wins its group, in any turn: forcing overrides
        ``due_turns`` as it overrides an event's own gate. A member suppressed
        this turn never fires, even when the default or the run's history would
        elect it; the group then fires nothing.
        """
        from .event_groups import GroupResolution, resolve_group

        suppress_ids = suppress_ids or set()
        for group in groups:
            if not self._group_live(group, turn, force_ids):
                continue
            forced_members = tuple(m for m in group.members if m in force_ids)
            pending = pending_groups.get(group.id, [])
            if not pending and group.resolution != "exactly_one" and not forced_members:
                continue

            weights = group_weights.get(group.id, {})
            roll = self._event_roll(turn, f"group:{group.id}")
            outcome = resolve_group(
                group,
                weights,
                roll,
                event_log=self.scenario.event_log,
                turn=turn,
                forced=forced_members,
            )
            if outcome.chosen is not None and outcome.chosen in suppress_ids:
                outcome = GroupResolution(
                    group.id, None, "suppressed", f"'{outcome.chosen}' suppressed by event override"
                )

            for evaluation in pending:
                member_id = evaluation.get("id")
                evaluation["group_roll"] = roll
                evaluation["group_basis"] = outcome.basis
                if member_id in suppress_ids:
                    evaluation["suppressed"] = True
                if member_id == outcome.chosen:
                    evaluation["triggered"] = True
                    if outcome.basis == "forced":
                        evaluation["forced"] = True
                else:
                    evaluation["triggered"] = False
                    evaluation["suppressed_by_group"] = group.id

            if outcome.chosen is None:
                print(f"    Group {group.id}: no member fires ({outcome.detail})")
                continue

            event_obj = next(
                (e for e in self.scenario.events if e.id == outcome.chosen), None
            )
            if event_obj is None:
                print(
                    f"  Warning: Group {group.id} chose '{outcome.chosen}', which is not "
                    f"an event in this scenario; nothing fires."
                )
                continue

            # Measured before the occurrence is recorded, which would otherwise
            # make every forced one-shot look already spent.
            bypassed = (
                self._forced_bypasses(event_obj, turn) if outcome.basis == "forced" else []
            )
            print(
                f"  ✓ Event triggered: {outcome.chosen} "
                f"(group {group.id}, {outcome.basis}: {outcome.detail})"
            )
            self._record_occurrence(turn, outcome.chosen, repeatable=event_obj.can_repeat)

            # A member the events step never listed still has to reach the rest
            # of the turn, so synthesise the record the downstream steps read.
            listed = next(
                (e for e in pending if e.get("id") == outcome.chosen), None
            )
            if listed is None:
                record = {
                    "id": outcome.chosen,
                    "probability": weights.get(outcome.chosen, 0.0),
                    "event_group": group.id,
                    "group_roll": roll,
                    "group_basis": outcome.basis,
                    "triggered": True,
                    "unlisted_by_model": True,
                }
                if outcome.basis == "forced":
                    record["forced"] = True
                    record["probability"] = None
                    if bypassed:
                        record["forced_past"] = bypassed
                pending.append(record)
                pending_groups[group.id] = pending
                evaluations.append(record)
                triggered.append({"id": outcome.chosen, "probability": record["probability"]})
            else:
                if bypassed:
                    listed["forced_past"] = bypassed
                triggered.append(
                    {"id": outcome.chosen, "probability": listed.get("probability", 0.0)}
                )

    @staticmethod
    def _group_live(group, turn: int, force_ids: set) -> bool:
        """A group resolves in its due turns, or in any turn a member is forced."""
        return group.is_due(turn) or any(m in force_ids for m in group.members)

    def _forced_bypasses(self, event_obj, turn: int) -> list[str]:
        """Name the checks a forced event would otherwise have failed this turn."""
        bypassed: list[str] = []
        if event_obj.eligible:
            from .validator import eval_boolean_expression

            try:
                if not eval_boolean_expression(
                    event_obj.eligible, build_expression_env(self.scenario, turn)
                ):
                    bypassed.append(f"eligibility gate: {event_obj.eligible}")
            except (NameError, ValueError, TypeError, SyntaxError):
                pass
        if event_obj.occurred and not event_obj.can_repeat:
            bypassed.append("already occurred and cannot repeat")
        return bypassed

    def _fire_unlisted_forced(
        self,
        turn: int,
        force_ids: set,
        grouped_members: dict,
        triggered: list,
        evaluations: list,
    ) -> None:
        """Fire forced events the events step did not list (or listed unusably).

        The override puts the event in the triggered list whatever the model
        judged; whether the narrative honours it stays with the Game Master.
        Group members are left to ``_resolve_event_groups``, where a forced
        member wins its family.
        """
        fired = {
            e.get("id") for e in evaluations if isinstance(e, dict) and e.get("triggered")
        }
        for event_id in sorted(force_ids):
            if event_id in fired or event_id in grouped_members:
                continue
            event_obj = next((e for e in self.scenario.events if e.id == event_id), None)
            if event_obj is None:
                print(f"  Warning: Forced event '{event_id}' is not in this scenario; ignored.")
                continue
            record: dict = {
                "id": event_id,
                "probability": None,
                "triggered": True,
                "forced": True,
                "unlisted_by_model": True,
            }
            bypassed = self._forced_bypasses(event_obj, turn)
            if bypassed:
                record["forced_past"] = bypassed
            evaluations.append(record)
            triggered.append({"id": event_id, "probability": None})
            print(f"  ✓ Event triggered (forced, not listed by the events step): {event_id}")
            self._record_occurrence(turn, event_id, repeatable=event_obj.can_repeat)

    def _event_override_for_turn(self, turn: int) -> tuple[set[str], set[str]]:
        """Return (forced ids, suppressed ids) for this turn.

        Suppression wins over forcing for the same id, keeping behaviour
        unambiguous for legacy configs (the CLI rejects the combination).
        """
        overrides = self.scenario.config.event_overrides
        if overrides is None:
            return set(), set()
        force_ids, suppress_ids = overrides.for_turn(turn)
        return force_ids - suppress_ids, suppress_ids

    def _run_events_step(self, turn: int) -> list[dict]:
        """Phase 1 (events): Determine which events occur.

        Returns:
            List of triggered events with their probabilities
        """
        triggered, evaluations = self._evaluate_events(turn)
        if self.output_manager:
            self.output_manager.save_event_evaluations(turn, evaluations)
        self._update_emerging_developments(turn, evaluations)
        return triggered

    def _update_emerging_developments(self, turn: int, evaluations: list[dict]) -> None:
        """Carry unfired emergent proposals forward as emerging developments.

        Opt-in via ``emergent_events.track_unfired``; scenarios that enable only
        emergent events keep their one-shot semantics. While tracking is on: a
        proposal that did not fire stays on the books for up to
        ``emergent_events.window_turns`` consecutive turns so later turns can
        re-list it at whatever probability they then judge it to have; a
        proposal that fires
        occurred and leaves the list; a proposal that is not repeated has
        fizzled and is dropped. Python owns only this bookkeeping -- what a
        development means, and how likely it is, stay with the LLM steps, which
        read the tracked notepad section that prompts.py renders from this
        list.
        """
        cfg = self.scenario.config.emergent_events
        if not (cfg.enabled and cfg.track_unfired):
            self.scenario.emerging_developments = []
            return

        proposed_now: dict[str, dict] = {}
        fired_now: set[str] = set()
        for entry in evaluations:
            if not isinstance(entry, dict) or not entry.get("emergent"):
                continue
            event_id = entry.get("id")
            if not isinstance(event_id, str):
                continue
            if entry.get("skipped"):
                continue
            if entry.get("triggered"):
                fired_now.add(event_id)
            else:
                proposed_now[event_id] = entry

        carried: list[EmergingDevelopment] = []
        for dev in self.scenario.emerging_developments:
            if dev.id in fired_now:
                continue
            if dev.id in proposed_now:
                dev.last_turn = turn
                carried.append(dev)
            else:
                print(f"  Emerging development fizzled: {dev.id}")

        tracked_ids = {dev.id for dev in carried}
        for event_id, entry in proposed_now.items():
            if event_id in tracked_ids:
                continue
            description = entry.get("description")
            carried.append(
                EmergingDevelopment(
                    id=event_id,
                    description=description.strip() if isinstance(description, str) else "",
                    first_turn=turn,
                    last_turn=turn,
                )
            )

        still_open: list[EmergingDevelopment] = []
        for dev in carried:
            if dev.appearances >= cfg.window_turns:
                print(
                    f"  Emerging development window closed without firing: "
                    f"{dev.id} (listed {dev.appearances}x)"
                )
            else:
                still_open.append(dev)

        self.scenario.emerging_developments = still_open

    def _fetch_candidate_events(
        self, turn: int, system: str, user: str
    ) -> Optional[list]:
        """Get the candidate-event list from the LLM for one turn.

        Tries the provider-native structured path when ``llm.structured_outputs``
        is active ("true", or "auto" while the model is not known-unsupported),
        otherwise uses the legacy text path (extract_json_array + one format-fix
        retry).

        Returns:
            The candidate list, or None when the legacy path ends in an
            unrecoverable parse failure (caller records the parse-failure
            marker and proceeds with zero events).
        """
        candidates, io_records = self._fetch_sample(turn, system, user)
        for task_name, sys, usr, response in io_records:
            # Replay on this thread: the recording wrapper buffered the call
            # on the worker's thread-local, which _record_llm_call cannot see.
            self._llm_io_context.pending = (sys, usr, response)
            self._record_llm_call(turn, task_name, response)
        return candidates

    def _fetch_sample(
        self, turn: int, system: str, user: str
    ) -> tuple[Optional[list], list[tuple[str, str, str, LLMResponse]]]:
        """Elicit one candidate-event list without recording anything.

        Thread-safe by construction: the LLM call, parsing, and format-fix
        retry touch only the arguments, the shared (thread-safe) client, and
        the prompt builder's read-only lookups. Callers replay the returned
        I/O records through ``_record_llm_call`` on the main thread, which
        owns cost tracking and transcript persistence.

        Returns:
            Tuple of (candidate list or None on unrecoverable parse failure,
            I/O records as (task_name, system, user, response) tuples in the
            order the calls were made).
        """
        mode = self._structured_events_mode
        try_structured = mode == "true" or (
            mode == "auto" and not self._structured_events_unsupported
        )
        io_records: list[tuple[str, str, str, LLMResponse]] = []

        if try_structured:
            from .schemas import EVENTS_SCHEMA_NAME, events_array_schema

            schema = events_array_schema(
                emergent=self.scenario.config.emergent_events.enabled
            )
            try:
                response = self.llm_clients["events"].complete_structured(
                    system, user, schema, EVENTS_SCHEMA_NAME
                )
            except (LLMUnsupportedStructuredError, AttributeError, NotImplementedError) as e:
                # AttributeError/NotImplementedError cover injected clients that
                # predate complete_structured – treat them as unsupported too.
                if mode == "true":
                    raise LLMError(
                        "llm.structured_outputs is 'true' but the events model "
                        f"does not support structured output: {e}"
                    ) from e
                self._structured_events_unsupported = True
                print(
                    "  Info: Events model does not support structured outputs; "
                    "using legacy JSON parsing for the rest of this run."
                )
            else:
                io_records.append(("events", system, user, response))
                data = response.structured_data
                if isinstance(data, list):
                    # Per-event validation downstream handles bad items.
                    return data, io_records
                # Defensive: a strict schema should guarantee a list. Treat
                # anything else like a parse failure of the structured path.
                if mode == "true":
                    raise LLMError(
                        "Structured events response was not a JSON array "
                        f"(got {type(data).__name__})."
                    )
                print(
                    "  Warning: Structured events response was not a JSON array; "
                    "falling back to legacy parsing."
                )

        # Legacy text path: parse, then one format-fix retry.
        response = self.llm_clients["events"].complete(system, user)
        io_records.append(("events", system, user, response))

        try:
            return response.extract_json_array(), io_records
        except (json.JSONDecodeError, ValueError, LLMParseError) as e:
            print(f"  Warning: Could not parse events response: {e}")
            print(f"  Response was: {response.content[:200]}...")

            # Retry once with format-fix prompt
            try:
                fix_system, fix_user = self.prompt_builder.build_format_fix_events_prompt(
                    turn, response.content
                )
                fix_response = self.llm_clients["events"].complete(fix_system, fix_user)
                io_records.append(("events:format_fix", fix_system, fix_user, fix_response))
                candidate_events = fix_response.extract_json_array()
                print("  ✓ Events format fixed on retry")
                return candidate_events, io_records
            except Exception as fix_e:
                print(f"  Warning: Events format-fix retry failed: {fix_e}")
                return None, io_records

    def _evaluate_events(self, turn: int) -> tuple[list[dict], list[dict]]:
        """Evaluate candidate events and roll the seeded dice.

        With ``llm.probability_samples > 1``, the candidate list is elicited
        multiple times and per-event probabilities are aggregated (mean with
        absent-as-zero over valid samples) before the single dice roll.

        Returns:
            Tuple of (triggered_events, evaluations). ``triggered_events`` keeps
            the legacy shape (the raw LLM event dicts) for 1-events.json.
            ``evaluations`` is the full per-event record for
            1-event-evaluations.json.
        """
        system, user = self.prompt_builder.build_events_prompt(turn)

        n_samples = self.scenario.config.llm.probability_samples
        samples: list[list] = []
        if n_samples == 1:
            candidates = self._fetch_candidate_events(turn, system, user)
            if candidates is not None:
                samples.append(candidates)
        else:
            # Independent elicitations run concurrently; executor.map preserves
            # input order, so the recorded per-sample arrays stay deterministic.
            # I/O recording is replayed on this thread (see _fetch_sample):
            # the recording wrapper buffers on the worker's thread-local,
            # which _record_llm_call cannot see.
            with ThreadPoolExecutor(max_workers=min(n_samples, 8)) as executor:
                results = list(
                    executor.map(lambda _: self._fetch_sample(turn, system, user), range(n_samples))
                )
            for candidates, io_records in results:
                for task_name, sys, usr, response in io_records:
                    self._llm_io_context.pending = (sys, usr, response)
                    self._record_llm_call(turn, task_name, response)
                if candidates is not None:
                    samples.append(candidates)

        if samples and n_samples > 1:
            # Threads complete in scheduling order, so without this the
            # recorded per-sample arrays would permute run to run. Sorting by
            # canonical form keeps artifacts deterministic given the elicited
            # multiset; aggregation (mean, absent-as-zero) is order-invariant.
            samples = sorted(samples, key=lambda s: json.dumps(s, sort_keys=True))

        if not samples:
            # Every elicitation ended in an unrecoverable parse failure. Make
            # the silent-bias case visible in the artifact so a parse failure
            # cannot be mistaken for "no events this turn".
            print(
                "  Warning: Events step ended with zero events due to a parse "
                "failure (recorded in event-evaluations artifact)."
            )
            return [], [{"parse_failure": True, "triggered": False}]

        sample_skipped: list[dict] = []
        if n_samples == 1:
            candidate_events = samples[0]
        else:
            if len(samples) < n_samples:
                print(
                    f"  Warning: Only {len(samples)}/{n_samples} event samples "
                    "were usable; aggregating over the valid ones."
                )
            candidate_events, sample_skipped = self._aggregate_event_samples(samples)

        force_ids, suppress_ids = self._event_override_for_turn(turn)

        triggered: list[dict] = []
        evaluations: list[dict] = list(sample_skipped)

        emergent_cfg = self.scenario.config.emergent_events
        emergent_accepted = 0

        # Mutually exclusive families: one roll per group, after the loop.
        groups = list(getattr(self.scenario.config, "event_groups", []) or [])
        grouped_members = {m: g for g in groups for m in g.members}
        pending_groups: dict[str, list[dict]] = {}
        group_weights: dict[str, dict[str, float]] = {}

        for event_data in candidate_events:
            if not isinstance(event_data, dict) or "id" not in event_data or "probability" not in event_data:
                print(f"  Warning: Skipping invalid event data: {event_data}")
                evaluations.append(
                    {
                        "id": event_data.get("id") if isinstance(event_data, dict) else None,
                        "skipped": "Invalid event data (missing id or probability)",
                        "triggered": False,
                    }
                )
                continue

            event_id = event_data["id"]
            probability = event_data["probability"]

            # Classify: listed event, emergent proposal, or unknown.
            event_obj = next((e for e in self.scenario.events if e.id == event_id), None)
            is_emergent = event_obj is None and bool(event_data.get("emergent"))

            if event_obj is None and not is_emergent:
                print(f"  Warning: Unknown event '{event_id}', skipping")
                evaluation = {key: value for key, value in event_data.items()}
                evaluation["skipped"] = f"Unknown event '{event_id}'"
                evaluation["triggered"] = False
                evaluations.append(evaluation)
                continue

            if event_obj is not None and event_id in force_ids:
                # A forced event fires whatever its gate and one-shot status;
                # record what the override overrode, for analysis.
                bypassed = self._forced_bypasses(event_obj, turn)
                if bypassed:
                    event_data["forced_past"] = bypassed
            elif event_obj is not None:
                # Deterministic eligibility gate: a candidate for an event whose
                # declared `Eligible:` expression is false this turn is rejected
                # regardless of the probability the model attached to it.
                if event_obj.eligible:
                    from .validator import eval_boolean_expression

                    try:
                        gate_open = eval_boolean_expression(
                            event_obj.eligible, build_expression_env(self.scenario, turn)
                        )
                    except (NameError, ValueError, TypeError, SyntaxError) as exc:
                        print(
                            f"  Warning: Eligibility expression for '{event_id}' "
                            f"could not be evaluated ({exc}); treating gate as open."
                        )
                        gate_open = True
                    if not gate_open:
                        print(f"  Warning: Skipping '{event_id}': eligibility gate false this turn")
                        evaluation = {key: value for key, value in event_data.items()}
                        evaluation["skipped"] = (
                            f"Eligibility gate false this turn: {event_obj.eligible}"
                        )
                        evaluation["triggered"] = False
                        evaluations.append(evaluation)
                        continue

                # One-shot discipline: an already-occurred non-repeatable event
                # is never re-rolled, no matter how insistently the model
                # re-proposes it (the always-eligible contract names ids that
                # outlive their own occurrence).
                if event_obj.occurred and not event_obj.can_repeat:
                    evaluation = {key: value for key, value in event_data.items()}
                    evaluation["skipped"] = "Event already occurred and cannot repeat"
                    evaluation["triggered"] = False
                    evaluations.append(evaluation)
                    continue

            if event_obj is not None:
                # Keep artifacts tidy: drop the extended-contract filler fields
                # that listed events carry when emergent events are enabled.
                if not event_data.get("emergent"):
                    event_data.pop("emergent", None)
                if event_data.get("description") == "":
                    event_data.pop("description", None)

            if is_emergent:
                skip_reason = None
                description = event_data.get("description")
                if not emergent_cfg.enabled:
                    skip_reason = "Emergent events are disabled for this scenario"
                elif not isinstance(description, str) or not description.strip():
                    skip_reason = "Emergent event missing description"
                if skip_reason:
                    print(f"  Warning: Skipping emergent event '{event_id}': {skip_reason}")
                    evaluation = {key: value for key, value in event_data.items()}
                    evaluation["skipped"] = skip_reason
                    evaluation["triggered"] = False
                    evaluations.append(evaluation)
                    continue

            # Validate probability
            if not isinstance(probability, (int, float)) or not 0 <= probability <= 1:
                print(f"  Warning: Invalid probability {probability} for {event_id}, skipping")
                evaluation = {key: value for key, value in event_data.items()}
                evaluation["skipped"] = f"Invalid probability {probability}"
                evaluation["triggered"] = False
                evaluations.append(evaluation)
                continue

            if is_emergent:
                if emergent_accepted >= emergent_cfg.max_per_turn:
                    print(
                        f"  Warning: Skipping emergent event '{event_id}': "
                        f"exceeds emergent_events.max_per_turn ({emergent_cfg.max_per_turn})"
                    )
                    evaluation = {key: value for key, value in event_data.items()}
                    evaluation["skipped"] = (
                        f"Exceeds emergent_events.max_per_turn ({emergent_cfg.max_per_turn})"
                    )
                    evaluation["triggered"] = False
                    evaluations.append(evaluation)
                    continue

                # Normalize the id so emergent events are recognizable in all
                # artifacts and cannot collide with listed event ids.
                if not event_id.startswith("emergent_"):
                    event_data["id_normalized_from"] = event_id
                    event_id = f"emergent_{event_id}"
                    event_data["id"] = event_id

                # Guardrail: cap the proposed probability at the scenario policy.
                if probability > emergent_cfg.max_probability:
                    event_data["probability_capped_from"] = probability
                    probability = emergent_cfg.max_probability
                    event_data["probability"] = probability

                event_data["emergent"] = True
                emergent_accepted += 1

            # Members of a mutually exclusive family do not roll their own
            # dice. Their probabilities become the family's relative weights
            # and one roll decides the whole group, after this loop.
            group = grouped_members.get(event_id)
            if group is not None and not self._group_live(group, turn, force_ids):
                # A member never rolls its own dice. Outside the group's due
                # turns the family is not resolving at all, so a candidate the
                # model listed anyway is dropped rather than falling through to
                # an individual roll it was never meant to have.
                evaluation = {key: value for key, value in event_data.items()}
                evaluation["skipped"] = (
                    f"Member of event group '{group.id}', which does not resolve this turn"
                )
                evaluation["triggered"] = False
                evaluations.append(evaluation)
                continue

            if group is not None:
                evaluation = {key: value for key, value in event_data.items()}
                evaluation["probability"] = probability
                evaluation["event_group"] = group.id
                pending_groups.setdefault(group.id, []).append(evaluation)
                if event_id not in suppress_ids:
                    group_weights.setdefault(group.id, {})[event_id] = probability
                evaluations.append(evaluation)
                continue

            roll = self._event_roll(turn, event_id)

            # Start the evaluation record with any extra fields the LLM returned.
            evaluation = {key: value for key, value in event_data.items()}
            evaluation["probability"] = probability
            evaluation["roll"] = roll

            forced = event_id in force_ids
            suppressed = event_id in suppress_ids

            if forced and suppressed:
                # Suppression wins over forcing to keep behavior unambiguous.
                forced = False

            if suppressed:
                is_triggered = False
                evaluation["suppressed"] = True
            elif forced:
                is_triggered = True
                evaluation["forced"] = True
            else:
                is_triggered = roll < probability

            evaluation["triggered"] = is_triggered

            if is_triggered:
                triggered.append(event_data)
                label = f"{event_id} (emergent)" if is_emergent else event_id
                if forced:
                    print(f"  ✓ Event triggered (forced): {label} (p={probability:.2%})")
                else:
                    print(f"  ✓ Event triggered: {label} (p={probability:.2%}, roll={roll:.2f})")

                # Every triggered event enters the occurred-events record,
                # repeatable or not. The record is history: it answers "what
                # happened in this run", which gate judgments, precursor
                # analysis and every downstream report need. Suppression of
                # one-shot events is a separate concern carried by
                # ``Event.occurred``, set below only where it applies.
                self._record_occurrence(turn, event_id, repeatable=is_emergent or event_obj.can_repeat)
            else:
                if suppressed:
                    print(f"    Event suppressed: {event_id} (p={probability:.2%})")
                else:
                    print(f"    Event not triggered: {event_id} (p={probability:.2%}, roll={roll:.2f})")

            evaluations.append(evaluation)

        self._fire_unlisted_forced(turn, force_ids, grouped_members, triggered, evaluations)

        self._resolve_event_groups(
            turn,
            groups,
            pending_groups,
            group_weights,
            force_ids,
            triggered,
            evaluations,
            suppress_ids=suppress_ids,
        )

        return triggered, evaluations

    @staticmethod
    def _aggregate_event_samples(samples: list[list]) -> tuple[list[dict], list[dict]]:
        """Aggregate candidate events from multiple elicitation samples.

        Per event id, the aggregated probability is the mean across samples,
        counting samples where the id is absent as 0 (absence means the event's
        conditions were judged not met). Extra fields (for example emergent
        descriptions) come from the first appearance.

        Returns:
            Tuple of (aggregated_candidates, skipped_evaluations). Skipped
            evaluations record per-sample entries that were malformed, tagged
            with the sample index.
        """
        n = len(samples)
        order: list[str] = []
        entries: dict[str, dict] = {}
        sample_values: dict[str, list[float]] = {}
        present_counts: dict[str, int] = {}
        skipped: list[dict] = []

        for index, sample in enumerate(samples):
            seen_in_sample: set[str] = set()
            for event_data in sample:
                probability = event_data.get("probability") if isinstance(event_data, dict) else None
                if (
                    not isinstance(event_data, dict)
                    or not isinstance(event_data.get("id"), str)
                    or not isinstance(probability, (int, float))
                    or isinstance(probability, bool)
                    or not 0 <= probability <= 1
                ):
                    skipped.append(
                        {
                            "id": event_data.get("id") if isinstance(event_data, dict) else None,
                            "sample": index,
                            "skipped": "Invalid event data in sample (missing id or invalid probability)",
                            "triggered": False,
                        }
                    )
                    continue

                event_id = event_data["id"]
                if event_id in seen_in_sample:
                    # Duplicate id within one sample: first occurrence wins.
                    continue
                seen_in_sample.add(event_id)

                if event_id not in entries:
                    order.append(event_id)
                    entries[event_id] = dict(event_data)
                    sample_values[event_id] = [0.0] * n
                    present_counts[event_id] = 0
                sample_values[event_id][index] = float(probability)
                present_counts[event_id] += 1

        aggregated: list[dict] = []
        for event_id in order:
            entry = entries[event_id]
            values = sample_values[event_id]
            entry["probability"] = sum(values) / n
            entry["probability_samples"] = values
            entry["samples_present"] = present_counts[event_id]
            entry["n_samples"] = n
            aggregated.append(entry)

        return aggregated, skipped

    def _run_negotiations(
        self,
        turn: int,
        triggered_events: list[dict],
        writers: Optional[list[str]] = None,
        unavailable: Optional[dict[str, str]] = None,
    ) -> tuple[dict[str, list], dict[str, list], dict[str, list]]:
        """Optional private rounds before the action write-up.

        Each round every participant is asked for notes simultaneously (so
        prompts run in parallel, like the actors step); delivered notes join
        each recipient's inbox for the next round and for the final actions.
        The loop runs at least the planned ``rounds`` and at most
        ``max_rounds``, seats every actor not capped by ``actor_rounds``,
        and stops early on a silent round past the planned rounds: with no
        new information a further round only spends money.

        ``writers`` optionally restricts who sends notes (live games pass the
        model-played actors: human teams negotiate face-to-face in the room).
        ``unavailable`` maps actor ids to a rejection reason for notes
        addressed to them. Delivery policy (unknown/self/contacts) still
        applies against the full cast.

        Returns ``(inboxes, outboxes, delivered_all)``: notes received per
        actor, notes sent plus delivery failures per actor (a sender that
        never sees its own offer cannot act on the reply, and an undelivered
        note must say so rather than read as ignored), and every delivered
        note for the Game Master record.
        """
        from .negotiations import (
            deliver,
            parse_message_block,
            participants_for_round,
            render_inbox,
            render_sent,
        )

        cfg = self.scenario.config.negotiations
        actor_ids = list(self.scenario.actors.keys())
        writing = list(writers) if writers is not None else list(actor_ids)
        inboxes: dict[str, list] = {actor_id: [] for actor_id in actor_ids}
        outboxes: dict[str, dict] = {
            actor_id: {"sent": [], "rejected": []} for actor_id in actor_ids
        }
        delivered_all: list = []
        if not cfg.enabled:
            return inboxes, outboxes, delivered_all
        if self.output_manager is not None:
            # A rerun replaces the aborted attempt wholesale: without this,
            # messages.json would merge notes from both attempts and stale
            # round-NN.md files from a longer earlier attempt would remain.
            # (Actor outputs behave the same way -- rerun files overwrite.)
            import shutil

            shutil.rmtree(
                self._turn_dir(turn) / "2-negotiations", ignore_errors=True
            )
        planned = max(int(cfg.rounds), 1)
        # ``rounds`` is a guaranteed minimum, so the round cap -- and the
        # participation limit -- is the larger of the two. (A config override
        # such as ``negotiations.rounds=3`` leaves ``max_rounds`` at its
        # loaded default; using ``max_rounds`` alone would silently stop
        # after round 1.)
        cap = max(int(cfg.max_rounds), planned)

        def reachable_for(writer_id: str) -> list[str]:
            """Recipients a note from this writer could actually reach."""
            allowed = cfg.contacts.get(writer_id)
            if allowed is None:
                allowed = [a for a in actor_ids if a != writer_id]
            closed = {k.lower() for k in (unavailable or {})}
            known = {a.lower() for a in actor_ids}
            return [
                a for a in allowed
                if a != writer_id and a.lower() in known and a.lower() not in closed
            ]

        # A writer with nobody to write to (live games where every other
        # actor is human-played, or an empty contacts list) would burn a paid
        # call per round for notes that can only bounce: it sits out.
        writing = [w for w in writing if reachable_for(w)]

        round_no = 0
        while round_no < cap:
            round_no += 1
            participants = participants_for_round(
                writing, round_no, cap, cfg.actor_rounds
            )
            if not participants:
                break

            round_delivered: list = []
            round_rejected: list = []
            round_malformed: list[str] = []

            def run_note(writer_id: str) -> tuple[str, LLMResponse, object]:
                client = self.client_for_actor(writer_id)
                reachable = reachable_for(writer_id)
                box = outboxes[writer_id]
                system, user = self.prompt_builder.build_actor_prompt(
                    writer_id,
                    turn,
                    triggered_events,
                    previous_actions=self.scenario.actors[writer_id].last_actions,
                    negotiation_messages=render_inbox(inboxes[writer_id]),
                    negotiation_outbox=render_sent(box["sent"], box["rejected"]),
                    negotiation_instructions=(
                        f"## Private negotiations (round {round_no})\n\n"
                        "Before actions are decided, you may send short private "
                        "notes to other actors: offers, warnings, requests, "
                        "reactions to what they sent you. Only the recipients "
                        "see your notes -- though a recipient may quote them "
                        "onward, so nothing private is guaranteed to stay "
                        "private.\n\n"
                        f"You may write to: {', '.join(reachable) if reachable else '(no one)'}. "
                        "If you have nothing worth sending, stay silent."
                    ),
                    negotiation_round=True,
                )
                response = client.complete(system, user)
                pending = getattr(self._llm_io_context, "pending", None)
                self._llm_io_context.pending = None
                return writer_id, response, pending

            if len(participants) > 1:
                with ThreadPoolExecutor(max_workers=min(len(participants), 8)) as executor:
                    futures = {
                        executor.submit(run_note, writer_id): writer_id
                        for writer_id in participants
                    }
                    replies: dict[str, str] = {}
                    for future in as_completed(futures):
                        writer_id, response, pending = future.result()
                        if pending is not None:
                            self._llm_io_context.pending = pending
                        self._record_llm_call(
                            turn, f"negotiation:{writer_id}:r{round_no}", response
                        )
                        replies[writer_id] = response.content
            else:
                writer_id = participants[0]
                _, response, pending = run_note(writer_id)
                if pending is not None:
                    self._llm_io_context.pending = pending
                self._record_llm_call(
                    turn, f"negotiation:{writer_id}:r{round_no}", response
                )
                replies = {writer_id: response.content}

            # Deliver in actor order so the artifacts read deterministically
            # whatever order the threads finished in.
            for writer_id in participants:
                entries, malformed = parse_message_block(
                    replies[writer_id], round_no, writer_id
                )
                round_malformed.extend(f"{writer_id}: {line}" for line in malformed)
                delivered, rejected = deliver(
                    entries, writer_id, round_no, actor_ids, cfg.contacts,
                    unavailable=unavailable,
                )
                for message in delivered:
                    inboxes[message.recipient].append(message)
                    outboxes[writer_id]["sent"].append(message)
                    delivered_all.append(message)
                for item in rejected:
                    outboxes[writer_id]["rejected"].append(item)
                round_delivered.extend(delivered)
                round_rejected.extend(rejected)

            if self.output_manager:
                self.output_manager.save_negotiation_round(
                    turn, round_no, round_delivered, round_rejected, round_malformed
                )
            print(
                f"  → Negotiation round {round_no}: "
                f"{len(round_delivered)} delivered, {len(round_rejected)} rejected"
            )
            if not round_delivered and round_no >= planned:
                break

        return inboxes, outboxes, delivered_all

    def generate_actor_action(
        self,
        actor_id: str,
        turn: int,
        triggered_events: list[dict],
        negotiation_messages: str = "",
        negotiation_outbox: str = "",
    ) -> tuple[str, LLMResponse, object]:
        """Generate one actor's action write-up: prompt, call, raw parts.

        Shared by the actors step and live games with model-played actors, so
        a model playing an actor in a workshop answers exactly as it would in
        a simulated turn. Returns ``(content, response, pending_io)`` where the
        pending transcript replays on the calling thread -- the recording
        wrapper buffers per thread, which the main thread cannot see, so the
        caller replays it before ``_record_llm_call`` or the transcript is
        silently never written.
        """
        client = self.client_for_actor(actor_id)
        system, user = self.prompt_builder.build_actor_prompt(
            actor_id,
            turn,
            triggered_events,
            previous_actions=self.scenario.actors[actor_id].last_actions,
            negotiation_messages=negotiation_messages,
            negotiation_outbox=negotiation_outbox,
        )
        response = client.complete(system, user)
        pending = getattr(self._llm_io_context, "pending", None)
        self._llm_io_context.pending = None
        return response.content, response, pending

    def _run_actors_step(
        self,
        turn: int,
        triggered_events: list[dict],
        negotiation_inboxes: Optional[dict[str, list]] = None,
        negotiation_outboxes: Optional[dict[str, dict]] = None,
    ) -> dict[str, str]:
        """Phase 2: Get actions from each actor.

        Args:
            turn: Current turn number
            triggered_events: List of events that occurred
            negotiation_inboxes: Private notes per actor from the negotiation
                rounds, rendered into each recipient's prompt. Empty when
                negotiations are off or nobody wrote.
            negotiation_outboxes: Per actor, the notes it sent plus its
                delivery failures, rendered into its own prompt so it can act
                on replies to its offers.

        Returns:
            Dict mapping actor_id to their markdown output
        """
        from .negotiations import render_inbox, render_sent

        outputs = {}
        actor_ids = list(self.scenario.actors.keys())
        inboxes = negotiation_inboxes or {}
        outboxes = negotiation_outboxes or {}

        def _outbox(actor_id: str) -> str:
            box = outboxes.get(actor_id, {})
            return render_sent(box.get("sent", []), box.get("rejected", []))

        def run_actor(actor_id: str) -> tuple[str, LLMResponse, object]:
            """Execute one actor prompt and return raw response plus I/O record."""
            _, response, pending = self.generate_actor_action(
                actor_id, turn, triggered_events,
                negotiation_messages=render_inbox(inboxes.get(actor_id, [])),
                negotiation_outbox=_outbox(actor_id),
            )
            return actor_id, response, pending

        # Parallelize actor prompts when possible (independent prompts)
        if len(actor_ids) > 1:
            max_workers = min(len(actor_ids), 8)
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                futures = {executor.submit(run_actor, actor_id): actor_id for actor_id in actor_ids}

                for future in as_completed(futures):
                    actor_id, response, pending = future.result()
                    if pending is not None:
                        self._llm_io_context.pending = pending
                    self._record_llm_call(turn, f"actor:{actor_id}", response)
                    outputs[actor_id] = response.content
                    self.scenario.actors[actor_id].last_actions = response.content

                    if self.output_manager:
                        self.output_manager.save_actor_output(turn, actor_id, response.content)

            # Keep output ordering deterministic for downstream consumers/tests
            return {actor_id: outputs[actor_id] for actor_id in actor_ids}

        # Fallback to sequential flow for single-actor scenarios
        for actor_id in actor_ids:
            actor = self.scenario.actors[actor_id]
            print(f"  → {actor.name}...")

            content, response, pending = self.generate_actor_action(
                actor_id, turn, triggered_events,
                negotiation_messages=render_inbox(inboxes.get(actor_id, [])),
                negotiation_outbox=_outbox(actor_id),
            )
            if pending is not None:
                self._llm_io_context.pending = pending
            self._record_llm_call(turn, f"actor:{actor_id}", response)
            outputs[actor_id] = content

            # Update actor's last actions in scenario
            self.scenario.actors[actor_id].last_actions = response.content

            # Write immediately if output manager is present
            if self.output_manager:
                self.output_manager.save_actor_output(turn, actor_id, response.content)

        return outputs

    def _process_statement_changes(
        self, turn: int, actor_outputs: dict[str, str], triggered_events: list[dict]
    ) -> dict[str, list[ProposalOutcome]]:
        """Apply actors' statement-change proposals to their ledgers.

        Runs after the actor step and before the rules step. Proposals that
        fail the structural check or the relevance check are not applied, and
        are recorded with a reason so a rejected change is as visible in the
        artifacts as an accepted one.

        Note what is absent: no cap on how many changes a turn may contain, and
        no judgement about whether a change is a good idea. The first failed
        before (a cap behaves as a quota); the second belongs to the Game
        Master, which prices the change in the world.
        """
        all_outcomes: dict[str, list[ProposalOutcome]] = {}

        for actor_id, output in actor_outputs.items():
            actor = self.scenario.actors.get(actor_id)
            if actor is None:
                continue

            outcomes: list[ProposalOutcome] = []
            for proposal in parse_statement_changes(output):
                statement = actor.statement(proposal.statement_id)

                reason = check_structure(proposal, actor)
                if reason:
                    outcomes.append(
                        ProposalOutcome(proposal, "rejected-structural", reason)
                    )
                    continue

                if requires_trigger(proposal, actor) and statement is not None:
                    verdict, evidence, why = self._check_statement_relevance(
                        turn, actor_id, statement, proposal, triggered_events
                    )
                    if verdict != "BEARS":
                        outcomes.append(
                            ProposalOutcome(proposal, "rejected-relevance", why, evidence)
                        )
                        continue
                    apply_proposal(actor, proposal)
                    outcomes.append(ProposalOutcome(proposal, "applied", why, evidence))
                    continue

                apply_proposal(actor, proposal)
                outcomes.append(ProposalOutcome(proposal, "applied"))

            all_outcomes[actor_id] = outcomes

            if self.output_manager:
                self.output_manager.save_actor_statements(
                    turn, actor_id, render_statements_file(actor, turn, outcomes)
                )

        return all_outcomes

    def _reask_store_reports(
        self,
        turn: int,
        client,
        task_name: str,
        writer_id: str,
        writer_kind: str,
        missing: list[tuple[str, str, str]],
    ) -> tuple[list[StoreOutcome], list[str]]:
        """One repair attempt for omitted required reports.

        Returns ``(repair_outcomes, repair_malformed)``. Whatever is still
        missing afterwards is returned as a synthetic rejected outcome, so the
        turn's changelog records the outcome whether or not the repair worked
        -- the same rule the metrics repair follows. A failed repair call
        itself never kills the run: the omission stands and is recorded.
        """
        store = self.scenario.store
        assert store is not None
        try:
            system, user = self.prompt_builder.build_store_reask_prompt(turn, missing)
            response = client.complete(system, user)
        except Exception as exc:  # noqa: BLE001 - a failed re-ask must not kill the run
            print(f"  Warning: store re-ask failed: {exc}")
            return [], [f"re-ask failed: {exc}"[:200]]
        self._record_llm_call(turn, task_name, response)

        commands, malformed, section_present = parse_store_changes(response.content)
        if not section_present:
            malformed = [*malformed, "re-ask answered with no '## Store changes' section"]
        outcomes = [store.apply(command, writer_id, turn, writer_kind=writer_kind)
                    for command in commands]
        for outcome in outcomes:
            if outcome.verdict == "applied":
                outcome.note = (outcome.note + "; " if outcome.note else "") + "on re-ask"
        still_missing = store.missing_required_reports(
            writer_kind, None if writer_kind == "world" else writer_id
        )
        if still_missing:
            names = ", ".join(f"{t}/{r}/{c}" for t, r, c in still_missing)
            print(f"  Warning: store re-ask still omits {names}")
            outcomes.append(
                StoreOutcome(
                    "(re-ask)", "rejected",
                    f"still missing required reports: {names}",
                )
            )
        else:
            print("  ✓ Store reports completed on re-ask")
        return outcomes, malformed

    def _process_store_changes(
        self, turn: int, actor_outputs: dict[str, str]
    ) -> dict[str, list[StoreOutcome]]:
        """Apply actors' store commands to the records Python holds for them.

        Runs immediately after the statement step, for the same reason and with
        the same shape: the rest of the turn must see the state as it now
        stands. What the actor writes is a delta. What it does not write
        persists. There is no path by which a record leaves the store because
        an actor forgot to mention it.

        The turn is applied as one transaction. ``begin_turn`` restores the
        pre-turn snapshot first, so a turn executed twice -- which the referee
        loop permits up to ``constitutional_enforcement.max_attempts`` times --
        replaces its own previous application instead of appending to it.
        """
        store = self.scenario.store
        if store is None:
            return {}

        store.begin_turn(turn)
        all_outcomes: dict[str, list[StoreOutcome]] = {}

        for actor_id, output in actor_outputs.items():
            actor = self.scenario.actors.get(actor_id)
            if actor is None:
                continue

            commands, malformed, section_present = parse_store_changes(output)
            outcomes = [store.apply(command, actor_id, turn) for command in commands]
            malformed = list(malformed)

            # A required report that is absent is a fault, and a flag that only
            # warned would leave the turn's records incomplete. Re-ask once.
            missing = store.missing_required_reports("actor", actor_id)
            if missing:
                names = ", ".join(f"{t}/{r}/{c}" for t, r, c in missing)
                print(f"  Warning: {actor_id} omitted required store reports {names}; re-asking")
                repair_outcomes, repair_malformed = self._reask_store_reports(
                    turn, self.client_for_actor(actor_id),
                    f"store:reask:{actor_id}", actor_id, "actor", missing,
                )
                outcomes.extend(repair_outcomes)
                malformed.extend(repair_malformed)
            all_outcomes[actor_id] = outcomes

            # An absent section is a fault, not a declaration of no change --
            # and it is the *detectable* form of the failure this mechanism
            # exists to remove. A missing required report re-asks once above;
            # a missing section is reported rather than repaired.
            if not section_present:
                print(
                    f"  ⚠ {actor_id} wrote no '## Store changes' section; "
                    "nothing was applied this turn"
                )
            for line in malformed:
                print(f"  ⚠ {actor_id} store command not understood: {line[:80]}")
            rejected = [o for o in outcomes if o.verdict == "rejected"]
            for outcome in rejected:
                print(f"  ⚠ {actor_id} store command rejected: {outcome.reason}")
            for outcome in outcomes:
                if outcome.note:
                    print(f"  ⚠ {actor_id} store {outcome.record_id}: {outcome.note}")

            if self.output_manager:
                self.output_manager.save_actor_store(
                    turn,
                    actor_id,
                    render_store_file(
                        store, actor_id, actor.name, turn, outcomes, malformed, section_present
                    ),
                    store.to_dict(),
                )

        return all_outcomes

    def _apply_world_entries(
        self, turn: int, commands: list[StoreCommand]
    ) -> list[StoreOutcome]:
        """Apply parsed entries as the Game Master step, without reopening the turn."""
        store = self.scenario.store
        assert store is not None
        return [
            store.apply(command, "world", turn, writer_kind="world")
            for command in commands
        ]

    def _apply_metrics_table_entries(
        self, turn: int, parsed: object
    ) -> tuple[dict[str, float], dict, list[StoreOutcome], list[str]]:
        """Apply the ``## Metrics`` JSON as store writes, and sync the adapter.

        With a metrics table the step emits the store's write form rather than
        a levels map: ``{"store": [{"op": "update", "table": "metrics",
        "id": "<metric>", "adjust": -3}]}``. A legacy levels map is still
        accepted entry by entry -- the format-fix retry asks for one, so
        refusing it would strand every repaired turn -- translated into
        field-set updates. Entries naming any other table are rejected here;
        they belong under ``## Store changes``.

        Returns ``(levels, metadata, outcomes, malformed)`` where levels is
        the metric id to value mapping synced from the store -- the adapter's
        read interface -- and metadata records the repair outcome the way the
        legacy missing-metrics repair does. The caller hands the outcomes to
        the world-store step so the turn writes one changelog, not two.
        """
        from .store import METRICS_TABLE_NAME

        store = self.scenario.store
        assert store is not None
        table = metrics_table(store.schema)
        assert table is not None
        value_column = metrics_value_column(table).name

        commands: list[StoreCommand] = []
        malformed: list[str] = []
        native = False
        if isinstance(parsed, dict) and isinstance(parsed.get("store"), list):
            native = True
            commands, malformed = commands_from_documents([json.dumps(parsed)])
        elif isinstance(parsed, dict):
            for metric_id, value in parsed.items():
                if metric_id not in self.scenario.metrics.metrics:
                    malformed.append(f"unknown metric '{metric_id}'")
                    continue
                if isinstance(value, bool) or not isinstance(value, (int, float)):
                    malformed.append(
                        f"metric '{metric_id}' must be a number, got {value!r}"[:160]
                    )
                    continue
                commands.append(
                    StoreCommand(
                        kind="update", table=METRICS_TABLE_NAME,
                        record_id=str(metric_id),
                        assignments={value_column: value},
                        raw=json.dumps({metric_id: value})[:200],
                    )
                )
        else:
            malformed.append(
                "expected a levels map or {\"store\": [...]} in ## Metrics"
            )

        outcomes: list[StoreOutcome] = []
        for command in commands:
            if command.table != METRICS_TABLE_NAME:
                outcomes.append(
                    StoreOutcome(
                        command.raw, "rejected",
                        f"table '{command.table}' is not the metrics table: "
                        "write it under '## Store changes'",
                        grounds=command.grounds,
                    )
                )
                continue
            outcomes.append(store.apply(command, "world", turn, writer_kind="world"))

        record: dict = {
            "store_form": "entries" if native else "levels_map",
            "applied": sum(1 for o in outcomes if o.verdict == "applied"),
            "rejected": sum(1 for o in outcomes if o.verdict == "rejected"),
            "malformed": list(malformed),
        }

        missing = [m for m in store.missing_required_reports("world") if m[0] == METRICS_TABLE_NAME]
        record["missing_metrics"] = [m[1] for m in missing]
        if missing:
            names = ", ".join(m[1] for m in missing)
            print(f"  Warning: metrics response omitted {names}; requesting completion")
            record["repair_attempted"] = True
            repair_outcomes, repair_malformed = self._reask_store_reports(
                turn, self.llm_clients["metrics"],
                "metrics:completion_fix", "world", "world", missing,
            )
            outcomes.extend(repair_outcomes)
            malformed.extend(repair_malformed)
            still = [m for m in store.missing_required_reports("world") if m[0] == METRICS_TABLE_NAME]
            record["repaired"] = not still
            if still:
                record["still_missing"] = [m[1] for m in still]
        else:
            record["repair_attempted"] = False

        for outcome in [o for o in outcomes if o.verdict == "rejected"]:
            print(f"  ⚠ metrics store entry rejected: {outcome.reason}")
        for line in malformed:
            print(f"  ⚠ metrics store entry not understood: {line[:120]}")

        # The adapter sync: the store holds the values, scenario.metrics keeps
        # its interface. Carried-forward values are explicit -- every metric
        # lands in the saved mapping from its record, never as an absent key.
        levels: dict[str, float] = {}
        for metric_id, metric in self.scenario.metrics.metrics.items():
            stored = read_metric_levels(store).get(metric_id)
            if stored is not None:
                metric.value = float(stored)
                metric.clamp()
            levels[metric_id] = metric.value

        if self.output_manager:
            self.output_manager.save_metrics_metadata(turn, record)

        return levels, record, outcomes, malformed

    def _process_world_store_changes(
        self, turn: int, gm_text: str,
        prior: tuple[list[StoreOutcome], list[str]] = ([], []),
    ) -> list[StoreOutcome]:
        """Apply the Game Master step's writes to the run-owned tables.

        Runs inside the metrics step, after the metrics JSON parsed: world
        writes describe standing conditions of the world (alliances, registers)
        that the narrative just established. No ``begin_turn`` here -- the
        actor step already opened this turn's transaction, and reopening it
        would restore the pre-turn snapshot over this turn's actor writes.
        A re-run turn reopens the transaction at the actor step, so both
        halves still replace rather than append.

        Scenarios without world tables skip this entirely: the Game Master
        response format is saturated enough without a block nothing reads.

        ``prior`` carries the metrics-table wave, if any, so the turn writes
        one world changelog rather than two artifacts overwriting each other.
        An absent ``## Store changes`` section is a fault only when the
        scenario has world tables beyond the metrics one -- with metrics
        alone, the ``## Metrics`` section is that turn's world-write block.
        """
        from .store import METRICS_TABLE_NAME, render_world_store_file, world_tables

        store = self.scenario.store
        if store is None or not world_tables(store.schema):
            return []

        commands, malformed, section_present = parse_store_changes(gm_text)
        outcomes = self._apply_world_entries(turn, commands)
        malformed = list(malformed)

        prior_outcomes, prior_malformed = prior
        outcomes = [*prior_outcomes, *outcomes]
        malformed = [*prior_malformed, *malformed]

        if not section_present and any(
            t != METRICS_TABLE_NAME for t in world_tables(store.schema)
        ):
            print(
                "  ⚠ Game Master wrote no '## Store changes' section; "
                "nothing was applied to world tables this turn"
            )
        elif not section_present:
            # Metrics alone: the ## Metrics section is this turn's
            # world-write block, so there is nothing to fault.
            section_present = True

        # Required reports beyond the metrics table re-ask here; the metrics
        # table's own omissions were already re-asked in the metrics wave.
        missing = [
            m for m in store.missing_required_reports("world")
            if m[0] != METRICS_TABLE_NAME
        ]
        if missing:
            names = ", ".join(f"{t}/{r}/{c}" for t, r, c in missing)
            print(f"  Warning: Game Master omitted required world reports {names}; re-asking")
            repair_outcomes, repair_malformed = self._reask_store_reports(
                turn, self.llm_clients["metrics"],
                "store:reask:world", "world", "world", missing,
            )
            outcomes.extend(repair_outcomes)
            malformed.extend(repair_malformed)

        for line in malformed:
            print(f"  ⚠ world store entry not understood: {line[:120]}")
        for outcome in [o for o in outcomes if o.verdict == "rejected"]:
            print(f"  ⚠ world store entry rejected: {outcome.reason}")
        for outcome in outcomes:
            if outcome.note:
                print(f"  ⚠ world store {outcome.record_id}: {outcome.note}")

        if self.output_manager:
            self.output_manager.save_world_store(
                turn,
                render_world_store_file(store, turn, outcomes, malformed, section_present),
                store.to_dict(),
            )

        return outcomes

    def _check_statement_relevance(
        self, turn: int, actor_id: str, statement, proposal, triggered_events: list[dict]
    ) -> tuple[str, str, str]:
        """Ask the referee whether the named trigger exists and bears on the statement.

        Returns (verdict, quoted evidence, reason). On any failure to get a
        usable answer the proposal is left unapplied: a change that cannot be
        checked is not silently allowed through.
        """
        system, user = self.prompt_builder.build_statement_relevance_prompt(
            actor_id=actor_id,
            statement=statement,
            proposal=proposal,
            triggered_events=triggered_events,
            world_state=self.scenario.world_state.narrative,
            previous_actions=self.scenario.actors[actor_id].last_actions,
        )

        client = self.llm_clients.get("referee", self.llm_clients["metrics"])
        try:
            response = client.complete(system, user)
        except Exception as exc:  # noqa: BLE001 - a failed check must not kill the run
            return "UNRELATED", "", f"relevance check failed: {exc}"

        self._record_llm_call(
            turn, f"statement_relevance:{actor_id}:{proposal.statement_id}", response
        )

        result = _parse_relevance_result(response.content)
        if result is None:
            return "UNRELATED", "", "relevance check returned an unparseable answer"

        return (
            result.get("verdict", "UNRELATED"),
            str(result.get("quote", "")),
            str(result.get("reason", "")),
        )

    def _run_rules_step(
        self, turn: int, actor_outputs: dict[str, str], triggered_events: list[dict]
    ) -> str:
        """World phase, rules sub-step: Update metric rules.

        Args:
            turn: Current turn number
            actor_outputs: Dict of actor outputs
            triggered_events: List of events that occurred

        Returns:
            Updated metric rules as markdown
        """
        from .metric_rules import parse_versioned_rules, validate_rules_format, get_changelog_summary

        if turn <= self.scenario.config.rule_evolution.freeze_until_turn:
            print("  ⏭️  Rules step skipped due to freeze policy")
            skipped_rules = self._build_noop_rules_update(turn)
            parsed, warnings, parse_error = self._analyze_rules_output(skipped_rules, turn)
            if parse_error is None and parsed is not None:
                print("  📝 Rules changes: No material changes")
                if self.output_manager:
                    self.output_manager.save_rules_metadata(
                        turn,
                        {
                            "version": parsed.version,
                            "has_changelog": parsed.has_changelog,
                            "changelog_entries": [],
                            "format_warnings": warnings,
                            "is_noop_update": parsed.is_noop_update,
                            "final_action": "skipped_due_to_freeze",
                            "policy": {
                                "freeze_until_turn": self.scenario.config.rule_evolution.freeze_until_turn,
                                "max_changes_per_turn": self.scenario.config.rule_evolution.max_changes_per_turn,
                            },
                        },
                    )
            return skipped_rules

        system, user = self.prompt_builder.build_rules_prompt(turn, actor_outputs, triggered_events)
        response = self.llm_clients["rules"].complete(system, user)
        self._record_llm_call(turn, "rules", response)
        parsed, warnings, parse_error = self._analyze_rules_output(response.content, turn)

        should_retry_for_truncation = (
            response.get_finish_reason() == "length"
            or "Rules content is empty or too short" in warnings
        )

        if should_retry_for_truncation:
            print("  ⚠️  Rules output truncated (finish_reason=length or missing rules), retrying with concise constraints...")
            concise_system = (
                system
                + "\n\nKeep the response concise. Prioritize completeness over detail."
            )
            concise_user = (
                user
                + "\n\nIMPORTANT OUTPUT LIMITS:\n"
                + "- Keep total output concise (target under ~1200 tokens).\n"
                + "- Max 6 changelog entries total.\n"
                + "- Motivation and Expected impact: max 1 short sentence each.\n"
                + "- You MUST include a complete '## Rules' section with 5-10 numbered rules.\n"
                + "- Do not add any preamble."
            )
            retry_response = self.llm_clients["rules"].complete(concise_system, concise_user)
            self._record_llm_call(turn, "rules:concise_retry", retry_response)

            retry_parsed, retry_warnings, retry_parse_error = self._analyze_rules_output(retry_response.content, turn)
            if retry_parse_error is None and "Rules content is empty or too short" not in retry_warnings:
                response = retry_response
                parsed = retry_parsed
                warnings = retry_warnings
                parse_error = retry_parse_error

        policy_violations = self._validate_rule_update_policy(turn, parsed)
        if parse_error is None and parsed is not None and policy_violations:
            print("  ⚠️  Rules policy violation detected, retrying with stricter constraints...")
            strict_system = (
                system
                + "\n\nRule-evolution policy is binding. Prefer carrying the previous rules forward unchanged "
                + "unless the prompt explicitly justifies a small, necessary edit."
            )
            strict_user = (
                user
                + "\n\nSTRICT RULE EVOLUTION POLICY:\n"
                + "\n".join(f"- {violation}" for violation in policy_violations)
                + "\n- If the policy forbids substantive changes this turn, keep the rules materially identical."
                + "\n- In that case, use a changelog line that says `- No material rule changes.`"
                + "\n- Do not broaden, relax, or rewrite the rule system."
            )
            retry_response = self.llm_clients["rules"].complete(strict_system, strict_user)
            self._record_llm_call(turn, "rules:policy_retry", retry_response)
            retry_parsed, retry_warnings, retry_parse_error = self._analyze_rules_output(retry_response.content, turn)
            retry_policy_violations = self._validate_rule_update_policy(turn, retry_parsed)
            if retry_parse_error is None and retry_parsed is not None and not retry_policy_violations:
                response = retry_response
                parsed = retry_parsed
                warnings = retry_warnings
                parse_error = retry_parse_error
            else:
                print("  ⚠️  Rules output still violated policy, carrying forward previous rules")
                response = LLMResponse(
                    content=self._build_noop_rules_update(turn),
                    raw_response={"model": "policy-fallback/noop-rules"},
                )
                parsed, warnings, parse_error = self._analyze_rules_output(response.content, turn)

        # Parse and validate versioned rules
        try:
            if parse_error is not None or parsed is None:
                raise parse_error or ValueError("Could not parse rules output")
            if warnings:
                for warning in warnings:
                    print(f"  ⚠️  Rules format: {warning}")

            # Log changelog summary
            if parsed.has_changelog:
                summary = get_changelog_summary(parsed)
                print(f"  📝 Rules changes: {summary}")

            # Store parsed metadata for output manager
            if self.output_manager:
                self.output_manager.save_rules_metadata(turn, {
                    "version": parsed.version,
                    "has_changelog": parsed.has_changelog,
                    "changelog_entries": [
                        {
                            "type": entry.change_type,
                            "rule_name": entry.rule_name,
                            "motivation": entry.motivation,
                            "expected_impact": entry.expected_impact,
                        }
                        for entry in parsed.changelog_entries
                    ],
                    "format_warnings": warnings,
                    "is_noop_update": parsed.is_noop_update,
                    "final_action": "updated"
                    if not parsed.is_noop_update
                    else "carried_forward",
                    "policy": {
                        "freeze_until_turn": self.scenario.config.rule_evolution.freeze_until_turn,
                        "max_changes_per_turn": self.scenario.config.rule_evolution.max_changes_per_turn,
                    },
                })

        except ValueError as e:
            print(f"  ⚠️  Could not parse rules version/changelog: {e}")
            print(f"  Continuing with raw content...")

        return response.content

    def _analyze_rules_output(
        self, raw_content: str, turn: int
    ) -> tuple[Optional[object], list[str], Optional[ValueError]]:
        """Parse and validate versioned rules output."""
        from .metric_rules import parse_versioned_rules, validate_rules_format

        try:
            parsed_rules = parse_versioned_rules(raw_content, turn)
            _, parsed_warnings = validate_rules_format(raw_content, turn)
            return parsed_rules, parsed_warnings, None
        except ValueError as err:
            return None, [], err

    def _validate_rule_update_policy(self, turn: int, parsed_rules: Optional[object]) -> list[str]:
        """Check whether a rules update complies with scenario rule-evolution guardrails."""
        if parsed_rules is None:
            return []

        policy = self.scenario.config.rule_evolution
        violations: list[str] = []
        previous_rules_content = self._extract_rules_content(self.scenario.metric_rules)
        new_rules_content = self._extract_rules_content(parsed_rules.full_content)

        if turn <= policy.freeze_until_turn:
            if not parsed_rules.is_noop_update:
                violations.append(
                    f"Turn {turn} is within the freeze window through turn {policy.freeze_until_turn}; "
                    "the changelog must state that no material rule changes were made."
                )
            if self._normalize_rules_text(previous_rules_content) != self._normalize_rules_text(new_rules_content):
                violations.append("Frozen turns must keep the substantive rules unchanged.")

        if not parsed_rules.is_noop_update and len(parsed_rules.changelog_entries) > policy.max_changes_per_turn:
            violations.append(
                f"This turn changed {len(parsed_rules.changelog_entries)} rules, exceeding the configured limit "
                f"of {policy.max_changes_per_turn}."
            )

        return violations

    def _extract_rules_content(self, content: str) -> str:
        """Extract the substantive rules section from versioned rules markdown."""
        rules_match = re.search(r"##\s*Rules\s*\n(.*)", content, re.DOTALL | re.IGNORECASE)
        if rules_match:
            return rules_match.group(1).strip()
        return content.strip()

    def _normalize_rules_text(self, content: str) -> str:
        """Normalize rules text for policy comparisons."""
        return re.sub(r"\s+", " ", content).strip().lower()

    def _build_noop_rules_update(self, turn: int) -> str:
        """Carry forward the previous rule set with a no-change changelog."""
        version_match = re.search(
            r"#\s*Metric\s+Rules\s+v(\d+)",
            self.scenario.metric_rules,
            re.IGNORECASE,
        )
        previous_version = int(version_match.group(1)) if version_match else max(turn - 1, 1)
        rules_content = self._extract_rules_content(self.scenario.metric_rules)
        freeze_until = self.scenario.config.rule_evolution.freeze_until_turn
        if turn <= freeze_until:
            motivation = (
                f"Rule evolution is frozen through turn {freeze_until}, so the prior rule set remains in force."
            )
        else:
            motivation = "No strong evidence justified a substantive rule change this turn."

        return (
            f"# Metric Rules v{previous_version + 1} (Turn {turn})\n\n"
            f"## Changelog from v{previous_version}\n\n"
            "- No material rule changes.\n"
            f"  - **Motivation:** {motivation}\n"
            "  - **Expected impact:** Metric dynamics continue under the prior rule set.\n\n"
            "## Rules\n\n"
            f"{rules_content}\n"
        )

    def _run_metrics_step(
        self,
        turn: int,
        actor_outputs: dict[str, str],
        triggered_events: list[dict],
        negotiation_record: str = "",
    ) -> tuple[dict, str, str]:
        """World phase, metrics sub-step: update metrics, narrate, take notes.

        Args:
            turn: Current turn number
            actor_outputs: Dict of actor outputs
            triggered_events: List of events that occurred
            negotiation_record: Private notes exchanged this turn, for the
                Game Master to hold actors to and price leaks from. Empty
                when negotiations are off or silent.

        Returns:
            Tuple of (metrics dict, narrative string, notepad string)
        """
        system, user = self.prompt_builder.build_metrics_prompt(
            turn, actor_outputs, triggered_events, negotiation_record
        )
        response = self.llm_clients["metrics"].complete(system, user)
        self._record_llm_call(turn, "metrics", response)
        gm_text = response.content

        try:
            metrics, narrative, notepad = response.extract_metrics_and_narrative()
        except (json.JSONDecodeError, ValueError, LLMParseError) as e:
            print(f"  Warning: Could not parse metrics response: {e}")
            print(f"  Response was: {response.content[:200]}...")

            # Retry once with format-fix prompt
            try:
                fix_system, fix_user = self.prompt_builder.build_format_fix_metrics_prompt(
                    turn, response.content
                )
                fix_response = self.llm_clients["metrics"].complete(fix_system, fix_user)
                self._record_llm_call(turn, "metrics:format_fix", fix_response)
                metrics, narrative, notepad = fix_response.extract_metrics_and_narrative()
                gm_text = fix_response.content
                print("  ✓ Metrics format fixed on retry")
            except Exception as fix_e:
                print(f"  Warning: Metrics format-fix retry failed: {fix_e}")

                # Return previous metrics with error narrative
                current_metrics = {m.id: m.value for m in self.scenario.metrics.metrics.values()}
                error_narrative = (
                    "[ERROR: Could not parse metrics response. Keeping previous values.]\n\n"
                    + response.content
                )
                return current_metrics, error_narrative, self.scenario.notepad

        if self.scenario.store is not None and metrics_table(self.scenario.config.store) is not None:
            # Metrics live in the store: the ## Metrics JSON is the store's
            # write form, and scenario.metrics syncs from the records behind
            # its unchanged interface. The reporting re-ask replaces the
            # legacy missing-metrics repair.
            metrics, _record, metrics_outcomes, metrics_malformed = (
                self._apply_metrics_table_entries(turn, metrics)
            )
            prior_wave: tuple[list[StoreOutcome], list[str]] = (
                metrics_outcomes, metrics_malformed,
            )
        else:
            metrics, narrative, notepad = self._complete_metrics(
                turn, metrics, narrative, notepad, response.content
            )
            prior_wave = ([], [])
        self._process_world_store_changes(turn, gm_text, prior_wave)
        return self._validate_and_clamp_metrics(metrics), narrative, notepad

    def _missing_metrics(self, metrics: dict) -> list[str]:
        """Metric ids the scenario defines that a metrics response left out."""
        return [
            metric_id
            for metric_id in self.scenario.metrics.metrics
            if metric_id not in metrics
        ]

    def _complete_metrics(
        self, turn: int, metrics: dict, narrative: str, notepad: str, raw_response: str
    ) -> tuple[dict, str, str]:
        """Catch a turn that dropped a metric, and try once to get it back.

        A metrics response that omits a metric parses cleanly and the run
        continues: `update_from_dict` only touches the keys it is given, so the
        old value is carried forward and nothing says it happened. That is a
        turn in which a metric did not evolve, recorded as a turn in which it
        did not move. One repair attempt is made; whatever the outcome, the
        omission is written to `4-metrics-metadata.json` so it is visible after
        the fact, and the carried-forward values are made explicit in the saved
        metrics rather than left as absent keys.
        """
        missing = self._missing_metrics(metrics)
        if not missing:
            if self.output_manager:
                self.output_manager.save_metrics_metadata(turn, {"missing_metrics": []})
            return metrics, narrative, notepad

        print(f"  Warning: metrics response omitted {', '.join(missing)}; requesting completion")
        record: dict = {"missing_metrics": missing, "repair_attempted": True, "repaired": False}

        try:
            fix_system, fix_user = self.prompt_builder.build_format_fix_metrics_prompt(
                turn, raw_response, missing_metrics=missing
            )
            fix_response = self.llm_clients["metrics"].complete(fix_system, fix_user)
            self._record_llm_call(turn, "metrics:completion_fix", fix_response)
            fixed_metrics, fixed_narrative, fixed_notepad = (
                fix_response.extract_metrics_and_narrative()
            )
            still_missing = self._missing_metrics(fixed_metrics)
            if still_missing:
                record["still_missing"] = still_missing
                print(f"  Warning: completion retry still omits {', '.join(still_missing)}")
            else:
                metrics = fixed_metrics
                narrative = fixed_narrative or narrative
                notepad = fixed_notepad or notepad
                record["repaired"] = True
                print("  ✓ Metrics completed on retry")
        except Exception as fix_e:
            record["error"] = str(fix_e)
            print(f"  Warning: metrics completion retry failed: {fix_e}")

        # Whatever is still absent is carried forward, which is what the run
        # does anyway -- but written down, so no artefact is missing a key.
        carried = {}
        for metric_id in self._missing_metrics(metrics):
            carried[metric_id] = self.scenario.metrics.metrics[metric_id].value
        if carried:
            record["carried_forward"] = carried
            metrics = {**metrics, **carried}

        if self.output_manager:
            self.output_manager.save_metrics_metadata(turn, record)

        return metrics, narrative, notepad

    def _run_constitutional_referee_step(
        self, turn: int, proposed_metrics: dict, narrative: str, notepad: Optional[str] = None
    ) -> tuple[dict, str]:
        """World phase, referee sub-step: Validate metrics against constitutional constraints (optional).

        Args:
            turn: Current turn number
            proposed_metrics: Proposed new metrics
            narrative: Narrative explaining the changes
            notepad: This turn's notepad. Required for constraints that depend on
                what has already happened -- scenario.notepad is not updated until
                after this step, so relying on it shows the referee the previous
                turn's record and a milestone recorded this turn is invisible.

        Returns:
            Tuple of (final_metrics, final_narrative) - may be corrected if violations found
        """
        # Get previous metrics for comparison
        previous_metrics = {m.id: m.value for m in self.scenario.metrics.metrics.values()}

        violations_log = []
        max_iterations = self.scenario.config.constitutional_enforcement.max_attempts
        on_failure = self.scenario.config.constitutional_enforcement.on_failure

        def _normalize_referee_result(raw_result: str) -> str:
            stripped = raw_result.strip()
            fenced_match = re.match(r"^```[^\n]*\n(?P<body>.*)\n```$", stripped, re.DOTALL)
            if fenced_match:
                return fenced_match.group("body").strip()
            if stripped.startswith("```"):
                first_newline = stripped.find("\n")
                if first_newline != -1:
                    body = stripped[first_newline + 1 :].strip()
                    if body.endswith("```"):
                        body = body[:-3].rstrip()
                    return body.strip()
            return stripped

        for iteration in range(max_iterations):
            # Build referee prompt
            system, user = self.prompt_builder.build_constitutional_referee_prompt(
                turn, previous_metrics, proposed_metrics, narrative, notepad=notepad
            )

            # Use dedicated referee client (cheaper/faster model)
            client = self.llm_clients.get("referee", self.llm_clients["metrics"])
            response = client.complete(system, user)
            self._record_llm_call(turn, f"constitutional_referee:attempt_{iteration+1}", response)

            # Parse response
            result = _normalize_referee_result(response.content)

            if result.startswith("APPROVED"):
                if iteration > 0:
                    print(f"  ✓ Constitution validated (after {iteration+1} attempts)")

                # Save metadata about validation
                if self.output_manager:
                    metadata = {
                        "status": "approved",
                        "iterations": iteration + 1,
                        "violations_found": violations_log,
                        "final_action": (
                            "approved"
                            if not violations_log
                            else "corrected_and_approved"
                        ),
                    }
                    self.output_manager.save_constitutional_metadata(turn, metadata)

                return proposed_metrics, narrative

            elif result.startswith("VIOLATIONS:"):
                violations = result[len("VIOLATIONS:"):].strip()
                violations_log.append({
                    "iteration": iteration + 1,
                    "violations": violations,
                })

                print(f"  ⚠️  Constitutional violations found:")
                for line in violations.split('\n'):
                    if line.strip():
                        print(f"     {line.strip()}")

                if iteration < max_iterations - 1:
                    print(f"  🔄 Requesting corrected metrics (attempt {iteration+2}/{max_iterations})...")
                    corrected = self._request_constitutional_correction(
                        turn, previous_metrics, proposed_metrics, narrative, violations
                    )
                    if corrected is None:
                        print("  ⚠️  Correction could not be parsed")
                        final_metrics, final_narrative, final_action = self._apply_constitutional_failure_policy(
                            previous_metrics, proposed_metrics, narrative
                        )
                        if self.output_manager:
                            metadata = {
                                "status": "violations_found",
                                "iterations": iteration + 1,
                                "violations_found": violations_log,
                                "final_action": final_action,
                            }
                            self.output_manager.save_constitutional_metadata(turn, metadata)
                        return final_metrics, final_narrative

                    proposed_metrics, narrative = corrected
                    continue
                else:
                    print(f"  ⚠️  Max correction attempts reached")
                    final_metrics, final_narrative, final_action = self._apply_constitutional_failure_policy(
                        previous_metrics, proposed_metrics, narrative
                    )

                    # Save metadata
                    if self.output_manager:
                        metadata = {
                            "status": "max_attempts_reached",
                            "iterations": iteration + 1,
                            "violations_found": violations_log,
                            "final_action": final_action,
                        }
                        self.output_manager.save_constitutional_metadata(turn, metadata)

                    return final_metrics, final_narrative
            else:
                print(f"  ⚠️  Unexpected referee response format: {result[:100]}...")

                # Save metadata
                if self.output_manager:
                    metadata = {
                        "status": "parse_error",
                        "iterations": iteration + 1,
                        "violations_found": violations_log,
                        "error": "Unexpected response format",
                        "response_preview": result[:200],
                    }
                    self.output_manager.save_constitutional_metadata(turn, metadata)

                break

        return proposed_metrics, narrative

    def _apply_constitutional_failure_policy(
        self,
        previous_metrics: dict,
        proposed_metrics: dict,
        narrative: str,
    ) -> tuple[dict, str, str]:
        """Apply configured fallback when the referee cannot obtain a compliant update."""
        on_failure = self.scenario.config.constitutional_enforcement.on_failure
        if on_failure == "keep_previous":
            print("  ↩️  Keeping previous state because no compliant update was produced")
            return previous_metrics, self.scenario.world_state.narrative, "kept_previous_state"

        print("  ⚠️  Continuing with proposed metrics despite remaining violations")
        return proposed_metrics, narrative, "accepted_with_violations"

    def _request_constitutional_correction(
        self,
        turn: int,
        previous_metrics: dict,
        proposed_metrics: dict,
        narrative: str,
        violations: str,
        notepad: Optional[str] = None,
    ) -> Optional[tuple[dict, str]]:
        """Request a minimal metrics/narrative correction after constitutional violations."""
        system, user = self.prompt_builder.build_constitutional_correction_prompt(
            turn, previous_metrics, proposed_metrics, narrative, violations, notepad=notepad
        )
        client = self.llm_clients.get("metrics", self.llm_clients["events"])
        response = client.complete(system, user)
        self._record_llm_call(turn, "constitutional_correction", response)

        try:
            corrected_metrics, corrected_narrative, _ = response.extract_metrics_and_narrative()
        except (json.JSONDecodeError, ValueError, LLMParseError) as e:
            print(f"  Warning: Could not parse constitutional correction response: {e}")
            print(f"  Response was: {response.content[:200]}...")

            try:
                fix_system, fix_user = self.prompt_builder.build_format_fix_metrics_prompt(
                    turn, response.content
                )
                fix_response = client.complete(fix_system, fix_user)
                self._record_llm_call(turn, "constitutional_correction:format_fix", fix_response)
                corrected_metrics, corrected_narrative, _ = fix_response.extract_metrics_and_narrative()
                print("  ✓ Constitutional correction format fixed on retry")
            except Exception as fix_e:
                print(f"  Warning: Constitutional correction format-fix retry failed: {fix_e}")
                return None

        # A correction that omits a metric replaces the whole set, so the metric
        # would fall back to last turn's value -- an unasked-for correction on a
        # metric the referee never raised. Keep what this turn proposed.
        dropped = [m for m in self._missing_metrics(corrected_metrics) if m in proposed_metrics]
        if dropped:
            print(f"  Warning: correction omitted {', '.join(dropped)}; keeping the proposed values")
            corrected_metrics = {
                **corrected_metrics,
                **{metric_id: proposed_metrics[metric_id] for metric_id in dropped},
            }

        corrected_metrics = self._validate_and_clamp_metrics(corrected_metrics)
        if not corrected_narrative.strip():
            corrected_narrative = narrative

        return corrected_metrics, corrected_narrative

    def _validate_and_clamp_metrics(self, metrics: dict) -> dict:
        """Validate metric IDs/types and clamp out-of-range values."""
        for metric_id, value in list(metrics.items()):
            if metric_id in self.scenario.metrics.metrics:
                metric = self.scenario.metrics.metrics[metric_id]
                if not isinstance(value, (int, float)):
                    print(f"  Warning: Invalid value type for {metric_id}: {type(value)}")
                    metrics[metric_id] = metric.value
                elif not metric.min_value <= value <= metric.max_value:
                    print(
                        f"  Warning: Value {value} out of bounds for {metric_id} "
                        f"({metric.min_value}-{metric.max_value}), clamping"
                    )
                    metrics[metric_id] = max(metric.min_value, min(metric.max_value, value))
            else:
                print(f"  Warning: Unknown metric '{metric_id}' in response, skipping")
                del metrics[metric_id]

        return metrics

    def _run_summarization_step(self, turn: int, current_narrative: str) -> str:
        """World phase, summary sub-step: Update historical summary (the last artifact of a turn).

        Args:
            turn: Current turn number
            current_narrative: Narrative of the current turn

        Returns:
            Updated historical summary
        """
        current_summary = self.scenario.world_state.historical_summary

        # If no history yet, the current narrative becomes the start of history (or we summarize it immediately)
        # For consistency, let's summarize even the first turn if it's long

        system, user = self.prompt_builder.build_summary_prompt(current_summary, current_narrative)
        response = self.llm_clients["summary"].complete(system, user)
        self._record_llm_call(turn, "summary", response)
        return response.content

    def _mark_event_occurred(self, event_id: str):
        """Mark event as occurred (for non-repeatable events)."""
        for event in self.scenario.events:
            if event.id == event_id and not event.can_repeat:
                event.occurred = True
                self.scenario.occurred_events.add(event_id)

    def _update_scenario_state(
        self, new_metrics: dict, narrative: str, historical_summary: str, notepad: str, turn: int, time_period: str
    ):
        """Update scenario with turn results."""
        self.scenario.metrics.update_from_dict(new_metrics)
        self.scenario.world_state.narrative = narrative
        self.scenario.world_state.historical_summary = historical_summary
        self.scenario.notepad = notepad
        self.scenario.world_state.turn = turn
        self.scenario.world_state.time_period = time_period


def run_simulation(
    scenario: Scenario,
    llm_client: Optional[Union[LLMClientProtocol, dict[str, LLMClientProtocol]]] = None,
    num_turns: int = None,
    output_manager: Optional["OutputManager"] = None,
    start_turn: int = 1,
    progress_tracker: Optional["ProgressTracker"] = None,
    start_phase: str = PHASE_EVENTS,
) -> list[TurnResult]:
    """Run a complete simulation.

    Args:
        scenario: Loaded scenario
        llm_client: Either:
            - Single LLM client (backward compatible)
            - Dict of clients for per-task usage
            - None (creates clients based on scenario.config.llm)
        num_turns: Number of turns to run (default: from config)
        output_manager: Optional OutputManager for incremental writing
        start_turn: Turn number to start from (default: 1, for resume: N+1)
        progress_tracker: Optional ProgressTracker for progress display
        start_phase: Phase the first turn starts from (default: "events").
            Later turns always start from "events"; used to continue a turn
            that was interrupted between phases.

    Returns:
        List of TurnResults
    """
    orchestrator = Orchestrator(scenario, llm_client, output_manager, progress_tracker)
    max_turns = num_turns or scenario.config.max_turns
    results = []

    # Start simulation tracking
    if progress_tracker:
        progress_tracker.start_simulation()

    try:
        for turn in range(start_turn, max_turns + 1):
            result = orchestrator.run_turn(
                turn, from_phase=start_phase if turn == start_turn else PHASE_EVENTS
            )
            results.append(result)
            scenario.turn_history.append(result)

            # Stop once the scenario's own finish line is crossed. Continuing
            # would spend money simulating a world whose answer is settled, and
            # invite the model to contradict it.
            triggered = orchestrator.check_termination(turn)
            if triggered is not None:
                detail = f" – {triggered.description}" if triggered.description else ""
                print(f"\n■ Run ended at turn {turn}: {triggered.id}{detail}")
                if output_manager:
                    output_manager.record_termination(turn, triggered)
                break

        # Display final cost summary
        run_costs = orchestrator.get_run_costs()
        if run_costs and run_costs.total_tokens > 0:
            if progress_tracker:
                progress_tracker.complete_simulation(run_costs.total_cost_usd, run_costs.total_tokens)
            else:
                print(f"\n{'='*60}")
                print(f"SIMULATION COMPLETE")
                print(f"{'='*60}")
                print(f"Total cost: ${run_costs.total_cost_usd:.4f} ({run_costs.total_tokens:,} tokens)")
                if len(results) > 0:
                    avg_cost = run_costs.total_cost_usd / len(results)
                    avg_tokens = run_costs.total_tokens / len(results)
                    print(f"Average per turn: ${avg_cost:.4f} ({avg_tokens:,.0f} tokens)")

        # Save costs if output manager is available
        if output_manager and run_costs:
            output_manager.save_costs(run_costs)
            if output_manager.run_dir:
                print(f"\nCost report saved: {output_manager.run_dir / 'costs.json'}")

    finally:
        # Close orchestrator's owned clients if any
        orchestrator.close()

    return results
