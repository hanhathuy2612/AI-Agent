import json
import re
from dataclasses import dataclass, field
from typing import List, Literal, Optional, TypedDict, Dict, Any

from .llm_client import call_llm


# ==== Data models (Input) ====


CenterType = Literal["kids"]

CompetitionLevel = Literal["low", "medium", "high"]

MainGoal = Literal["new_enrollments", "fill_existing_classes", "retention_upsell"]

FrequencyLevel = Literal["low", "high"]


@dataclass
class KidsCenterProfile:
    center_type: CenterType = "kids"
    sub_niche: Literal["kindergarten", "primary", "teen"] = "primary"
    location: str = ""
    competition_level: CompetitionLevel = "medium"
    main_goal: MainGoal = "new_enrollments"
    current_classes: int = 1
    avg_students_per_class: int = 10
    usp: Optional[str] = None
    pricing_level: Literal["low", "medium", "high"] = "medium"
    brand_stage: Literal["new", "growing", "established"] = "growing"
    tone: Literal["friendly", "parent_focus", "teacher_voice"] = "parent_focus"


# ==== Data models (Output structure we ask LLM to follow) ====


class StrategyPillarOption(TypedDict):
    name: str
    description: str
    angles: List[str]


class StrategyOption(TypedDict):
    id: str
    name: str
    main_goal: str
    core_message: str
    target_parent: str
    pillars: List[StrategyPillarOption]


class CalendarDayEntry(TypedDict):
    day: int
    content_type: str
    pillar: str
    objective: str
    idea: str


class CalendarOption(TypedDict):
    id: str
    label: str
    frequency_level: FrequencyLevel
    posts_per_week: int
    days: List[CalendarDayEntry]


class PostTemplateOption(TypedDict):
    id: str
    version_label: str
    hook: str
    main_points: List[str]
    cta: str
    visual_idea: str
    hashtags: List[str]


class KidsContentPlan(TypedDict):
    profile: Dict[str, Any]
    strategies: List[StrategyOption]
    calendars: List[CalendarOption]


# ==== Service implementation ====


SYSTEM_PROMPT = """
You are a senior marketing strategist specialized in content marketing for small English centers for kids in Vietnam.
You ALWAYS respond in concise Vietnamese suitable for center owners and parents.

Your job is to design:
- Multiple strategy options
- Multiple 30-day content calendar options
- Multiple post template options for each content slot

You MUST output strictly valid JSON matching the schema that will be given.
Do NOT include explanations, markdown, or any text outside JSON.
""".strip()


