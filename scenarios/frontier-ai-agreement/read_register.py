#!/usr/bin/env python3
"""Show the register of clauses for a run, as the parties saw it.

    python3 read_register.py runs/batch/run-... [--turn N] [--treaty]

Renders the register block of user-prompts/metrics-update.md, so there is one
definition of what is agreed and this file does not repeat it.
"""

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from jinja2.sandbox import SandboxedEnvironment  # noqa: E402

from scenario_lab.store import Store, StoreView, parse_store_schema  # noqa: E402

TREATY = "{% for c in treaty %}\n**{{ c.label }}** ({% if c.proposer %}proposed by {{ c.proposer }}{% else %}draft from {{ c.source }}{% endif %})\n\n{{ c.text }}\n{% endfor %}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("run", type=Path)
    parser.add_argument("--turn", type=int, help="default: the last one")
    parser.add_argument("--treaty", action="store_true", help="only the agreed clauses")
    args = parser.parse_args()

    import yaml

    schema = parse_store_schema(yaml.safe_load((HERE / "scenario.yaml").read_text())["store"])
    turns = sorted(args.run.glob("turn-*/4-world-store.json"))
    if args.turn:
        turns = [t for t in turns if t.parent.name == f"turn-{args.turn:02d}"]
    if not turns:
        sys.exit(f"No register found in {args.run}")
    store = Store(schema)
    store.restore(json.loads(turns[-1].read_text()))

    prompt = (HERE / "user-prompts" / "metrics-update.md").read_text()
    block = re.search(r"\{#- register: start.*?register: end -#\}", prompt, re.DOTALL).group(0)
    body = TREATY if args.treaty else "{{ show_register() }}"
    env = SandboxedEnvironment(trim_blocks=True, lstrip_blocks=True)
    latest = int(turns[-1].parent.name.split("-")[1])
    text = env.from_string(block + body).render(store=StoreView(store), latest=latest)
    print(re.sub(r"\n{3,}", "\n\n", text).strip())


if __name__ == "__main__":
    main()
