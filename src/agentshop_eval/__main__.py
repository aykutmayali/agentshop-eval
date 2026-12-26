"""Allow `python -m agentshop_eval` so the CLI works before the console script is on PATH."""

from agentshop_eval.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
