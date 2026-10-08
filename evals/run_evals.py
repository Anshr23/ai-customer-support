import asyncio
from dataclasses import dataclass

from pydantic_ai.exceptions import FallbackExceptionGroup, ModelRateLimitError, ModelUnavailableError
from pydantic_evals import Case, Dataset
from pydantic_evals.evaluators import Evaluator, EvaluatorContext

from app.ai.decide import adecide
from app.ai.schemas import Decision
from evals.golden_emails import GOLDEN_EMAILS


@dataclass
class SectionMatches(Evaluator):
    def evaluate(self, ctx: EvaluatorContext) -> bool:
        return ctx.output.section == ctx.expected_output["section"]


@dataclass
class ActionMatches(Evaluator):
    def evaluate(self, ctx: EvaluatorContext) -> bool:
        return ctx.output.action == ctx.expected_output["action"]


async def run_pipeline(email: str) -> Decision:
    for attempt in range(4):
        try:
            return await adecide(email)
        except (ModelRateLimitError, FallbackExceptionGroup) as err:
            if attempt == 3:
                raise
            if isinstance(err, FallbackExceptionGroup):
                sub_types = (ModelRateLimitError, ModelUnavailableError)
                if not all(isinstance(e, sub_types) for e in err.exceptions):
                    raise
                is_rate_limit = any(isinstance(e, ModelRateLimitError) for e in err.exceptions)
                await asyncio.sleep(45 if is_rate_limit else 5 * (attempt + 1))
            else:
                await asyncio.sleep(45)
        except ModelUnavailableError:
            if attempt == 3:
                raise
            await asyncio.sleep(5 * (attempt + 1))
    raise RuntimeError("Unreachable")


dataset = Dataset(
    name="golden-emails",
    cases=[
        Case(
            name=case["name"],
            inputs=case["email"],
            expected_output={"section": case["section"], "action": case["action"]},
        )
        for case in GOLDEN_EMAILS
    ],
    evaluators=[SectionMatches(), ActionMatches()],
)

if __name__ == "__main__":
    report = dataset.evaluate_sync(run_pipeline, max_concurrency=1)
    report.print(include_input=False, include_output=True, include_durations=False)
    