"""Shared Optimizely REST API v2 client and variation helpers."""

from __future__ import annotations

import json
import os
from pathlib import Path

import requests

API_BASE_URL = "https://api.optimizely.com/v2"
MAX_PER_PAGE = 100
ROOT_DIR = Path(__file__).resolve().parent
ARTIFACTS_DIR = ROOT_DIR / "artifacts"


class OptimizelyAPIError(Exception):
    def __init__(self, status_code: int, message: str):
        self.status_code = status_code
        super().__init__(message)


def load_dotenv(path: Path | None = None) -> None:
    env_file = path or ROOT_DIR / ".env"
    if not env_file.is_file():
        return

    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip("'\""))


def env_int(name: str) -> int | None:
    value = os.environ.get(name)
    return int(value) if value else None


def create_session(api_token: str) -> requests.Session:
    session = requests.Session()
    session.headers.update(
        {
            "Authorization": f"Bearer {api_token}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
    )
    return session


def _format_error(response: requests.Response) -> str:
    try:
        payload = response.json()
        if isinstance(payload, dict):
            return payload.get("message") or json.dumps(payload)
    except ValueError:
        pass
    return response.text or f"HTTP {response.status_code}"


def _get_paginated_list(
    session: requests.Session,
    path: str,
    *,
    params: dict | None = None,
    per_page: int = MAX_PER_PAGE,
) -> list:
    items = []
    page = 1
    query = dict(params or {})

    while True:
        response = session.get(
            f"{API_BASE_URL}{path}",
            params={**query, "page": page, "per_page": per_page},
            timeout=30,
        )
        if not response.ok:
            raise OptimizelyAPIError(response.status_code, _format_error(response))

        batch = response.json()
        if not isinstance(batch, list):
            raise OptimizelyAPIError(
                response.status_code,
                "Unexpected response format: expected a JSON array.",
            )

        items.extend(batch)
        if len(batch) < per_page:
            break
        page += 1

    return items


def get_experiment_raw(session: requests.Session, experiment_id: int) -> dict:
    response = session.get(f"{API_BASE_URL}/experiments/{experiment_id}", timeout=30)
    if not response.ok:
        raise OptimizelyAPIError(response.status_code, _format_error(response))
    payload = response.json()
    if not isinstance(payload, dict):
        raise OptimizelyAPIError(
            response.status_code,
            "Unexpected response format: expected a JSON object.",
        )
    return payload


def list_projects(session: requests.Session, per_page: int = MAX_PER_PAGE) -> list:
    return _get_paginated_list(session, "/projects", per_page=per_page)


def list_experiments(
    session: requests.Session,
    project_id: int,
    per_page: int = MAX_PER_PAGE,
) -> list[dict]:
    experiments = _get_paginated_list(
        session,
        "/experiments",
        params={"project_id": project_id},
        per_page=per_page,
    )
    return [
        {
            "id": experiment["id"],
            "name": experiment["name"],
            "status": experiment["status"],
        }
        for experiment in experiments
    ]


def find_variation(experiment: dict, variation_id: int) -> dict:
    for variation in experiment.get("variations", []):
        if variation.get("variation_id") == variation_id:
            return variation
    raise ValueError(f"Variation {variation_id} not found in experiment {experiment.get('id')}")


def extract_variation_code(variation: dict) -> tuple[str, str]:
    """Return (javascript, css) from variation actions changes."""
    js_blocks: list[str] = []
    css_blocks: list[str] = []

    for action in variation.get("actions", []):
        for change in action.get("changes", []):
            change_type = change.get("type")
            value = (change.get("value") or "").strip()
            if not value:
                continue
            if change_type == "custom_code":
                js_blocks.append(value)
            elif change_type == "custom_css":
                css_blocks.append(value)

    return ("\n\n".join(js_blocks), "\n\n".join(css_blocks))


def get_preview_url(variation: dict) -> str | None:
    for action in variation.get("actions", []):
        share_link = action.get("share_link")
        if share_link:
            return share_link
    return None


def artifact_dir(experiment_id: int, variation_id: int) -> Path:
    return ARTIFACTS_DIR / str(experiment_id) / str(variation_id)


def _parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    meta: dict[str, str] = {}
    body = text

    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            for line in parts[1].strip().splitlines():
                if ":" not in line:
                    continue
                key, value = line.split(":", 1)
                meta[key.strip()] = value.strip()
            body = parts[2].lstrip("\n")

    return meta, body


def _optional_int(value: str | None) -> int | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned or cleaned.lower() in ("null", "none", "~"):
        return None
    return int(cleaned)


def experiment_scope_class(experiment_id: int) -> str:
    """Root CSS class for variation code: otp-{experiment_id}."""
    return f"otp-{experiment_id}"


def overall_revenue_metric() -> dict:
    return {
        "aggregator": "sum",
        "field": "revenue",
        "scope": "visitor",
        "winning_direction": "increasing",
    }


RUN_META_DIR = ARTIFACTS_DIR / "_meta"


def run_meta_path(task_path: Path) -> Path:
    return RUN_META_DIR / f"{task_path.stem}.json"


def write_run_meta(task_path: Path, data: dict) -> Path:
    """Persist setup IDs under artifacts/_meta/ — never modify tasks/*.md."""
    RUN_META_DIR.mkdir(parents=True, exist_ok=True)
    payload = {
        "source_task": str(task_path.resolve()),
        **data,
    }
    path = run_meta_path(task_path)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def load_run_meta(task_path: Path) -> dict | None:
    path = run_meta_path(task_path)
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else None


def resolve_task_ids(task: dict) -> dict:
    """Merge frontmatter with artifacts/_meta/{task}.json when IDs are empty."""
    run_meta = load_run_meta(task["task_path"])
    if not run_meta:
        return task

    resolved = dict(task)
    if resolved.get("experiment_id") is None and run_meta.get("experiment_id") is not None:
        resolved["experiment_id"] = int(run_meta["experiment_id"])
    if resolved.get("variation_id") is None and run_meta.get("variation_id") is not None:
        resolved["variation_id"] = int(run_meta["variation_id"])
    if resolved.get("project_id") is None and run_meta.get("project_id") is not None:
        resolved["project_id"] = int(run_meta["project_id"])
    resolved["run_meta"] = run_meta
    return resolved


def _post_resource(session: requests.Session, path: str, payload: dict) -> dict:
    response = session.post(f"{API_BASE_URL}{path}", json=payload, timeout=30)
    if not response.ok:
        raise OptimizelyAPIError(response.status_code, _format_error(response))
    data = response.json()
    if not isinstance(data, dict):
        raise OptimizelyAPIError(response.status_code, "Unexpected response format.")
    return data


def parse_task_file(task_path: Path) -> dict:
    """Parse task markdown with optional YAML frontmatter."""
    text = task_path.read_text(encoding="utf-8")
    meta, body = _parse_frontmatter(text)

    project_id = _optional_int(
        meta.get("optimizely_project_id") or meta.get("OPTIMIZELY_PROJECT_ID")
    )
    if project_id is None:
        project_id = env_int("OPTIMIZELY_PROJECT_ID")

    experiment_id = _optional_int(meta.get("experiment_id"))
    variation_id = _optional_int(meta.get("variation_id"))

    publish = meta.get("publish", "false").lower() in ("true", "1", "yes")
    return {
        "project_id": project_id,
        "experiment_id": experiment_id,
        "variation_id": variation_id,
        "publish": publish,
        "target_url": meta.get("target_url", "").strip() or None,
        "body": body,
        "task_path": task_path,
        "meta": meta,
    }


def require_task_ids(task: dict, *, action: str) -> tuple[int, int]:
    task = resolve_task_ids(task)
    experiment_id = task.get("experiment_id")
    variation_id = task.get("variation_id")
    if experiment_id is None or variation_id is None:
        missing = []
        if experiment_id is None:
            missing.append("experiment_id")
        if variation_id is None:
            missing.append("variation_id")
        meta_hint = run_meta_path(task["task_path"])
        raise ValueError(
            f"Action '{action}' requires: {', '.join(missing)}. "
            f"Run `setup` first (ghi vào {meta_hint}) hoặc điền trong frontmatter task."
        )
    return experiment_id, variation_id


def fetch_dom_html(url: str, *, device: str = "") -> str:
    from playwright.sync_api import sync_playwright

    mobile = device.upper() in ("SP", "MOBILE") or device in ("スマホ", "スマートフォン")
    viewport = {"width": 390, "height": 844} if mobile else {"width": 1440, "height": 900}

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport=viewport)
        page.goto(url, wait_until="networkidle", timeout=90_000)
        page.wait_for_timeout(2000)
        html = page.content()
        browser.close()
    return html


