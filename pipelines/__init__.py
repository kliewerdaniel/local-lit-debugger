import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from adapters import get_adapter, ModelAdapter
from evaluation import EvaluationEngine
from routing import ThresholdRouter, HumanReviewQueue


@dataclass
class PipelineState:
    """State container for pipeline execution."""
    prompt_id: str = ""
    prompt: str = ""
    system_prompt: str | None = None
    model: str = "llama3"
    output: Any = None
    evaluation: Any = None
    routing: Any = None
    needs_review: bool = False
    timestamp: datetime = field(default_factory=datetime.now)


class LocalPipeline:
    """Local pipeline with evaluation and routing."""
    
    def __init__(
        self,
        model: str = "llama3",
        adapter: str = "ollama",
        **adapter_kwargs,
    ):
        self.model = model
        self.adapter_name = adapter
        self.adapter: ModelAdapter = get_adapter(adapter, **adapter_kwargs)
        
        self.evaluator = EvaluationEngine()
        self.router = ThresholdRouter()
        self.review_queue = HumanReviewQueue()
    
    async def run(
        self,
        prompt: str,
        system_prompt: str | None = None,
        threshold: float = 0.7,
    ) -> Any:
        """Run full pipeline."""
        
        state = PipelineState(
            prompt_id=str(uuid.uuid4()),
            prompt=prompt,
            system_prompt=system_prompt,
            model=self.model,
        )
        
        output = await self.adapter.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            model=self.model,
        )
        output.prompt_id = state.prompt_id
        state.output = output
        
        evaluation = await self.evaluator.evaluate(output)
        state.evaluation = evaluation
        
        self.router.threshold = threshold
        routing_decision = self.router.decide(evaluation)
        state.routing = routing_decision
        
        if routing_decision.decision.value == "escalate":
            state.needs_review = True
            
            self.review_queue.add(
                output_id=output.output_id,
                prompt=prompt,
                output_text=output.text,
                scores={
                    "grammar": evaluation.grammar,
                    "specificity": evaluation.specificity,
                    "claims": evaluation.claims,
                    "confidence": evaluation.confidence,
                    "final": evaluation.final,
                },
            )
        
        return PipelineResult(
            output=output,
            evaluation=evaluation,
            routing=routing_decision,
            needs_review=state.needs_review,
        )


@dataclass
class PipelineResult:
    """Result from pipeline execution."""
    output: Any
    evaluation: Any
    routing: Any
    needs_review: bool = False


async def run_with_human_review(
    pipeline: LocalPipeline,
    prompt: str,
    threshold: float = 0.7,
) -> tuple[Any, bool]:
    """Run pipeline, escalating to human if needed."""
    
    result = await pipeline.run(prompt, threshold=threshold)
    
    if result.needs_review:
        pending = pipeline.review_queue.get_pending()
        if pending:
            item = pending[0]
            return item, True
    
    return result.output, False