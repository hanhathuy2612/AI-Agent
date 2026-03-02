from backend.agents.planner_agent import PlannerAgent
from backend.agents.code_agent import CodeAgent
from backend.agents.review_agent import ReviewAgent
from backend.agents.critic_agent import CriticAgent


MAX_REVIEW_ROUNDS = 3


def run_agent(user_input: str) -> str:
    planner = PlannerAgent()
    coder = CodeAgent()
    reviewer = ReviewAgent()
    critic = CriticAgent()

    tasks = planner.run(user_input)
    artifacts: list[str] = []

    for task in tasks:
        task_type = task.get("type")
        desc = task.get("desc", "")

        if task_type == "code":
            code = coder.run(desc)

            for round_num in range(MAX_REVIEW_ROUNDS):
                review_result = reviewer.run(code)
                artifacts.append(review_result["feedback"])

                if review_result["approved"]:
                    break

                if review_result["improved_code"]:
                    code = review_result["improved_code"]
                else:
                    code = coder.run(
                        desc,
                        previous_code=code,
                        review_feedback=review_result["feedback"],
                    )

            artifacts.append(code)

        elif task_type == "review":
            if not artifacts:
                continue
            review_result = reviewer.run(artifacts[-1])
            artifacts.append(review_result["feedback"])

    final = critic.run(artifacts)
    return final


if __name__ == "__main__":
    user_request = "Build a Spring Boot REST API for User entity"
    output = run_agent(user_request)
    print("\n🔥 FINAL OUTPUT:\n")
    print(output)

