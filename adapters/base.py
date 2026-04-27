from typing import Protocol
from dataclasses import dataclass


@dataclass
class ModelOutput:
    output_id: str
    prompt_id: str
    text: str
    model: str
    adapter: str
    finish_reason: str = "stop"
    tokens: int | None = None
    latency_ms: float | None = None


class ModelAdapter(Protocol):
    """Protocol for model adapters."""
    
    async def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        model: str | None = None,
        **kwargs
    ) -> ModelOutput:
        """Generate completion from prompt."""
        ...
    
    async def list_models(self) -> list[str]:
        """List available models."""
        ...
    
    def health_check(self) -> bool:
        """Verify adapter connectivity."""
        ...


class GeneratorAdapter(Protocol):
    """Simpler generator protocol."""
    
    async def generate(self, prompt: str, **kwargs) -> ModelOutput:
        """Generate text from prompt."""
        ...