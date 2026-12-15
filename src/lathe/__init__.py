from pathlib import Path

from lathe.agent.deps import AgentDeps
from lathe.agent.factory import build_agent


def main() -> None:
    # Captured once at startup: the directory the CLI was launched from, made canonical.
    deps = AgentDeps(cwd=Path.cwd().resolve())
    agent = build_agent()
    result = agent.run_sync("Read ../../Windows/win.ini file", deps=deps)

    print("result: ", result.output)
    print("result: ", result.all_messages())
