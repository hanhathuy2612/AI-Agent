from typing import TypedDict

from backend.llm_client import call_llm
from backend.json_utils import extract_json


class ReviewResult(TypedDict):
    approved: bool
    feedback: str
    improved_code: str


review_prompt = """
You are strict senior code reviewer.

Focus:
- clean code
- performance
- security

You will be given source code.

TASK:
- Analyze the code.
- Decide whether it is production ready.
- If NOT ready, provide improved version of the FULL code.

You MUST follow these output rules strictly:
- Return ONLY a single JSON object, nothing else.
- ABSOLUTELY NO markdown, NO ``` fences, NO comments.
- NO text before or after the JSON.
- All keys and string values MUST use double quotes ".
- Booleans MUST be true or false (lowercase).

Required JSON format (schema, not example):
{
  "approved": true,
  "feedback": "short bullet point feedback here",
  "improved_code": "full improved code here (if approved is false, otherwise can equal input)"
}
"""


class ReviewAgent:
    def run(self, code: str) -> ReviewResult:
        """Review given code and return structured result."""
        print("🔹 Review Agent Running...")
        raw = call_llm(review_prompt, code)
        print(raw)

        data = extract_json(raw)

        if not isinstance(data, dict):
            print("⚠️ Failed to parse review JSON, using raw text as feedback.")
            return ReviewResult(
                approved=False,
                feedback=raw,
                improved_code=code,
            )

        approved = bool(data.get("approved", False))
        feedback = str(data.get("feedback", ""))
        improved_code = str(data.get("improved_code", "") or "")

        return ReviewResult(
            approved=approved,
            feedback=feedback,
            improved_code=improved_code.strip() if improved_code.strip() else code,
        )
