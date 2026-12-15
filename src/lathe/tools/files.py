from pathlib import Path

from pydantic_ai import Agent, DeferredToolRequests, ModelRetry, RunContext

from lathe.agent.deps import AgentDeps


def register_tools(agent: Agent[AgentDeps, str | DeferredToolRequests]):

    @agent.tool
    def read_cwd(ctx: RunContext[AgentDeps]) -> str:
        """Get the player's name."""
        return str(ctx.deps.cwd)

    @agent.tool
    def read_file(ctx: RunContext[AgentDeps], path: Path) -> str:
        """Read a text file and return its contents.

        Args:
            path: Path to the file, relative to the project's working directory.
        """
        full_path = ctx.deps.cwd / path

        if not full_path.is_file():
            raise ModelRetry(f"File not found: {path}")

        with full_path.open(encoding="utf-8") as f:
            return f.read()