class KidsContentStrategyService:
    """
    High-level service that:
    - Builds structured prompts for Kids centers
    - Asks the LLM to output JSON following our schema
    - Returns parsed Python structures
    """

    def __init__(self) -> None:
        pass

    def generate_full_plan(
        self,
        profile: KidsCenterProfile,
        num_strategy_options: int = 3,
        num_calendar_options: int = 2,
        low_freq_posts_per_week: int = 3,
        high_freq_posts_per_week: int = 5,
    ) -> KidsContentPlan:
        """
        Generate:
        - 2–3 strategy options
        - At least 2 calendar options (low vs high frequency)

        Post template options are generated on-demand per calendar row via
        `generate_post_templates_for_slot`.
        """
        user_prompt = self._build_plan_prompt(
            profile=profile,
            num_strategy_options=num_strategy_options,
            num_calendar_options=num_calendar_options,
            low_freq_posts_per_week=low_freq_posts_per_week,
            high_freq_posts_per_week=high_freq_posts_per_week,
        )

        raw = call_llm(SYSTEM_PROMPT, user_prompt)
        data = self._safe_parse_json(raw)

        # Best-effort typing; if the LLM respects the schema this will be correct.
        return data  # type: ignore[return-value]

    def generate_post_templates_for_slot(
        self,
        profile: KidsCenterProfile,
        day_entry: CalendarDayEntry,
        num_versions: int = 3,
    ) -> List[PostTemplateOption]:
        """
        Generate 2–3 versions for a single calendar slot.

        The model only returns frameworks (hook, bullet points, CTA, visual idea),
        not full posts.
        """
        user_prompt = self._build_post_templates_prompt(
            profile=profile,
            day_entry=day_entry,
            num_versions=num_versions,
        )
        raw = call_llm(SYSTEM_PROMPT, user_prompt)
        data = self._safe_parse_json(raw)
        return data.get("post_templates", [])  # type: ignore[return-value]

    # ==== Prompt builders ====

    def _build_plan_prompt(
        self,
        profile: KidsCenterProfile,
        num_strategy_options: int,
        num_calendar_options: int,
        low_freq_posts_per_week: int,
        high_freq_posts_per_week: int,
    ) -> str:
        profile_dict = profile.__dict__.copy()

        return f"""
Bạn đang tư vấn cho một trung tâm tiếng Anh Kids nhỏ tại Việt Nam.

Thông tin trung tâm (profile):
{json_dumps_compact(profile_dict)}

Yêu cầu:
1) Đề xuất EXACTLY {num_strategy_options} chiến lược nội dung (strategies) khác nhau.
   Mỗi strategy có:
   - id (string ngắn, không dấu, ví dụ: "s1", "s2")
   - name: tên chiến lược rõ ràng
   - main_goal: mô tả cụ thể mục tiêu (theo ngôn ngữ business, không chỉ lặp lại enum)
   - core_message: thông điệp chính xuyên suốt
   - target_parent: MỘT CHUỖI string mô tả phụ huynh trọng tâm (ví dụ: "Phụ huynh thu nhập trung bình, lo con chậm tiếng Anh, kỳ vọng con giao tiếp được sau 6 tháng") — KHÔNG được trả về object/dict
   - pillars: 3–5 trụ cột nội dung, mỗi trụ cột có:
       - name
       - description
       - angles: 2–3 góc triển khai khác nhau cho trụ cột đó

2) Thiết kế EXACTLY {num_calendar_options} lịch nội dung 30 ngày (calendars) dựa trên các strategy ở trên:
   - Ít nhất 1 lịch tần suất THẤP (3 bài/tuần) và 1 lịch tần suất CAO (5–6 bài/tuần).
   - Mỗi calendar có:
       - id (string, ví dụ: "cal_low", "cal_high")
       - label: mô tả ngắn
       - frequency_level: "low" hoặc "high"
       - posts_per_week: số bài/tuần (ví dụ: {low_freq_posts_per_week} hoặc {high_freq_posts_per_week})
       - days: danh sách 30 phần tử, mỗi phần tử:
           - day: số ngày (1–30)
           - content_type: loại bài (giáo dục / social proof / ưu đãi / storytelling / behind_the_scenes / Q&A ...)
           - pillar: tên trụ cột tương ứng
           - objective: mục tiêu cụ thể của bài (ví dụ: "tăng niềm tin phụ huynh mới", "chốt ưu đãi early-bird", ...)
           - idea: gợi ý nội dung súc tích (1–2 câu) để team content phát triển thêm

Bạn PHẢI trả về JSON với đúng schema sau, không giải thích thêm:
{{
  "profile": {{ ... copy từ profile ... }},
  "strategies": [ StrategyOption, ... ],
  "calendars": [ CalendarOption, ... ]
}}
""".strip()

    def _build_post_templates_prompt(
        self,
        profile: KidsCenterProfile,
        day_entry: CalendarDayEntry,
        num_versions: int,
    ) -> str:
        profile_dict = profile.__dict__.copy()

        return f"""
Bạn đang hỗ trợ viết KHUNG NỘI DUNG (không phải full bài) cho một bài đăng Facebook của trung tâm tiếng Anh Kids.

Thông tin trung tâm:
{json_dumps_compact(profile_dict)}

Thông tin slot trong lịch nội dung:
{json_dumps_compact(day_entry)}

Yêu cầu:
- Tạo EXACTLY {num_versions} phiên bản khung bài (post_templates).
- Mỗi phiên bản chỉ gồm:
    - id: string ngắn, ví dụ "v1", "v2"
    - version_label: mô tả nhanh kiểu góc tiếp cận, ví dụ "Nhấn mạnh câu chuyện tiến bộ của bé"
    - hook: 1–2 câu mở đầu, đánh trúng insight phụ huynh (tiếng Việt, không quá hoa mỹ)
    - main_points: 3–5 bullet chính (dạng câu ngắn) triển khai nội dung
    - cta: lời kêu gọi hành động rõ ràng, cụ thể (inbox, gọi điện, đăng ký form,...)
    - visual_idea: gợi ý ảnh/video minh hoạ dễ làm
    - hashtags: 3–7 hashtag phù hợp (viết không dấu)

Lưu ý:
- KHÔNG viết full bài.
- Mọi text đều bằng tiếng Việt, xưng hô thân thiện với phụ huynh.

Trả về đúng JSON với schema:
{{
  "post_templates": [ PostTemplateOption, ... ]
}}
""".strip()

    # ==== Helpers ====

    def _safe_parse_json(self, raw: str) -> Dict[str, Any]:
        """
        Best-effort JSON parsing for LLM responses.

        Handles:
        1. Raw JSON
        2. Markdown-fenced blocks (```json ... ``` or ``` ... ```)
        3. JSON object embedded in surrounding text (balanced-brace extraction)

        Raises ValueError with a helpful preview if all attempts fail.
        """
        text = raw.strip()
        last_error: Optional[Exception] = None

        # 1. Direct parse
        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            last_error = e

        # 2. Extract from markdown code fence (LLM thường wrap JSON như vậy)
        fenced = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
        if fenced:
            candidate = fenced.group(1).strip()
            try:
                return json.loads(candidate)
            except json.JSONDecodeError as e:
                last_error = e

        # 3. Balanced-brace extraction: tìm object { ... } đầu tiên
        # Dùng depth counter thay vì regex để xử lý nested JSON đúng
        obj_slice = _extract_first_json_object(text)
        if obj_slice:
            try:
                return json.loads(obj_slice)
            except json.JSONDecodeError as e:
                last_error = e

        # 4. Fallback: regex greedy (cho trường hợp brace counter fail)
        greedy = re.search(r"(\{[\s\S]*\})", text)
        if greedy:
            try:
                return json.loads(greedy.group(1))
            except json.JSONDecodeError as e:
                last_error = e

        preview = text[:500].replace("\n", "\\n")
        err_msg = str(last_error) if last_error else "Unknown"
        raise ValueError(
            f"Failed to parse JSON from LLM response. "
            f"Last error: {err_msg}. Preview: {preview!r}"
        )


def _extract_first_json_object(text: str) -> Optional[str]:
    """
    Extract the first complete JSON object {...} using balanced-brace counting.
    Returns None if no valid object found.
    """
    start = text.find("{")
    if start == -1:
        return None
    depth = 0
    for i, c in enumerate(text[start:], start=start):
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return text[start : i + 1]
    return None


def json_dumps_compact(obj: Any) -> str:
    """Small helper to serialize dicts nicely in prompts."""
    return json.dumps(obj, ensure_ascii=False, indent=2)
