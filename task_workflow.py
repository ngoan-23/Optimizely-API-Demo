"""Parse task Markdown workflow sections and configure Optimizely experiments."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from optimizely_client import (
    OptimizelyAPIError,
    clean_variation_for_update,
    get_experiment_raw,
    overall_revenue_metric,
    update_experiment,
    write_run_meta,
    _get_paginated_list,
    _post_resource,
)

SECTION_HEADERS = {
    "experiment": re.compile(r"^##\s+1\.\s+create\s+experiment", re.I),
    "activation": re.compile(r"^##\s+2\.\s+configure\s+activation", re.I),
    "audience": re.compile(r"^##\s+3\.\s+configure\s+audiences?", re.I),
    "metrics": re.compile(r"^##\s+4\.\s+create\s+metrics?", re.I),
    "variation": re.compile(r"^##\s+5\.\s+create\s+or\s+update\s+variations?", re.I),
}

LABEL_ALIASES = {
    "mode": ("mode", "chế độ", "case"),
    "name": ("name", "tên", "activation name", "audience name", "experiment name"),
    "target_url": ("target url", "target_url", "url", "edit_url"),
    "type": ("type", "loại"),
    "condition": ("condition", "điều kiện", "conditions"),
    "variation_name": ("variation name", "variation_name", "tên variation"),
    "metric_type": ("type", "metric type", "metric_type"),
}


@dataclass
class WorkflowSection:
    fields: dict[str, str] = field(default_factory=dict)


@dataclass
class WorkflowConfig:
    experiment: WorkflowSection = field(default_factory=WorkflowSection)
    activation: WorkflowSection = field(default_factory=WorkflowSection)
    audience: WorkflowSection = field(default_factory=WorkflowSection)
    metrics: WorkflowSection = field(default_factory=WorkflowSection)
    variation: WorkflowSection = field(default_factory=WorkflowSection)
    task_body: str = ""


def _normalize_label(label: str) -> str:
    return re.sub(r"[\s_\-]+", " ", label.strip().lower())


def _canonical_key(label: str) -> str | None:
    normalized = _normalize_label(label)
    for key, aliases in LABEL_ALIASES.items():
        if normalized in aliases:
            return key
    return None


def _split_workflow_body(body: str) -> tuple[str, str]:
    """Return (workflow_part, task_part). Task starts at first non-workflow heading."""
    lines = body.splitlines()
    workflow_lines: list[str] = []
    task_start = len(lines)

    for index, line in enumerate(lines):
        if line.startswith("# ") and not line.lower().startswith("# workflow"):
            task_start = index
            break
        workflow_lines.append(line)

    workflow_part = "\n".join(workflow_lines).strip()
    task_part = "\n".join(lines[task_start:]).strip()
    return workflow_part, task_part


def _section_key(line: str) -> str | None:
    for key, pattern in SECTION_HEADERS.items():
        if pattern.match(line.strip()):
            return key
    if re.match(r"^###\s+case\s+1", line.strip(), re.I):
        return "case1"
    if re.match(r"^###\s+case\s+2", line.strip(), re.I):
        return "case2"
    return None


def _parse_section_fields(lines: list[str]) -> WorkflowSection:
    section = WorkflowSection()
    current_key: str | None = None
    buffer: list[str] = []

    def flush() -> None:
        nonlocal buffer, current_key
        if current_key:
            section.fields[current_key] = "\n".join(buffer).strip()
        buffer = []

    for raw in lines:
        line = raw.rstrip()
        if not line.strip():
            if current_key == "condition":
                buffer.append("")
            continue

        if line.startswith("### "):
            case = _section_key(line)
            if case == "case1":
                flush()
                current_key = None
                section.fields["mode"] = "existing"
                continue
            if case == "case2":
                flush()
                current_key = None
                section.fields["mode"] = "new"
                continue

        if ":" in line and not line.startswith(("-", "`", "|")):
            key_part, value_part = line.split(":", 1)
            canonical = _canonical_key(key_part)
            if canonical:
                flush()
                current_key = canonical
                value = value_part.strip()
                if value:
                    buffer = [value]
                else:
                    buffer = []
                continue

        if current_key == "condition":
            buffer.append(line.strip())

    flush()
    return section


def parse_workflow(body: str) -> WorkflowConfig:
    workflow_part, task_part = _split_workflow_body(body)
    config = WorkflowConfig(task_body=task_part)
    if not workflow_part:
        return config

    lines = workflow_part.splitlines()
    current_section: str | None = None
    section_lines: list[str] = []

    def flush_section() -> None:
        nonlocal section_lines, current_section
        if not current_section:
            section_lines = []
            return
        parsed = _parse_section_fields(section_lines)
        getattr(config, current_section).fields.update(parsed.fields)
        section_lines = []

    for line in lines:
        section = _section_key(line)
        if section in SECTION_HEADERS:
            flush_section()
            current_section = section
            continue
        if current_section:
            section_lines.append(line)

    flush_section()
    return config


def _field(section: WorkflowSection, *keys: str, default: str = "") -> str:
    for key in keys:
        value = section.fields.get(key, "").strip()
        if value:
            return value
    return default


def _mode(section: WorkflowSection) -> str:
    raw = _field(section, "mode").lower()
    if raw in ("existing", "use existing", "case 1", "case1", "có sẵn", "co san"):
        return "existing"
    if raw in ("new", "create", "case 2", "case2", "mới", "moi", "tạo mới", "tao moi"):
        return "new"
    if _field(section, "target_url") or _field(section, "condition"):
        return "new"
    if _field(section, "name"):
        return "existing"
    return "existing"


def list_pages(session, project_id: int) -> list[dict]:
    return _get_paginated_list(session, "/pages", params={"project_id": project_id})


def list_audiences(session, project_id: int) -> list[dict]:
    return _get_paginated_list(session, "/audiences", params={"project_id": project_id})


def find_by_name(items: list[dict], name: str) -> dict | None:
    target = name.strip()
    for item in items:
        if item.get("name", "").strip() == target:
            return item
    lowered = target.lower()
    for item in items:
        if item.get("name", "").strip().lower() == lowered:
            return item
    return None


def create_page(
    session,
    *,
    project_id: int,
    name: str,
    target_url: str,
) -> dict:
    payload = {
        "name": name,
        "project_id": project_id,
        "edit_url": target_url,
        "conditions": json.dumps(
            [
                "and",
                ["or", {"match_type": "simple", "type": "url", "value": target_url}],
            ]
        ),
        "activation_type": "immediate",
    }
    return _post_resource(session, "/pages", payload)


def build_custom_js_audience_conditions(code: str) -> str:
    snippet = code.strip()
    if not snippet:
        raise ValueError("Audience condition is required for Custom Javascript audience.")
    return json.dumps(["and", ["or", {"type": "code", "value": snippet}]])


def create_audience(
    session,
    *,
    project_id: int,
    name: str,
    audience_type: str,
    condition: str,
) -> dict:
    normalized_type = audience_type.strip().lower()
    if "javascript" in normalized_type or normalized_type in ("code", "custom"):
        conditions = build_custom_js_audience_conditions(condition)
    else:
        raise ValueError(
            f"Unsupported audience type '{audience_type}'. "
            "Currently supported: Custom Javascript."
        )

    payload = {
        "project_id": project_id,
        "name": name,
        "conditions": conditions,
    }
    return _post_resource(session, "/audiences", payload)


def create_experiment(
    session,
    *,
    project_id: int,
    name: str,
    page_id: int,
    audience_id: int | None,
    metrics: list[dict],
    variation_name: str,
) -> dict:
    audience_conditions = (
        json.dumps(["and", {"audience_id": audience_id}])
        if audience_id
        else "everyone"
    )
    payload = {
        "project_id": project_id,
        "name": name,
        "page_ids": [page_id],
        "audience_conditions": audience_conditions,
        "metrics": metrics,
        "variations": [
            {
                "name": "Original",
                "weight": 5000,
                "status": "active",
                "actions": [{"page_id": page_id, "changes": []}],
            },
            {
                "name": variation_name,
                "weight": 5000,
                "status": "active",
                "actions": [{"page_id": page_id, "changes": []}],
            },
        ],
    }
    return _post_resource(session, "/experiments", payload)


def _variation_payload(variation: dict) -> dict:
    payload = clean_variation_for_update(variation)
    payload["status"] = variation.get("status") or "active"
    return payload


def ensure_variation(
    session,
    experiment: dict,
    *,
    variation_id: int | None,
    variation_name: str,
    page_id: int,
) -> dict:
    variations = experiment.get("variations", [])
    if variation_id:
        for variation in variations:
            if variation.get("variation_id") == variation_id:
                return variation
        raise ValueError(f"Variation {variation_id} not found in experiment {experiment['id']}.")

    if variation_name:
        found = find_by_name(variations, variation_name)
        if found:
            return found

    for variation in variations:
        name = variation.get("name", "")
        if name and name.lower() != "original":
            return variation

    next_name = variation_name or f"Variation #{len(variations)}"
    updated = [_variation_payload(v) for v in variations]
    updated.append(
        {
            "name": next_name,
            "weight": 0,
            "status": "active",
            "actions": [{"page_id": page_id, "changes": []}],
        }
    )
    result = update_experiment(
        session,
        experiment["id"],
        {"variations": updated},
    )
    for variation in result.get("variations", []):
        if variation.get("name") == next_name:
            return variation
    raise OptimizelyAPIError(500, "Created variation but could not resolve variation_id.")


def merge_metrics(existing: list[dict]) -> list[dict]:
    metric = overall_revenue_metric()
    for item in existing:
        if (
            item.get("aggregator") == metric["aggregator"]
            and item.get("field") == metric["field"]
            and item.get("scope") == metric["scope"]
        ):
            return existing
    return [*existing, metric]


def resolve_page(session, project_id: int, section: WorkflowSection) -> tuple[int, str]:
    mode = _mode(section)
    name = _field(section, "name")
    if mode == "existing":
        if not name:
            raise ValueError("Activation section requires Name when using an existing activation.")
        page = find_by_name(list_pages(session, project_id), name)
        if not page:
            raise ValueError(f"Activation '{name}' not found in project {project_id}.")
        return page["id"], page["name"]

    target_url = _field(section, "target_url")
    if not name or not target_url:
        raise ValueError("New activation requires Name and Target URL.")
    existing = find_by_name(list_pages(session, project_id), name)
    if existing:
        return existing["id"], existing["name"]
    page = create_page(session, project_id=project_id, name=name, target_url=target_url)
    return page["id"], page["name"]


def resolve_audience(
    session, project_id: int, section: WorkflowSection
) -> tuple[int | None, str]:
    mode = _mode(section)
    name = _field(section, "name")
    if mode == "existing":
        if not name:
            raise ValueError("Audience section requires Name when using an existing audience.")
        audience = find_by_name(list_audiences(session, project_id), name)
        if not audience:
            raise ValueError(f"Audience '{name}' not found in project {project_id}.")
        return audience["id"], audience["name"]

    audience_type = _field(section, "type", default="Custom Javascript")
    condition = _field(section, "condition")
    if not name:
        raise ValueError("New audience requires Name.")
    existing = find_by_name(list_audiences(session, project_id), name)
    if existing:
        return existing["id"], existing["name"]
    audience = create_audience(
        session,
        project_id=project_id,
        name=name,
        audience_type=audience_type,
        condition=condition,
    )
    return audience["id"], audience["name"]


def _plan_resources(
    session,
    project_id: int,
    workflow: WorkflowConfig,
) -> dict:
    activation_mode = _mode(workflow.activation)
    audience_mode = _mode(workflow.audience)
    page_name = _field(workflow.activation, "name")
    audience_name = _field(workflow.audience, "name")

    page_plan: dict = {"mode": activation_mode, "name": page_name}
    if activation_mode == "existing":
        page = find_by_name(list_pages(session, project_id), page_name)
        if not page:
            raise ValueError(f"Activation '{page_name}' not found in project {project_id}.")
        page_plan["id"] = page["id"]
    else:
        page_plan["target_url"] = _field(workflow.activation, "target_url")

    audience_plan: dict = {"mode": audience_mode, "name": audience_name}
    if audience_mode == "existing":
        audience = find_by_name(list_audiences(session, project_id), audience_name)
        if not audience:
            raise ValueError(f"Audience '{audience_name}' not found in project {project_id}.")
        audience_plan["id"] = audience["id"]
    else:
        audience_plan["type"] = _field(workflow.audience, "type", default="Custom Javascript")
        audience_plan["condition"] = _field(workflow.audience, "condition")

    return {"page": page_plan, "audience": audience_plan}


def run_setup(
    session,
    *,
    task_path: Path,
    task: dict,
    workflow: WorkflowConfig,
    dry_run: bool = False,
) -> dict:
    project_id = task.get("project_id")
    if not project_id:
        raise ValueError(
            "optimizely_project_id is required in task frontmatter or .env."
        )

    experiment_name = _field(workflow.experiment, "name") or task_path.stem
    variation_name = _field(workflow.variation, "variation_name", default="Variation #1")
    metrics = merge_metrics([])
    resources = _plan_resources(session, project_id, workflow)

    plan = {
        "project_id": project_id,
        "experiment_name": experiment_name,
        "page": resources["page"],
        "audience": resources["audience"],
        "metrics": metrics,
        "variation_name": variation_name,
        "experiment_id": task.get("experiment_id"),
        "variation_id": task.get("variation_id"),
        "publish": task.get("publish", False),
    }

    if dry_run:
        return {"dry_run": True, "plan": plan}

    page_id, page_name = resolve_page(session, project_id, workflow.activation)
    audience_id, audience_name = resolve_audience(session, project_id, workflow.audience)

    experiment_id = task.get("experiment_id")
    variation_id = task.get("variation_id")

    if experiment_id:
        experiment = get_experiment_raw(session, experiment_id)
        audience_conditions = (
            json.dumps(["and", {"audience_id": audience_id}])
            if audience_id
            else experiment.get("audience_conditions") or "everyone"
        )
        payload = {
            "page_ids": [page_id],
            "audience_conditions": audience_conditions,
            "metrics": merge_metrics(experiment.get("metrics", [])),
            "variations": [
                _variation_payload(v) for v in experiment.get("variations", [])
            ],
        }
        experiment = update_experiment(session, experiment_id, payload)
    else:
        experiment = create_experiment(
            session,
            project_id=project_id,
            name=experiment_name,
            page_id=page_id,
            audience_id=audience_id,
            metrics=metrics,
            variation_name=variation_name,
        )
        experiment_id = experiment["id"]

    variation = ensure_variation(
        session,
        experiment,
        variation_id=variation_id,
        variation_name=variation_name,
        page_id=page_id,
    )
    variation_id = variation["variation_id"]

    meta_path = write_run_meta(
        task_path,
        {
            "project_id": project_id,
            "experiment_id": experiment_id,
            "variation_id": variation_id,
            "page_id": page_id,
            "audience_id": audience_id,
            "publish": task.get("publish", False),
            "status": experiment.get("status"),
        },
    )

    return {
        "project_id": project_id,
        "experiment_id": experiment_id,
        "variation_id": variation_id,
        "page_id": page_id,
        "audience_id": audience_id,
        "status": experiment.get("status"),
        "run_meta": str(meta_path),
    }
