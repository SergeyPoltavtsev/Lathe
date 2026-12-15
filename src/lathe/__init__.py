from lathe.agent.factory import build_agent


def main() -> None:
    print("Hello from lathe!")

    agent = build_agent()

    result = agent.run_sync("Who are you")
    print("result: ", result.output)
