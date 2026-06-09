"""Match Excel requirement text against target page DOM to locate elements."""

from __future__ import annotations

import re
from html import unescape


SKIP_TERMS = frozenset(
    {
        "task",
        "from",
        "excel",
        "text",
        "click",
        "sheet",
        "mockup",
        "images",
        "element",
        "trang",
        "code",
        "prepare",
        "output",
        "accordion",
        "campaign",
        "http",
        "https",
        "false",
        "true",
    }
)

VISIBLE_TAGS = frozenset(
    {"a", "button", "p", "span", "h1", "h2", "h3", "h4", "h5", "h6", "dt", "dd", "li", "td", "th"}
)


def parse_requirement_section(task_body: str) -> str:
    """Extract only bullet lines under the Yêu cầu heading."""
    match = re.search(
        r"##\s*Yêu cầu[^\n]*\n+(.*?)(?:\n## |\Z)",
        task_body,
        flags=re.DOTALL | re.IGNORECASE,
    )
    if match:
        return match.group(1).strip()
    return task_body


def extract_search_terms(text: str) -> list[str]:
    """Pull meaningful UI phrases from requirement text for DOM lookup."""
    terms: list[str] = []

    for match in re.finditer(r"[「\"']([^」\"']{2,80})[」\"']", text):
        terms.append(match.group(1).strip())

    ui_phrases = [
        "詳細はこちら",
        "その他キャンペーン",
        "その他 キャンペーン",
        "キャンペーン期間",
        "アコーディオン",
        "CP詳細内容",
        "Xem chi tiết tại đây",
    ]
    for phrase in ui_phrases:
        if phrase in text and phrase not in terms:
            terms.append(phrase)

    for match in re.finditer(r"[\u3040-\u30ff\u4e00-\u9fff]{4,30}", text):
        phrase = match.group(0).strip()
        if phrase in {"要求仕様書画面イメージ", "確認することができる"}:
            continue
        if phrase not in terms:
            terms.append(phrase)

    deduped: list[str] = []
    for term in terms:
        if term and term not in deduped and term.lower() not in SKIP_TERMS:
            deduped.append(term)
    return deduped[:12]


def _compact_html(html: str) -> str:
    return re.sub(r"\s+", " ", unescape(html)).strip()


def _strip_non_content(html: str) -> str:
    html = re.sub(r"<script\b[^>]*>.*?</script>", " ", html, flags=re.DOTALL | re.IGNORECASE)
    html = re.sub(r"<style\b[^>]*>.*?</style>", " ", html, flags=re.DOTALL | re.IGNORECASE)
    html = re.sub(r"<!--.*?-->", " ", html, flags=re.DOTALL)
    return html


def _tag_opening_at(html: str, index: int) -> str | None:
    start = html.rfind("<", 0, index)
    if start == -1:
        return None
    end = html.find(">", index)
    if end == -1:
        return None
    return html[start : end + 1]


def _tag_name(tag_html: str | None) -> str:
    if not tag_html:
        return ""
    match = re.match(r"<([a-zA-Z0-9]+)", tag_html)
    return match.group(1).lower() if match else ""


def _suggest_selectors(tag_html: str, *, section_hint: str = "") -> list[str]:
    selectors: list[str] = []

    id_match = re.search(r'\bid=["\']([^"\']+)["\']', tag_html)
    if id_match:
        selectors.append(f"#{id_match.group(1)}")

    classes = re.findall(r'\bclass=["\']([^"\']+)["\']', tag_html)
    class_list = classes[0].split() if classes else []
    for cls in class_list:
        if cls and not cls.startswith("js-"):
            selectors.append(f".{cls}")

    tag = _tag_name(tag_html)
    if tag and class_list:
        main_class = class_list[0]
        selectors.append(f"{tag}.{main_class}")

    if section_hint and class_list:
        selectors.insert(0, f".{section_hint} .{class_list[0]}")

    deduped: list[str] = []
    for sel in selectors:
        if sel not in deduped:
            deduped.append(sel)
    return deduped[:6]


def _section_context(html: str, index: int) -> str:
    before = html[max(0, index - 2500) : index]
    for match in re.finditer(r'<section\b[^>]*\bclass=["\']([^"\']+)["\']', before):
        classes = match.group(1).split()
        for cls in classes:
            if cls.endswith("campaign") or "campaign" in cls:
                return cls
    for match in re.finditer(r'\bclass=["\']([^"\']*campaign[^"\']*)["\']', before):
        for cls in match.group(1).split():
            if "campaign" in cls:
                return cls
    return ""


