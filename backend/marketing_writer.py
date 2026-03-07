"""
Marketing Writer: generates full Facebook post drafts from a calendar slot
(or from an optional post template). Uses LLM to write complete Vietnamese copy.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional

from .kids_content_strategy import (
    CalendarDayEntry,
    KidsCenterProfile,
    _extract_first_json_object,
)
from .llm_client import call_llm


SYSTEM_PROMPT = """
You are a skilled Vietnamese copywriter for Facebook posts targeting parents of kids
learning English at small centers. You write friendly, clear, conversion-focused posts.
You MUST respond with valid JSON only. No markdown, no explanation outside the JSON.
""".strip()


def _safe_parse_json(raw: str) -> Dict[str, Any]:
    """Parse JSON from LLM response; handles fenced blocks and embedded object."""
    text = raw.strip()
    last_error: Optional[Exception] = None

    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        last_error = e

    fenced = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
    if fenced:
        try:
            return json.loads(fenced.group(1).strip())
        except json.JSONDecodeError as e:
            last_error = e

    obj_slice = _extract_first_json_object(text)
    if obj_slice:
        try:
            return json.loads(obj_slice)
        except json.JSONDecodeError as e:
            last_error = e

    greedy = re.search(r"(\{[\s\S]*\})", text)
    if greedy:
        try:
            return json.loads(greedy.group(1))
        except json.JSONDecodeError as e:
            last_error = e

    preview = text[:500].replace("\n", "\\n")
    raise ValueError(
        f"Failed to parse JSON from LLM response. Last error: {last_error}. Preview: {preview!r}"
    )


def _build_draft_prompt(
    profile: KidsCenterProfile,
    day_entry: CalendarDayEntry,
    template: Optional[Dict[str, Any]],
    num_versions: int,
) -> str:
    profile_dict = {k: v for k, v in profile.__dict__.items() if v is not None}
    if template:
        return f"""
Viết {num_versions} phiên bản BÀI FACEBOOK HOÀN CHỈNH (full text) cho trung tâm tiếng Anh Kids, dựa trên khung sau.

Thông tin trung tâm: {json.dumps(profile_dict, ensure_ascii=False)}

Khung bài (hook, ý chính, CTA):
- Hook: {template.get('hook', '')}
- Các ý chính: {template.get('main_points', [])}
- CTA: {template.get('cta', '')}
- Gợi ý visual: {template.get('visual_idea', '')}

Yêu cầu:
- Mỗi phiên bản là MỘT bài Facebook hoàn chỉnh, có thể copy-paste đăng ngay.
- Ngôn ngữ: tiếng Việt, thân thiện với phụ huynh.
- Cấu trúc: mở đầu hấp dẫn (hook) → nội dung chính → CTA rõ ràng. Hashtags đặt cuối hoặc trong trường hashtags.
- Độ dài: khoảng 100–250 từ / bài.

Trả về đúng JSON:
{{ "drafts": [
  {{ "version_label": "mô tả ngắn phiên bản", "body": "toàn bộ nội dung bài (có xuống dòng nếu cần)", "hashtags": ["tag1", "tag2", ...] }},
  ...
] }}
""".strip()
    return f"""
Viết {num_versions} phiên bản BÀI FACEBOOK HOÀN CHỈNH cho trung tâm tiếng Anh Kids, dựa trên slot lịch nội dung sau.

Thông tin trung tâm: {json.dumps(profile_dict, ensure_ascii=False)}

Slot trong lịch:
- Ngày: {day_entry.get('day')}
- Loại bài: {day_entry.get('content_type')}
- Pillar: {day_entry.get('pillar')}
- Mục tiêu: {day_entry.get('objective')}
- Gợi ý nội dung: {day_entry.get('idea')}

Yêu cầu:
- Mỗi phiên bản là MỘT bài Facebook hoàn chỉnh (full text), có thể copy-paste đăng.
- Tiếng Việt, thân thiện phụ huynh. Có hook, nội dung chính, CTA, hashtags cuối.
- Độ dài: khoảng 100–250 từ / bài.

Trả về đúng JSON:
{{ "drafts": [
  {{ "version_label": "mô tả ngắn", "body": "nội dung bài đầy đủ", "hashtags": ["tag1", "tag2", ...] }},
  ...
] }}
""".strip()


def write_drafts(
    profile: KidsCenterProfile,
    day_entry: CalendarDayEntry,
    template: Optional[Dict[str, Any]] = None,
    num_versions: int = 2,
) -> List[Dict[str, Any]]:
    """
    Generate 1–3 full Facebook post drafts. Each draft has version_label, body, hashtags.
    """
    user_prompt = _build_draft_prompt(
        profile=profile,
        day_entry=day_entry,
        template=template,
        num_versions=num_versions,
    )
    raw = call_llm(SYSTEM_PROMPT, user_prompt)
    data = _safe_parse_json(raw)
    drafts = data.get("drafts") or []
    if not isinstance(drafts, list):
        drafts = []
    # Normalize: ensure version_label, body, hashtags
    out: List[Dict[str, Any]] = []
    for i, d in enumerate(drafts[:num_versions]):
        if not isinstance(d, dict):
            continue
        out.append(
            {
                "version_label": d.get("version_label") or f"Phiên bản {i + 1}",
                "body": d.get("body") or "",
                "hashtags": (
                    d.get("hashtags") if isinstance(d.get("hashtags"), list) else []
                ),
            }
        )
    return out
