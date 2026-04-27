# Contributing

## Development Setup

### Repository Structure

```
local-lit-debugger/
├── adapters/           # Model adapter implementations
├── backend/            # FastAPI server (optional)
├── cli/                # CLI entry points
├── data/               # Data storage (gitignored)
├── docs/               # Documentation
├── evaluation/        # Scorers and evaluation engine
├── pipelines/          # Pipeline orchestration
├── routing/           # Routing strategies
├── schemas/            # JSON schemas
└── tests/              # Test suite
```

### Environment Setup

```bash
# Clone and setup
git clone https://github.com/your-org/local-lit-debugger.git
cd local-lit-debugger

# Create virtual environment
python -m venv venv
source venv/bin/activate

# Install with dev dependencies
pip install -e ".[dev]"

# Install pre-commit hooks
pre-commit install

# Run tests to verify setup
pytest tests/ -v
```

### Editor Setup

We recommend VS Code with these extensions:
- Python
- Ruff (linting)
- mypy (type checking)

Or use `vim` with:
- `ALE` for linting
- `CoC` + `pyls` for completions

## Code Style

### General Principles

- **Readable > Clever**: Optimize for the next reader
- **Explicit > Implicit**: Name things clearly
- **Simple > Flexible**: Solve today's problem, refactor later

### Python Conventions

Follow [PEP 8](https://pep8.org/) with these project-specific rules:

```python
# Imports - grouped and sorted
import os
from pathlib import Path

import pytest
from fastapi import FastAPI

# Local imports
from adapters import OllamaAdapter
from evaluation import EvaluationEngine


# Naming
class EvaluationEngine:  # CapWords
    def run(self):     # snake_case
        pass

MODEL_PATH = "/path"    # UPPER_SNAKE for constants


# Type hints - be explicit
def process(
    prompt: str,
    model: str | None = None,
) -> list[ModelOutput]:
    """Process prompt through pipeline."""
    outputs: list[ModelOutput] = []
    return outputs
```

### Docstrings

Use Google-style docstrings:

```python
def evaluate(output: ModelOutput) -> EvaluationResult:
    """Evaluate model output across scoring dimensions.
    
    Args:
        output: The model output to evaluate.
        
    Returns:
        EvaluationResult with scores for each dimension.
        
    Raises:
        ValueError: If output is empty.
        
    Example:
        >>> output = ModelOutput(text="Hello world")
        >>> result = evaluate(output)
        >>> result.final_score
        0.85
    """
    pass
```

## Adding New Features

### Adding a New Adapter

1. Create the adapter file in `adapters/`:

```python
# adapters/new_adapter.py
from adapters.base import ModelAdapter, ModelOutput

class NewAdapter(ModelAdapter):
    """Description of what this adapter supports."""
    
    def __init__(self, base_url: str, **kwargs):
        self.base_url = base_url
        self._client = httpx.AsyncClient(**kwargs)
    
    async def generate(
        self,
        prompt: str,
        model: str = "default",
        **kwargs
    ) -> ModelOutput:
        # Implementation
        return ModelOutput(text="...", model=model)
    
    async def list_models(self) -> list[str]:
        # Implementation
        return ["model-a", "model-b"]
    
    def health_check(self) -> bool:
        # Implementation
        return True
```

2. Add to adapter registry:

```python
# adapters/__init__.py
from adapters.ollama import OllamaAdapter
from adapters.llama_cpp import LlamaCppAdapter
from adapters.new_adapter import NewAdapter

ADAPTERS = {
    "ollama": OllamaAdapter,
    "llama.cpp": LlamaCppAdapter,
    "new": NewAdapter,
}
```

### Adding a New Scorer

1. Create the scorer:

```python
# evaluation/scorers/specificity.py
from evaluation.scorers.base import Scorer, Score

class SpecificityScorer(Scorer):
    name = "specificity"
    
    async def score(self, output: ModelOutput) -> Score:
        # Implementation
        return Score(value=0.75)
```

2. Register in engine:

```python
# evaluation/engine.py
from evaluation.scorers.base import Scorer
from evaluation.scorers.grammar import GrammarScorer
from evaluation.scorers.specificity import SpecificityScorer

class EvaluationEngine:
    def __init__(self):
        self.scorers: dict[str, Scorer] = {
            "grammar": GrammarScorer(),
            "specificity": SpecificityScorer(),
        }
```

### Adding a New Router

```python
# routing/strategies.py
from routing.base import Router, RouteDecision

class CategoryRouter(Router):
    """Route based on output category."""
    
    def __init__(self, categories: list[str]):
        self.categories = categories
    
    def decide(self, scores: EvaluationResult) -> RouteDecision:
        if scores.category in self.categories:
            return RouteDecision.ESCALATE
        return RouteDecision.PASS
```

## Testing

### Running Tests

```bash
# All tests
pytest

# Specific file
pytest tests/test_evaluation.py

# With coverage
pytest --cov=. --cov-report=html

# Watch mode
pytest --watch
```

### Test Structure

```python
# tests/test_evaluation.py
import pytest
from evaluation import EvaluationEngine
from evaluation.schemas import ModelOutput

class TestEvaluationEngine:
    """Tests for EvaluationEngine."""
    
    @pytest.fixture
    def engine(self):
        return EvaluationEngine()
    
    @pytest.fixture
    def sample_output(self):
        return ModelOutput(
            text="This is a test output with good grammar.",
            model="test-model"
        )
    
    async def test_evaluate_returns_scores(self, engine, sample_output):
        result = await engine.evaluate(sample_output)
        
        assert result.grammar > 0.0
        assert result.final > 0.0
```

### Test Fixtures

```python
# tests/conftest.py
import pytest
from pathlib import Path
from evaluation.schemas import ModelOutput

@pytest.fixture
def temp_data_dir(tmp_path):
    """Temporary data directory."""
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    return data_dir

@pytest.fixture
def sample_output():
    """Sample model output for testing."""
    return ModelOutput(
        text="Test output",
        model="test-model"
    )
```

## Submitting Changes

### Workflow

1. Create a feature branch:
   ```bash
   git checkout -b feature/my-feature
   ```

2. Make changes following code style

3. Run tests and type checks:
   ```bash
   pytest
   ruff check .
   mypy .
   ```

4. Update documentation if needed

5. Commit with clear message:
   ```bash
   git commit -m "Add specificity scorer
   
   - Implement entity-based specificity detection
   - Add penalty for generic filler phrases
   - Include numerical reference bonus"
   ```

6. Push and open PR:
   ```bash
   git push -u origin feature/my-feature
   ```

### PR Requirements

- [ ] Tests pass
- [ ] Type checking passes (`mypy .`)
- [ ] Linting passes (`ruff check .`)
- [ ] Documentation updated if surface changed
- [ ] Example output updated if behavior changed

## Commit Message Style

Use conventional commits:

```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

Types:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation
- `refactor`: Code restructuring
- `test`: Test additions
- `chore`: Maintenance

Examples:

```
feat(evaluation): Add claim extraction scorer

fix(routing): Handle empty scores gracefully

docs: Update evaluation.md with new scoring dimensions
```

## Getting Help

- Open an [issue](https://github.com/your-org/local-lit-debugger/issues)
- Join discussions
- Check existing issues before opening new ones

## Recognition

Contributors will be listed in [AUTHORS](AUTHORS.md).

## Code of Conduct

Be respectful. We're here to build tools together.

See [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) for full details.