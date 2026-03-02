from backend.llm_client import call_llm, call_llm_stream
from backend.json_utils import safe_str


critic_prompt = """
You evaluate outputs from other agents (code and reviews).

GOAL:
- Produce the single best final version of the codebase or module.

GUIDELINES:
- Prefer clarity, maintainability, and correctness.
- Follow clean code and SOLID principles.
- Keep the output as pure code if possible.
"""


class CriticAgent:
    def _build_prompt(self, artifacts: list) -> str:
        return "\n\n".join(safe_str(a) for a in artifacts)

    def persist_final(self, final: str) -> None:
        with open("generated_output.txt", "w", encoding="utf-8") as f:
            f.write(final)

    def run(self, artifacts: list) -> str:
        """Aggregate all artifacts and produce final result (non-streaming)."""
        print(
            f"🔹 Critic Agent Running... ({len(artifacts)} artifacts, "
            f"{sum(len(safe_str(a)) for a in artifacts)} chars total)"
        )
        joined = self._build_prompt(artifacts)
        final = call_llm(critic_prompt, joined)
        print(f"🔹 Critic Agent Done. Output length: {len(final)} chars")

        self.persist_final(final)
        return final

    def run_stream(self, artifacts: list):
        """Stream tokens from the LLM for the critic step."""
        print(
            f"🔹 Critic Agent Streaming... ({len(artifacts)} artifacts, "
            f"{sum(len(safe_str(a)) for a in artifacts)} chars total)"
        )
        joined = self._build_prompt(artifacts)
        for chunk in call_llm_stream(critic_prompt, joined):
            if chunk:
                yield chunk