def prepare_bundle(
    session: requests.Session,
    *,
    task_path: Path,
    experiment_id: int | None = None,
    variation_id: int | None = None,
    task: dict | None = None,
) -> Path:
    if task is not None:
        experiment_id, variation_id = require_task_ids(task, action="prepare")
    elif experiment_id is None or variation_id is None:
        raise ValueError("prepare_bundle requires experiment_id and variation_id.")

    experiment = get_experiment_raw(session, experiment_id)
    variation = find_variation(experiment, variation_id)
    preview_url = get_preview_url(variation)
    if not preview_url:
        raise ValueError(f"No preview URL for variation {variation_id}.")

    js_code, css_code = extract_variation_code(variation)
    bundle = artifact_dir(experiment_id, variation_id)
    bundle.mkdir(parents=True, exist_ok=True)

    task_meta = parse_task_file(task_path)
    dom_url = task_meta.get("target_url") or preview_url
    device = task_meta.get("meta", {}).get("device", "")

    (bundle / "dom.html").write_text(
        fetch_dom_html(dom_url, device=device), encoding="utf-8"
    )
    if task_meta.get("target_url"):
        (bundle / "target-url.txt").write_text(task_meta["target_url"] + "\n", encoding="utf-8")
    write_code_file(bundle / "variation.js", js_code, placeholder="(chưa có JS)")
    write_code_file(bundle / "variation.css", css_code, placeholder="(chưa có CSS)")

    from dom_matcher import build_element_map_md

    task_body = task_meta["body"]
    element_map = build_element_map_md(
        task_body,
        (bundle / "dom.html").read_text(encoding="utf-8"),
        target_url=dom_url,
    )
    scope_class = experiment_scope_class(experiment_id)
    element_map += (
        "\n## Scope class (bắt buộc)\n\n"
        f"- Class cha: `{scope_class}` (`otp-{{experiment_id}}`)\n"
        f"- JS: thêm `{scope_class}` lên **block cha** đang chỉnh\n"
        f"- CSS: mọi selector phải bắt đầu từ `.{scope_class}`\n"
        "- Mục đích: tránh ảnh hưởng nội dung gốc hoặc vùng khác trên trang\n"
    )
    (bundle / "element-map.md").write_text(element_map, encoding="utf-8")

    return bundle