def _score_match(term: str, tag_html: str, snippet: str, section_hint: str) -> int:
    score = 0
    tag = _tag_name(tag_html)
    if tag in VISIBLE_TAGS:
        score += 10
    if tag == "a" and "詳細" in term:
        score += 20
    if section_hint:
        score += 15
    if "other-campaign" in snippet or "other-campaign" in (tag_html or ""):
        score += 25
    if "campaign-detail" in snippet and "詳細はこちら" in term:
        score -= 10
    if len(term) >= 4 and term in snippet:
        score += 5
    if "<script" in (tag_html or "").lower():
        score -= 100
    return score


def find_dom_matches(html: str, terms: list[str]) -> list[dict]:
    """Find requirement terms in DOM and suggest selectors."""
    content_html = _strip_non_content(html)
    matches: list[dict] = []
    seen: set[str] = set()

    for term in terms:
        if len(term) < 2:
            continue
        for found in re.finditer(re.escape(term), content_html, flags=re.IGNORECASE):
            key = f"{term}:{found.start()}"
            if key in seen:
                continue
            seen.add(key)

            tag_open = _tag_opening_at(content_html, found.start())
            if tag_open and _tag_name(tag_open) not in VISIBLE_TAGS and "<script" in tag_open.lower():
                continue

            start = max(0, found.start() - 160)
            end = min(len(content_html), found.end() + 160)
            snippet = _compact_html(content_html[start:end])
            section_hint = _section_context(content_html, found.start())
            selectors = _suggest_selectors(tag_open or "", section_hint=section_hint)
            score = _score_match(term, tag_open or "", snippet, section_hint)

            matches.append(
                {
                    "term": term,
                    "snippet": snippet,
                    "selectors": selectors,
                    "tag": tag_open or "",
                    "section": section_hint,
                    "score": score,
                }
            )

    matches.sort(key=lambda item: item["score"], reverse=True)

    per_term: dict[str, int] = {}
    trimmed: list[dict] = []
    for match in matches:
        count = per_term.get(match["term"], 0)
        if count >= 2:
            continue
        per_term[match["term"]] = count + 1
        trimmed.append(match)
    return trimmed[:15]


def build_element_map_md(
    requirement_text: str,
    dom_html: str,
    *,
    target_url: str = "",
) -> str:
    requirement_only = parse_requirement_section(requirement_text)
    terms = extract_search_terms(requirement_only)
    matches = find_dom_matches(dom_html, terms)

    lines = [
        "# Element map (Excel text × DOM)",
        "",
        "Dùng file này để xác định đúng element từ text Excel + DOM trước khi sinh code.",
        "",
    ]
    if target_url:
        lines.extend([f"Target URL: `{target_url}`", ""])

    lines.extend(["## Search terms (chỉ từ yêu cầu Excel)", ""])
    if terms:
        for term in terms:
            lines.append(f"- `{term}`")
    else:
        lines.append("- (không trích được term)")

    top = matches[0] if matches else None
    if top and top["score"] >= 20:
        lines.extend(
            [
                "",
                "## Đề xuất element (tự động — cần xác nhận trong dom.html)",
                "",
                f"- Term khớp: `{top['term']}`",
            ]
        )
        if top["selectors"]:
            lines.append(f"- Selector: `{top['selectors'][0]}`")
        if top["section"]:
            lines.append(f"- Section: `.{top['section']}`")
        lines.append(f"- Snippet: `{top['snippet'][:280]}`")
        lines.append("")

    lines.extend(["## Khớp trong DOM (xếp theo độ tin cậy)", ""])
    if not matches:
        lines.append("Không tìm thấy text khớp. Hãy tìm thủ công trong `dom.html`.")
    else:
        for index, match in enumerate(matches, start=1):
            lines.append(f"### Match {index}: `{match['term']}` (score {match['score']})")
            if match["selectors"]:
                lines.append(f"- Selector gợi ý: `{', '.join(match['selectors'])}`")
            if match["section"]:
                lines.append(f"- Section gần nhất: `.{match['section']}`")
            if match["tag"]:
                lines.append(f"- Tag: `{_compact_html(match['tag'])[:200]}`")
            lines.append(f"- Snippet: `{match['snippet'][:350]}`")
            lines.append("")

    lines.extend(
        [
            "## Quy trình bắt buộc cho Cursor",
            "",
            "1. **Đọc đề xuất + match list** — chọn element có text/selector khớp yêu cầu.",
            "2. **Đọc `dom.html`** — xác nhận cấu trúc HTML quanh element đó.",
            "3. **Chỉ sửa element đã xác định** — ghi rõ selector trong code.",
            "4. Sinh `variation.js` / `variation.css`.",
            "",
        ]
    )
    return "\n".join(lines)
