#!/usr/bin/env python3
"""Backward-compatible wrapper. Prefer: python3 run_task.py <task> prepare"""

import os
import sys
from pathlib import Path

from optimizely_client import (
    OptimizelyAPIError,
    create_session,
    load_dotenv,
    parse_task_file,
    prepare_bundle,
)


def main() -> int:
    load_dotenv()
    if len(sys.argv) < 2:
        print("Usage: python3 prepare_context.py tasks/your-task.md", file=sys.stderr)
        return 1

    task_path = Path(sys.argv[1])
    try:
        task = parse_task_file(task_path)
        token = os.environ.get("OPTIMIZELY_API_TOKEN")
        if not token:
            raise ValueError("OPTIMIZELY_API_TOKEN required")
        session = create_session(token)
        bundle = prepare_bundle(
            session,
            task_path=task_path,
            experiment_id=task["experiment_id"],
            variation_id=task["variation_id"],
        )
        print(f"Ready: {bundle}")
    except (OptimizelyAPIError, KeyError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
