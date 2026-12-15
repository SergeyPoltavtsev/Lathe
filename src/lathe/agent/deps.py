"""The harness state Pydantic AI injects into every tool and instructions function as ``ctx.deps``."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class AgentDeps:
    """Per-run harness state, built once at startup and passed to ``agent.run(deps=...)``."""

    # The resolved directory Lathe was launched from: anchors relative paths and bounds file access.
    cwd: Path
