from pathlib import Path

from pydantic_ai import Agent, DeferredToolRequests, ModelRetry, RunContext

from lathe.agent.deps import AgentDeps


def _resolve_in_cwd(cwd: Path, path: Path | str) -> Path:
    """Resolve a model-supplied path against ``cwd`` and refuse anything that lands outside it.

    ``cwd`` must already be resolved. Resolving the joined path collapses ``..``, follows
    symlinks, and lets an absolute ``path`` replace ``cwd`` — so the containment check below
    sees where the file really is. Callers must use the returned path, not the original.
    """
    resolved = (cwd / path).resolve()
    if not resolved.is_relative_to(cwd):
        raise ModelRetry(
            f"Path is outside the working directory: {path}. "
            "Use a path relative to the working directory."
        )
    return resolved


def register_tools(agent: Agent[AgentDeps, str | DeferredToolRequests]):

    @agent.tool
    def read_file(ctx: RunContext[AgentDeps], path: Path) -> str:
        """Read a text file and return its contents.

        Args:
            path: Path to the file, relative to the project's working directory.
        """
        full_path = _resolve_in_cwd(ctx.deps.cwd, path)

        if full_path.is_dir():
            raise ModelRetry(
                f"{path} is a directory, not a file. Pass the path of a file inside it."
            )
        if not full_path.is_file():
            raise ModelRetry(f"File not found: {path}")

        with full_path.open(encoding="utf-8") as f:
            return f.read()
