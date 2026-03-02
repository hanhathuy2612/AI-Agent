from backend.llm_client import call_llm
from backend.json_utils import extract_json


planner_prompt = """
You are a software architect.

Break the user request into atomic tasks.

You MUST follow these rules strictly:
- Return ONLY a single JSON object, nothing else.
- ABSOLUTELY NO markdown, NO ``` fences, NO comments.
- NO text before or after the JSON.
- All keys and string values MUST use double quotes ".
- Booleans MUST be true or false (lowercase).

Required JSON format (schema, not example):
{
  "tasks": [
    {
      "type": "code",
      "desc": "very concrete coding task description"
    },
    {
      "type": "review",
      "desc": "what should be reviewed or checked"
    }
  ]
}
"""


class PlannerAgent:
    def run(self, user_input: str) -> list[dict]:
        """Return list of task dicts from user input."""
        print("🔹 Planner Agent Running...")
        plan = call_llm(planner_prompt, user_input)
        print(plan)

        data = extract_json(plan)

        if isinstance(data, dict) and "tasks" in data:
            tasks = data["tasks"]
            if isinstance(tasks, list) and all(isinstance(t, dict) for t in tasks):
                return tasks

        print("⚠️ Failed to parse planner JSON, falling back to single code task.")
        return [{"type": "code", "desc": user_input}]
