import uuid
from datetime import datetime
import httpx

from adapters.base import ModelAdapter, ModelOutput


class OllamaAdapter(ModelAdapter):
    """Adapter for Ollama REST API."""
    
    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        timeout: float = 120.0,
    ):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._client = httpx.AsyncClient(timeout=timeout)
    
    async def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        model: str = "llama3",
        temperature: float = 0.7,
        max_tokens: int = 2048,
        **kwargs
    ) -> ModelOutput:
        """Generate completion via Ollama."""
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
        }
        
        async with self._client as client:
            start_time = datetime.now()
            response = await client.post(
                f"{self.base_url}/api/chat",
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
            latency = (datetime.now() - start_time).total_seconds() * 1000
        
        content = data["message"]["content"]
        finish_reason = data.get("done_reason", "stop")
        
        return ModelOutput(
            output_id=str(uuid.uuid4()),
            prompt_id="",
            text=content,
            model=model,
            adapter="ollama",
            finish_reason=finish_reason,
            tokens=data.get("eval_count"),
            latency_ms=latency,
        )
    
    async def list_models(self) -> list[str]:
        """List available models via Ollama."""
        async with self._client as client:
            response = await client.get(f"{self.base_url}/api/tags")
            response.raise_for_status()
            data = response.json()
            return [m["name"] for m in data.get("models", [])]
    
    def health_check(self) -> bool:
        """Check if Ollama is reachable."""
        import asyncio
        
        async def _check():
            try:
                async with self._client as client:
                    response = await client.get(f"{self.base_url}/api/tags")
                    return response.status_code == 200
            except Exception:
                return False
        
        return asyncio.run(_check())
    
    async def close(self):
        """Close the HTTP client."""
        await self._client.aclose()