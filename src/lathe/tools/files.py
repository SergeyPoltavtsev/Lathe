import glob
from pathlib import Path

from pydantic_ai import Agent, DeferredToolRequests, ModelRetry, RunContext

from lathe.agent.deps import AgentDeps

# Every tool result is re-sent on each later request in the run, so keep listings small.
# Paths are bounded in length, so a line cap also bounds the size (~100 chars x 100 lines).
MAX_GLOB_RESULTS = 100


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
                f"{path} is a directory, not a file. Use glob_files to list its contents."
            )

        if not full_path.is_file():
            raise ModelRetry(f"File not found: {path}")

        with full_path.open(encoding="utf-8") as f:
            return f.read()

    @agent.tool
    def glob_files(ctx: RunContext[AgentDeps], pattern: str) -> str:
        """Return a possibly empty list of path names that match pathname, which must be a string containing a path specification

        Args:
            pattern: Path to the file, relative to the project's working directory.
        """
        cwd = ctx.deps.cwd

        # root_dir only sets where the search starts: an anchored pattern ("C:/x", "/x")
        # ignores it and ".." walks out of it, so refuse both before searching.
        pattern_path = Path(pattern)
        if pattern_path.anchor or ".." in pattern_path.parts:
            raise ModelRetry(
                f"Pattern escapes the working directory: {pattern}. "
                "Use a relative pattern without '..'."
            )

        # A symlink inside cwd can still point outside it: check where each match really is.
        matches = sorted(
            Path(match).as_posix()
            for match in glob.glob(pattern, root_dir=cwd, recursive=True)
            if (cwd / match).resolve().is_relative_to(cwd)
        )
        if not matches:
            return f"No files match {pattern!r}."

        if len(matches) > MAX_GLOB_RESULTS:
            # Note goes first so the model can't miss that the list is incomplete.
            note = (
                f"Showing the first {MAX_GLOB_RESULTS} of {len(matches)} matches (sorted by name). "
                "Use a narrower pattern, e.g. a subdirectory or a file extension."
            )
            return "\n".join([note, *matches[:MAX_GLOB_RESULTS]])

        return "\n".join(matches)
