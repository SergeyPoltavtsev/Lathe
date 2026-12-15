import asyncio
from pathlib import Path

from pydantic_ai import (
    CallToolsNode,
    ModelRequestNode,
    TextPart,
    ToolCallPart,
    ToolReturnPart,
    UserPromptNode,
    UserPromptPart,
)
from pydantic_ai.messages import ModelRequestPart, ModelResponsePart
from pydantic_graph import End

from lathe.agent.deps import AgentDeps
from lathe.agent.factory import build_agent


def main() -> None:
    asyncio.run(main=run_iteratively("Read src"))


async def run_iteratively(prompt: str) -> None:
    # Captured once at startup: the directory the CLI was launched from, made canonical.
    deps = AgentDeps(cwd=Path.cwd().resolve())
    agent = build_agent()

    async with agent.iter(prompt, deps=deps) as run:
        # We drive the graph ourselves: each node is inspected BEFORE it runs, and the line before
        # `run.next(node)` is the boundary where the harness can stop or change course.
        node = run.next_node

        while not isinstance(node, End):
            match node:
                case UserPromptNode():
                    print(f"-> user prompt: {node.user_prompt}")
                case ModelRequestNode():
                    for part in node.request.parts:
                        print(f"-> request:  {_describe_request_part(part)}")
                case CallToolsNode():
                    for part in node.model_response.parts:
                        print(f"<- response: {_describe_response_part(part)}")

            # Runs the node (model call or tool execution) and returns the one that follows it.
            node = await run.next(node)

        # The loop only exits on End, which carries the final output.
        if isinstance(node, End):
            print(f"OK end: {node.data.output}")

        print(f"  model requests: {run.usage.requests}")


def _describe_request_part(part: ModelRequestPart) -> str:
    match part:
        case UserPromptPart():
            return "UserPromptPart"
        # A ModelRetry comes back as a ToolReturnPart with outcome="retried", carrying your message.
        case ToolReturnPart(tool_name=name, outcome="retried", content=content):
            return f"ToolReturnPart {name} [retried]: {content}"
        case ToolReturnPart(tool_name=name, outcome=outcome, content=content):
            return f"ToolReturnPart {name} [{outcome}] ({len(str(content).splitlines())} lines)"
        case _:
            return type(part).__name__


def _describe_response_part(part: ModelResponsePart) -> str:
    match part:
        case ToolCallPart(tool_name=name, args=args):
            return f"tool call {name}({args})"
        case TextPart(content=content):
            return f"text {content!r}"
        case _:
            return type(part).__name__
