#!/usr/bin/env python3
"""
List Optimizely projects and experiments via the Web Experimentation REST API v2.

Docs:
  - https://docs.developers.optimizely.com/web-experimentation/docs/rest-api-getting-started
  - https://docs.developers.optimizely.com/web-experimentation/reference/list_projects
  - https://docs.developers.optimizely.com/web-experimentation/reference/list_experiments
  - https://docs.developers.optimizely.com/web-experimentation/reference/get_experiment
"""

import argparse
import os
import sys

import requests

from optimizely_client import (
    OptimizelyAPIError,
    create_session,
    env_int,
    extract_variation_code,
    get_experiment_raw,
    list_experiments,
    list_projects,
    load_dotenv,
    print_json,
)


def get_experiment_summary(session, experiment_id: int) -> dict:
    experiment = get_experiment_raw(session, experiment_id)
    return {
        "id": experiment.get("id"),
        "name": experiment.get("name"),
        "status": experiment.get("status"),
        "type": experiment.get("type"),
        "project_id": experiment.get("project_id"),
        "key": experiment.get("key"),
        "last_modified": experiment.get("last_modified"),
        "traffic_allocation": experiment.get("traffic_allocation"),
        "holdback": experiment.get("holdback"),
        "variations": [
            {
                "variation_id": variation.get("variation_id"),
                "name": variation.get("name"),
                "status": variation.get("status"),
                "weight": variation.get("weight"),
                "javascript": extract_variation_code(variation)[0] or None,
                "css": extract_variation_code(variation)[1] or None,
                "actions": variation.get("actions"),
            }
            for variation in experiment.get("variations", [])
        ],
    }


def main() -> int:
    load_dotenv()

    parser = argparse.ArgumentParser(
        description="List Optimizely projects, experiments, or experiment details."
    )
    parser.add_argument(
        "--token",
        default=os.environ.get("OPTIMIZELY_API_TOKEN"),
        help="Personal access token (or set in .env / OPTIMIZELY_API_TOKEN).",
    )
    parser.add_argument(
        "--project-id",
        type=int,
        default=env_int("OPTIMIZELY_PROJECT_ID"),
        help="Project ID to list experiments for (e.g. 26750200786).",
    )
    parser.add_argument(
        "--experiment-id",
        type=int,
        default=env_int("OPTIMIZELY_EXPERIMENT_ID"),
        help="Experiment ID to fetch details and variations (e.g. 6532118247899136).",
    )
    args = parser.parse_args()

    if not args.token:
        print(
            "Error: API token is required. Set OPTIMIZELY_API_TOKEN or pass --token.",
            file=sys.stderr,
        )
        return 1

    try:
        session = create_session(args.token)
        if args.experiment_id:
            result = get_experiment_summary(session, args.experiment_id)
        elif args.project_id:
            result = list_experiments(session, args.project_id)
        else:
            result = list_projects(session)
        print_json(result)
    except OptimizelyAPIError as exc:
        print(f"API error ({exc.status_code}): {exc}", file=sys.stderr)
        return 1
    except requests.RequestException as exc:
        print(f"Request failed: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
