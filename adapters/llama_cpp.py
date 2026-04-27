import uuid
from datetime import datetime
import httpx

from adapters.base import ModelAdapter, ModelOutput


class LlamaCppAdapter(ModelAdapter):
    """Adapter for llama.cpp server (llama-server)."""
    
    def __init__(
        self,
        base_url: str = "http://localhost:8080",
        timeout: float = 300.0,
    ):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._client = httpx.AsyncClient(timeout=timeout)
    
    async def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        model: str = "llama.cpp",
        temperature: float = 0.7,
        max_tokens: int = 2048,
        **kwargs
    ) -> ModelOutput:
        """Generate completion via llama.cpp server."""
        
        full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
        
        payload = {
            "prompt": full_prompt,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
            **kwargs,
        }
        
        async with self._client as client:
            start_time = datetime.now()
            response = await client.post(
                f"{self.base_url}/completion",
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
            latency = (datetime.now() - start_time).total_seconds() * 1000
        
        content = data.get("content", "")
        finish_reason = "stop" if data.get("stop", False) else "length"
        
        return ModelOutput(
            output_id=str(uuid.uuid4()),
            prompt_id="",
            text=content,
            model=model,
            adapter="llama.cpp",
            finish_reason=finish_reason,
            tokens=data.get("tokens"),
            latency_ms=latency,
        )
    
    async def list_models(self) -> list[str]:
        """List available models (via /models endpoint if available)."""
        try:
            async with self._client as client:
                response = await client.get(f"{self.base_url}/models")
                if response.status_code == 200:
                    data = response.json()
                    return [m["id"] for m in data.get("models", [])]
        except Exception:
            pass
        return ["default"]
    
    def health_check(self) -> bool:
        """Check if llama.cpp server is reachable."""
        import asyncio
        
        async def _check():
            try:
                async with self._client as client:
                    response = await client.get(f"{self.base_url}/health")
                    return response.status_code == 200
            except Exception:
                return False
        
        return asyncio.run(_check())
    
    async def close(self):
        """Close the HTTP client."""
        await self._client.aclose()