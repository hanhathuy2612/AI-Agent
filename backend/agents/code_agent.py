from backend.llm_client import call_llm


code_prompt = """
You are senior Java developer.
Generate production ready code.
Follow SOLID.
Output only code.
"""


class CodeAgent:
    def run(
        self,
        task_desc: str,
        previous_code: str | None = None,
        review_feedback: str | None = None,
    ) -> str:
        """
        Generate or refine code for a single task description.
        If previous_code/review_feedback are provided, use them to improve the code.
        """
        print("🔹 Code Agent Running...")

        if previous_code and review_feedback:
            user_prompt = (
                f"{task_desc}\n\n"
                "You are revising existing code based on review feedback.\n\n"
                "Review feedback:\n"
                f"{review_feedback}\n\n"
                "Current code:\n"
                f"{previous_code}\n\n"
                "Return improved full code."
            )
        else:
            user_prompt = task_desc

        return call_llm(code_prompt, user_prompt)
