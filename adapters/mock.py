import uuid
import asyncio
from datetime import datetime

from adapters.base import ModelAdapter, ModelOutput


class MockAdapter(ModelAdapter):
    """Mock adapter for testing."""
    
    def __init__(self, responses: dict[str, delay_ms: float = 100.0):
        self.responses = responses
        self.delay_ms = delay_ms
        self.generated_count = 0
    
    async def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        model: str = "mock",
        **kwargs
    ) -> ModelOutput:
        """Generate mock response."""
        self.generated_count += 1
        await asyncio.sleep(self.delay_ms / 1000)
        
        response = self.responses.get(prompt, self.responses.get("default", "Mock response."))
        
        return ModelOutput(
            output_id=str(uuid.uuid4()),
            prompt_id="",
            text=response,
            model=model,
            adapter="mock",
            finish_reason="stop",
            tokens=len(response.split()),
            latency_ms=self.delay_ms,
        )
    
    async def list_models(self) -> list[str]:
        return ["mock-model"]
    
    def health_check(self) -> bool:
        return True