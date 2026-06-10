#!/usr/bin/env python3
"""Backward-compatible wrapper. Prefer: python3 run_task.py <task> apply"""

import os
import sys
from pathlib import Path

from optimizely_client import (
    OptimizelyAPIError,
    apply_bundle,
    artifact_dir,
    create_session,
    load_dotenv,
    parse_task_file,
    print_json,
    require_task_ids,
)


def main() -> int:
    load_dotenv()
    if len(sys.argv) < 2:
        print("Usage: python3 apply_variation.py tasks/your-task.md", file=sys.stderr)
        return 1

    task_path = Path(sys.argv[1])
    try:
        task = parse_task_file(task_path)
        experiment_id, variation_id = require_task_ids(task, action="apply")
        token = os.environ.get("OPTIMIZELY_API_TOKEN")
        if not token:
            raise ValueError("OPTIMIZELY_API_TOKEN required")
        session = create_session(token)
        result = apply_bundle(
            session,
            experiment_id=experiment_id,
            variation_id=variation_id,
            bundle=artifact_dir(experiment_id, variation_id),
            publish=task["publish"],
        )
        print("Variation updated.")
        print_json({"experiment_id": result.get("id"), "status": result.get("status")})
    except (OptimizelyAPIError, KeyError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
