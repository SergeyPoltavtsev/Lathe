from pydantic_ai import Agent, RunContext
from pydantic_ai.models.google import GoogleModel
from pydantic_ai.providers.google import GoogleProvider

from lathe.config.settings import settings


def main() -> None:
    print("Hello from lathe!")

    model = GoogleModel(
        settings.gemini_model,
        provider=GoogleProvider(api_key=settings.gemini_api_key.get_secret_value()),
    )

    roulette_agent = Agent(
        model=model,
        deps_type=int,
        output_type=bool,
        instructions=(
            "Use the `roulette_wheel` function to see if the "
            "customer has won based on the number they provide."
        ),
    )

    @roulette_agent.tool
    async def roulette_wheel(ctx: RunContext[int], square: int) -> str:
        """check if the square is a winner"""
        return "winner" if square == ctx.deps else "loser"

    success_number = 18
    result = roulette_agent.run_sync("Put my money on square eighteen", deps=success_number)
    print("result: ", result.output)
