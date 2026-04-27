from adapters.base import ModelAdapter, ModelOutput
from adapters.ollama import OllamaAdapter
from adapters.llama_cpp import LlamaCppAdapter
from adapters.mock import MockAdapter

ADAPTERS = {
    "ollama": OllamaAdapter,
    "llama.cpp": LlamaCppAdapter,
    "mock": MockAdapter,
}


def get_adapter(name: str, **kwargs) -> ModelAdapter:
    """Get adapter by name."""
    if name not in ADAPTERS:
        raise ValueError(f"Unknown adapter: {name}. Available: {list(ADAPTERS.keys())}")
    return ADAPTERS[name](**kwargs)


__all__ = [
    "ModelAdapter",
    "ModelOutput",
    "OllamaAdapter",
    "LlamaCppAdapter",
    "MockAdapter",
    "get_adapter",
    "ADAPTERS",
]