def apply_bundle(
    session: requests.Session,
    *,
    experiment_id: int,
    variation_id: int,
    bundle: Path,
    publish: bool = False,
    dry_run: bool = False,
) -> dict:
    experiment = get_experiment_raw(session, experiment_id)
    variation = find_variation(experiment, variation_id)

    js_code = read_code_file(bundle / "variation.js")
    css_code = read_code_file(bundle / "variation.css")

    if not js_code and not css_code:
        raise ValueError("variation.js và variation.css đều trống.")

    updated_actions = build_actions_with_code(
        variation.get("actions", []),
        js_code,
        css_code,
    )
    payload = {
        "variations": build_variations_update_payload(
            experiment,
            variation_id,
            updated_actions,
        )
    }

    if dry_run:
        return payload

    return update_experiment(
        session,
        experiment_id,
        payload,
        action="publish" if publish else None,
    )


def read_code_file(path: Path) -> str:
    if not path.is_file():
        return ""
    lines = []
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped.startswith("//") or stripped.startswith("/*") or stripped.startswith("*"):
            continue
        lines.append(line)
    return "\n".join(lines).strip()


def write_code_file(path: Path, content: str, *, placeholder: str) -> None:
    if content.strip():
        path.write_text(content.strip() + "\n", encoding="utf-8")
    else:
        path.write_text(f"// {placeholder}\n", encoding="utf-8")


def build_actions_with_code(
    actions: list[dict],
    js_code: str,
    css_code: str,
    *,
    css_selector: str = "head",
) -> list[dict]:
    updated_actions = []

    for action in actions:
        page_id = action["page_id"]
        preserved_changes = [
            change
            for change in action.get("changes", [])
            if change.get("type") not in ("custom_code", "custom_css")
        ]
        new_changes = list(preserved_changes)

        if js_code.strip():
            new_changes.append(
                {
                    "type": "custom_code",
                    "value": js_code.strip(),
                    "dependencies": [],
                }
            )

        if css_code.strip():
            new_changes.append(
                {
                    "type": "custom_css",
                    "value": css_code.strip(),
                    "selector": css_selector,
                    "dependencies": [],
                }
            )

        updated_actions.append({"page_id": page_id, "changes": new_changes})

    return updated_actions


def clean_variation_for_update(variation: dict) -> dict:
    payload = {
        "variation_id": variation["variation_id"],
        "name": variation.get("name"),
        "status": variation.get("status"),
        "weight": variation.get("weight"),
    }

    for field in ("key", "description", "archived", "feature_enabled", "variable_values"):
        if field in variation:
            payload[field] = variation[field]

    actions = []
    for action in variation.get("actions", []):
        actions.append(
            {
                "page_id": action["page_id"],
                "changes": action.get("changes", []),
            }
        )
    payload["actions"] = actions
    return payload


def build_variations_update_payload(
    experiment: dict,
    variation_id: int,
    updated_actions: list[dict],
) -> list[dict]:
    variations = []
    for variation in experiment.get("variations", []):
        if variation.get("variation_id") == variation_id:
            payload = clean_variation_for_update(variation)
            payload["actions"] = updated_actions
            variations.append(payload)
        else:
            variations.append(clean_variation_for_update(variation))
    return variations


def update_experiment(
    session: requests.Session,
    experiment_id: int,
    payload: dict,
    *,
    action: str | None = None,
) -> dict:
    params = {"action": action} if action else None
    response = session.patch(
        f"{API_BASE_URL}/experiments/{experiment_id}",
        params=params,
        json=payload,
        timeout=30,
    )
    if not response.ok:
        raise OptimizelyAPIError(response.status_code, _format_error(response))
    return response.json()


def print_json(data: object) -> None:
    print(json.dumps(data, indent=2, ensure_ascii=False))
