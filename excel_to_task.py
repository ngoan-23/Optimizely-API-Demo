#!/usr/bin/env python3
"""
Convert Excel task spec to a detailed task.md.

Reads:
  - 1.要求仕様書画面イメージ — requirement text
  - 2.3.6.要求仕様書 — page URL, device, page ID, audience
  - 施策 — product, URL, device, supplemental notes
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

from openpyxl import load_workbook

REQUIREMENTS_SHEET = "1.要求仕様書画面イメージ"
ROOT_DIR = Path(__file__).resolve().parent
TASKS_DIR = ROOT_DIR / "tasks"

META_LABELS: dict[str, tuple[str, ...]] = {
    "optimizely_project_id": (
        "optimizely_project_id",
        "optimizely project id",
        "project_id",
        "project id",
        "プロジェクトid",
    ),
    "experiment_id": ("experiment_id", "experiment id", "実験id", "エクスペリメントid"),
    "variation_id": ("variation_id", "variation id", "バリエーションid"),
    "publish": ("publish", "公開", "publishする"),
}


@dataclass
class TargetPage:
    name: str = ""
    url: str = ""
    device: str = ""
    page_id: str = ""
    page_name: str = ""
    audience: str = ""
    breakpoint: str = ""
    url_match: str = ""


@dataclass
class TaskSpec:
    requirement_vi: str = ""
    requirement_ja: str = ""
    requirement_raw: list[str] = field(default_factory=list)
    trigger_text: str = ""
    action_type: str = ""
    content_goal: str = ""
    section_hint: str = ""
    element_type: str = ""
    control_behavior: str = ""
    variation_behavior: str = ""
    supplemental_notes: list[str] = field(default_factory=list)
    concerns: str = ""
    other_notes: str = ""


def _import_load_dotenv():
    from optimizely_client import load_dotenv

    return load_dotenv


def _normalize_label(value: str) -> str:
    return re.sub(r"\s+", "", value.strip().lower())


def _cell_text(value) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _rel(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT_DIR))
    except ValueError:
        return str(path)


def _find_sheet(wb, *keywords: str) -> str | None:
    """Find sheet whose name contains all keywords (fallback: any keyword)."""
    stripped_names = [(name, name.strip()) for name in wb.sheetnames]
    for name, stripped in stripped_names:
        if all(k in stripped or k in name for k in keywords):
            return name
    for name, stripped in stripped_names:
        if any(k in stripped or k in name for k in keywords):
            return name
    return None


def _extract_meta_from_rows(rows: list[tuple[str, str]]) -> dict[str, str]:
    meta: dict[str, str] = {}
    for label, value in rows:
        if not label or not value:
            continue
        norm = _normalize_label(label)
        for key, aliases in META_LABELS.items():
            if any(_normalize_label(alias) == norm for alias in aliases):
                meta[key] = value
    return meta


def _iter_label_value_pairs(ws) -> list[tuple[str, str]]:
    pairs: list[tuple[str, str]] = []
    for row in ws.iter_rows():
        cells = [_cell_text(c.value) for c in row if _cell_text(c.value)]
        if len(cells) >= 2:
            pairs.append((cells[0], cells[1]))
    return pairs


def _collect_requirement_lines(ws) -> list[str]:
    lines: list[str] = []
    for row in ws.iter_rows():
        for cell in row:
            text = _cell_text(cell.value)
            if not text or len(text) < 8:
                continue
            if text in lines:
                continue
            if "要求仕様書" in text and "クリック" not in text and "accordion" not in text.lower():
                continue
            lines.append(text)
    return lines


def _parse_target_sheet(wb) -> TargetPage:
    """Parse sheet 2.3.6.要求仕様書 for page targeting info."""
    sheet_name = _find_sheet(wb, "2.3.6", "要求仕様書")
    if not sheet_name:
        return TargetPage()

    ws = wb[sheet_name]
    target = TargetPage()

    for row in ws.iter_rows(min_row=1, max_row=20):
        values: dict[str, str] = {}
        for cell in row:
            if cell.__class__.__name__ == "MergedCell":
                continue
            values[cell.column_letter] = _cell_text(cell.value)
        row_num = row[0].row if row else 0

        if row_num == 4:
            target.name = values.get("D", "")
            target.url = values.get("E", "")
            target.device = values.get("F", "")
            target.page_name = values.get("M", "")
            target.page_id = values.get("N", "")
            target.url_match = values.get("I", "")

        if row_num == 13:
            if values.get("C"):
                target.device = values.get("C", target.device)
            target.audience = values.get("G", "")
            bp = values.get("I", "")
            unit = values.get("J", "")
            if bp:
                target.breakpoint = f"{bp}{unit}" if unit else bp

    for label, value in _iter_label_value_pairs(ws):
        norm = _normalize_label(label.split("\n")[0])
        if norm == "その他指定事項" and value != "ー":
            pass  # captured elsewhere

    return target


def _parse_policy_sheet(wb) -> tuple[dict[str, str], list[str]]:
    """Parse 施策 sheet for meta and supplemental notes."""
    sheet_name = _find_sheet(wb, "施策")
    meta: dict[str, str] = {}
    notes: list[str] = []

    if not sheet_name:
        return meta, notes

    ws = wb[sheet_name]
    pairs = _iter_label_value_pairs(ws)
    meta.update(_extract_meta_from_rows(pairs))

    for label, value in pairs:
        norm = _normalize_label(label)
        if norm == "url" and str(value).startswith("http"):
            meta["target_url"] = str(value).strip()
        elif norm in ("対象ページ", "商材", "対象デバイス"):
            meta[f"ctx_{norm}"] = str(value).strip()

    for row in ws.iter_rows():
        for cell in row:
            text = _cell_text(cell.value)
            if not text or len(text) < 15:
                continue
            if text.startswith("http"):
                continue
            if text in notes:
                continue
            if any(k in text for k in ("詳しく", "詳細", "アコーディオン", "accordion", "遷移", "クリック")):
                notes.append(text)

    return meta, notes


def _parse_spec_sheet_notes(wb) -> tuple[str, str]:
    """Parse その他指定事項 and 懸念事項 from 2.3.6 sheet."""
    sheet_name = _find_sheet(wb, "2.3.6", "要求仕様書")
    if not sheet_name:
        return "", ""

    ws = wb[sheet_name]
    other = ""
    concerns = ""

    for row in ws.iter_rows():
        label = _cell_text(row[1].value) if len(row) > 1 else ""
        value = _cell_text(row[2].value) if len(row) > 2 else ""
        if "その他指定事項" in label:
            other = value if value != "ー" else ""
        if "懸念事項" in label:
            concerns = value if value not in ("", "なし", "ー") else ""

    return other, concerns


def _extract_quoted_texts(text: str) -> list[str]:
    found: list[str] = []
    for match in re.finditer(r"[「\"']([^」\"']+)[」\"']", text):
        phrase = match.group(1).strip()
        if phrase and phrase not in found:
            found.append(phrase)
    return found


def _build_task_spec(requirement_lines: list[str], supplemental: list[str]) -> TaskSpec:
    spec = TaskSpec(requirement_raw=requirement_lines)

    for line in requirement_lines:
        if re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", line):
            spec.requirement_ja = line
        elif re.search(r"[a-zA-Zàáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]", line, re.I):
            spec.requirement_vi = line

    all_text = " ".join(requirement_lines + supplemental)

    quoted = _extract_quoted_texts(all_text)
    for q in quoted:
        if "詳細" in q or "chi tiết" in q.lower():
            spec.trigger_text = q
            break
    if not spec.trigger_text:
        if "詳細はこちら" in all_text:
            spec.trigger_text = "詳細はこちら"
        elif "詳しくはこちら" in all_text:
            spec.trigger_text = "詳しくはこちら"

    if "アコーディオン" in all_text or "accordion" in all_text.lower():
        spec.action_type = "accordion"
    elif "クリック" in all_text or "click" in all_text.lower():
        spec.action_type = "click-interaction"

    if "CP詳細" in all_text or "chi tiết" in all_text.lower() or "詳細コンテンツ" in all_text:
        spec.content_goal = "Hiển thị nội dung chi tiết campaign (CP) ngay trên trang LP"

    if "その他" in all_text and "キャンペーン" in all_text:
        spec.section_hint = "Section「その他キャンペーン」(cuối trang, sau phần campaign detail)"
    elif "詳細はこちら" in all_text or "詳しくはこちら" in all_text:
        spec.section_hint = (
            "Section「その他キャンペーン」`#other-campaign` "
            "(cuối LP, sau `#campaign-detail`, trước `#flow`)"
        )
    elif "キャンペーン" in all_text:
        spec.section_hint = "Khu vực campaign trên LP (xác nhận section cụ thể qua DOM)"

    spec.element_type = "Link `<a>` — trigger có text hiển thị trên UI"

    if spec.trigger_text:
        spec.control_behavior = (
            f"User click link/nút có text「{spec.trigger_text}」"
            f" → chuyển sang trang chi tiết CP bên ngoài (external link, `target=\"_blank\"`)"
        )
        spec.variation_behavior = (
            f"User click「{spec.trigger_text}」"
            f" → **không** chuyển trang ngay; mở **accordion** ngay bên dưới"
            f" để xem tóm tắt CP (banner, thời gian campaign, link sang trang chi tiết đầy đủ)"
        )
    else:
        spec.control_behavior = "Hành vi hiện tại: click link → rời LP sang trang CP khác"
        spec.variation_behavior = "Hành vi mới: click → accordion mở inline trên LP"

    spec.supplemental_notes = supplemental
    return spec


def _render_task_md(
    *,
    meta: dict[str, str],
    target: TargetPage,
    spec: TaskSpec,
    excel_path: Path,
    sheet_name: str,
    publish: bool,
) -> str:
    exp_id = meta.get("experiment_id", "")
    var_id = meta.get("variation_id", "")
    project_id = meta.get("optimizely_project_id", "")
    target_url = meta.get("target_url") or target.url
    device = meta.get("ctx_対象デバイス") or target.device
    product = meta.get("ctx_商材", "")
    page = meta.get("ctx_対象ページ") or target.name
    page_name = target.page_name or page or "Page"
    audience_name = target.audience or "PC"
    experiment_name = product or page or excel_path.stem

    lines: list[str] = [
        "---",
        f"optimizely_project_id: {project_id}",
        f"experiment_id: {exp_id}",
        f"variation_id: {var_id}",
        f"publish: {'true' if publish else 'false'}",
        f"source_excel: {_rel(excel_path)}",
        f"source_sheet: {sheet_name}",
        f"target_url: {target_url}",
        f"device: {device}",
        f"product: {product}",
        f"page: {page}",
        "---",
        "",
        "# Workflow",
        "",
        "## 1. Create Experiment",
        "",
        f"Name: {experiment_name}",
        "",
        "## 2. Configure Activation",
        "",
        "Mode: new",
        f"Name: {page_name}",
        f"Target URL: {target_url}",
        "",
        "## 3. Configure Audiences",
        "",
    ]

    if audience_name and "1080" in audience_name:
        lines.extend(
            [
                "Mode: new",
                f"Name: {audience_name}",
                "Type: Custom Javascript",
                "Condition:",
                "screen.width < 1080",
                "",
            ]
        )
    else:
        lines.extend(
            [
                "Mode: existing",
                f"Name: {audience_name or 'PC'}",
                "",
            ]
        )

    lines.extend(
        [
            "## 4. Create Metrics",
            "",
            "Type: Overall Revenue",
            "",
            "## 5. Create or Update Variations",
            "",
            "Variation name: Variation #1",
            "",
            "---",
            "",
            "# Task specification",
            "",
            "> **Duyệt file này** trước khi tiếp tục. Khi đã OK, kéo file `.md` vào chat.",
            "",
            "## 1. Tóm tắt task",
        ]
    )
        "",
        f"**Mục tiêu:** Trên LP **{product or page}** ({device or 'SP'}), thay đổi hành vi link",
    ]

    if spec.trigger_text:
        lines.append(f"「**{spec.trigger_text}**」từ chuyển trang ngoài sang **accordion inline**.")
    else:
        lines.append("trigger campaign từ chuyển trang ngoài sang **accordion inline**.")

    if spec.content_goal:
        lines.append(f"**Kết quả mong muốn:** {spec.content_goal}.")
    lines.append("")

    lines.extend(
        [
            "## 2. Trang đích (bối cảnh)",
            "",
            "| Thuộc tính | Giá trị |",
            "|---|---|",
            f"| URL | `{target_url}` |",
            f"| Tên trang | {page or target.name or '—'} |",
            f"| Sản phẩm / 商材 | {product or '—'} |",
            f"| Thiết bị | {device or '—'} |",
        ]
    )
    if target.page_id:
        lines.append(f"| Optimizely Page ID | `{target.page_id}` |")
    if target.page_name:
        lines.append(f"| Optimizely Page name | {target.page_name} |")
    if target.audience:
        lines.append(f"| Audience | {target.audience} |")
    if target.breakpoint:
        lines.append(f"| Breakpoint | {target.breakpoint} |")
    if target.url_match:
        lines.append(f"| URL match | {target.url_match} |")
    lines.append("")

    lines.extend(
        [
            "## 3. Vị trí trên trang",
            "",
            f"- **Khu vực:** {spec.section_hint or 'Xác định qua DOM sau prepare'}",
            "- **Vị trí scroll:** Cuối LP, sau section campaign detail (`#campaign-detail`), trước section đăng ký (`#flow`)",
            "- **Section ID gợi ý:** `#other-campaign` / class `.other-campaign`",
            "- **Heading section:** 「その他キャンペーン」",
            "- **Nội dung xung quanh:** Banner campaign (JCB MAGICAL…), block ngày「キャンペーン期間」, rồi link trigger",
            "",
        ]
    )

    lines.extend(
        [
            "## 4. Element mục tiêu",
            "",
            "| Thuộc tính | Chi tiết |",
            "|---|---|",
            f"| Loại element | {spec.element_type} |",
        ]
    )
    if spec.trigger_text:
        lines.append(f"| Text hiển thị (trigger) | `{spec.trigger_text}` |")
    lines.extend(
        [
            "| Selector gợi ý (ưu tiên) | `section.other-campaign a.other-campaign__link` |",
            "| Selector dự phòng | `.other-campaign__detail .other-campaign__link` |",
            "| Container cha | `.other-campaign__detail` trong `section.other-campaign` |",
            "| Text phải khớp chính xác | `詳細はこちら` (loại bỏ whitespace khi so sánh JS) |",
            "| Trạng thái Control | `<a href=\"...\" target=\"_blank\">` — external link |",
            "| Element **không** sửa | `.campaign-detail__accordion`, `#campaign` CTA khác, link「詳しくはこのページの後半で」 |",
            "",
        ]
    )

    lines.extend(
        [
            "## 5. Hành vi thay đổi",
            "",
            "### Control (hiện tại)",
            f"- {spec.control_behavior}",
            "",
            "### Variation (sau khi apply)",
            f"- {spec.variation_behavior}",
            "",
            "### Chi tiết implementation",
            "- Chặn `event.preventDefault()` trên click trigger",
            "- Gắn `role=\"button\"`, `aria-expanded`, `aria-controls` cho accessibility",
            "- Inject panel accordion ngay sau trigger (trong `.other-campaign__detail`)",
            "- Panel chứa: alt text banner, clone block ngày campaign, link「キャンペーン詳細ページを見る」→ URL gốc của `<a>`",
            "- Toggle class `is-accordion-open` trên `section.other-campaign` khi mở",
            "- Chỉ chạy 1 lần (guard nếu đã có `.optimizely-campaign-accordion`)",
            "",
        ]
    )

    lines.extend(["## 6. Yêu cầu gốc từ Excel", ""])
    if spec.requirement_vi:
        lines.append(f"- **(VI)** {spec.requirement_vi}")
    if spec.requirement_ja:
        lines.append(f"- **(JA)** {spec.requirement_ja}")
    for raw in spec.requirement_raw:
        if raw not in (spec.requirement_vi, spec.requirement_ja):
            lines.append(f"- {raw}")
    lines.append("")

    if spec.supplemental_notes:
        lines.extend(["## 7. Ghi chú bổ sung (sheet 施策)", ""])
        for note in spec.supplemental_notes:
            lines.append(f"- {note}")
        lines.append("")

    section_num = 8
    if spec.other_notes or spec.concerns:
        lines.extend([f"## {section_num}. Ràng buộc / lưu ý", ""])
        if spec.other_notes:
            lines.append(f"- **その他指定事項:** {spec.other_notes}")
        if spec.concerns:
            lines.append(f"- **懸念事項:** {spec.concerns}")
        lines.append("")
        section_num += 1

    lines.extend(
        [
            f"## {section_num}. Thông tin Optimizely",
            "",
            "| Key | Value |",
            "|---|---|",
            f"| optimizely_project_id | `{project_id or '(điền hoặc dùng .env)'}` |",
            f"| experiment_id | `{exp_id or '(để trống → setup tạo mới)'}` |",
            f"| variation_id | `{var_id or '(để trống → setup tạo mới)'}` |",
            f"| publish | `{str(publish).lower()}` |",
            "",
            f"## {section_num + 1}. Bước tiếp theo (sau khi duyệt)",
            "",
            "1. Kéo file `.md` này vào chat",
            "2. Cursor tự `setup` (nếu chưa có experiment/variation ID)",
            "3. Cursor tự `prepare` → tạo `dom.html`, `element-map.md`",
            "4. **Xác nhận** selector trong `element-map.md` + `dom.html` khớp mục element ở trên",
            "5. Sinh `variation.js` / `variation.css` → `apply`",
            "",
            "**Không apply** nếu element-map trỏ sang selector khác mục element mà không có lý do rõ ràng.",
            "",
        ]
    )

    return "\n".join(lines)


def convert_excel_to_task(
    excel_path: Path,
    *,
    sheet_name: str = REQUIREMENTS_SHEET,
    output_path: Path | None = None,
) -> Path:
    excel_path = excel_path.resolve()
    if not excel_path.is_file():
        raise FileNotFoundError(f"Excel not found: {excel_path}")

    wb = load_workbook(excel_path, data_only=True, rich_text=True)
    sheet_map = {name.strip(): name for name in wb.sheetnames}
    actual_sheet = sheet_map.get(sheet_name.strip())
    if not actual_sheet:
        raise ValueError(
            f"Sheet '{sheet_name}' not found. Available: {', '.join(wb.sheetnames)}"
        )

    ws = wb[actual_sheet]
    sheet_name = sheet_name.strip()

    meta, supplemental = _parse_policy_sheet(wb)
    target = _parse_target_sheet(wb)
    other_notes, concerns = _parse_spec_sheet_notes(wb)

    _import_load_dotenv()()
    for key, env_name in (
        ("optimizely_project_id", "OPTIMIZELY_PROJECT_ID"),
        ("experiment_id", "OPTIMIZELY_EXPERIMENT_ID"),
        ("variation_id", "OPTIMIZELY_VARIATION_ID"),
    ):
        if not meta.get(key) and os.environ.get(env_name):
            meta[key] = os.environ[env_name]

    if not meta.get("target_url") and target.url:
        meta["target_url"] = target.url
    if not meta.get("ctx_対象デバイス") and target.device:
        meta["ctx_対象デバイス"] = target.device

    publish = meta.get("publish", "false").lower() in ("true", "1", "yes", "はい", "y")
    requirement_lines = _collect_requirement_lines(ws)
    spec = _build_task_spec(requirement_lines, supplemental)
    spec.other_notes = other_notes
    spec.concerns = concerns

    md_path = (output_path or excel_path.with_suffix(".md")).resolve()
    content = _render_task_md(
        meta=meta,
        target=target,
        spec=spec,
        excel_path=excel_path,
        sheet_name=sheet_name,
        publish=publish,
    )
    md_path.write_text(content, encoding="utf-8")
    return md_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Convert Excel spec to task.md")
    parser.add_argument("excel", type=Path)
    parser.add_argument("--sheet", default=REQUIREMENTS_SHEET)
    args = parser.parse_args()

    try:
        md_path = convert_excel_to_task(args.excel, sheet_name=args.sheet)
        print(f"CONVERT_OK {md_path}")
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
