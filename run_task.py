#!/usr/bin/env python3
"""
Run Optimizely task workflow (chỉ file .md).

  python3 run_task.py tasks/example-task.md prepare   # fetch dom + current code
  python3 run_task.py tasks/example-task.md apply     # push variation.js/css to API

Excel → MD: dùng excel_to_task.py (bước duyệt riêng), sau đó chạy lệnh trên với .md.
"""

from __future__ import annotations

import argparse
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
    prepare_bundle,
    print_json,
)


def main() -> int:
    load_dotenv()

    parser = argparse.ArgumentParser(description="Optimizely task runner (file .md only).")
    parser.add_argument(
        "task",
        type=Path,
        help="Task file .md (từ tasks/ hoặc đã convert từ Excel).",
    )
    parser.add_argument(
        "action",
        choices=("prepare", "apply"),
        help="prepare = fetch DOM; apply = update variation on API",
    )
    parser.add_argument("--token", default=os.environ.get("OPTIMIZELY_API_TOKEN"))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    if not args.token:
        print("Error: OPTIMIZELY_API_TOKEN required.", file=sys.stderr)
        return 1
    if not args.task.is_file():
        print(f"Error: task not found: {args.task}", file=sys.stderr)
        return 1

    suffix = args.task.suffix.lower()
    if suffix in (".xlsx", ".xlsm"):
        print(
            "Error: run_task.py chỉ nhận file .md.\n"
            "  Bước 1 — convert Excel: python3 excel_to_task.py <file.xlsx>\n"
            "  Bước 2 — duyệt tasks/<tên>.md, rồi: python3 run_task.py tasks/<tên>.md prepare",
            file=sys.stderr,
        )
        return 1
    if suffix != ".md":
        print("Error: task file phải là .md", file=sys.stderr)
        return 1

    try:
        task_path = args.task.resolve()
        task = parse_task_file(task_path)
        session = create_session(args.token)
        bundle = artifact_dir(task["experiment_id"], task["variation_id"])

        if args.action == "prepare":
            bundle = prepare_bundle(
                session,
                task_path=task_path,
                experiment_id=task["experiment_id"],
                variation_id=task["variation_id"],
            )
            print(f"PREPARE_OK {bundle}")
            print(f"DOM: {bundle / 'dom.html'}")
            print(f"MAP: {bundle / 'element-map.md'}")
            print(f"CODE: {bundle / 'variation.js'} {bundle / 'variation.css'}")
        else:
            result = apply_bundle(
                session,
                experiment_id=task["experiment_id"],
                variation_id=task["variation_id"],
                bundle=bundle,
                publish=task["publish"],
                dry_run=args.dry_run,
            )
            if args.dry_run:
                print_json(result)
            else:
                print("APPLY_OK")
                print_json(
                    {
                        "experiment_id": result.get("id"),
                        "variation_id": task["variation_id"],
                        "status": result.get("status"),
                        "published": task["publish"],
                    }
                )
    except OptimizelyAPIError as exc:
        print(f"API error ({exc.status_code}): {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
