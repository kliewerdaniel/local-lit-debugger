# Local Human-in-the-Loop LLM Debugger

A local-first LLM evaluation framework with structured scoring and human-in-the-loop review. Built for debugging, testing, and dataset curation.

## What It Does

- **Run local models** via Ollama or llama.cpp
- **Score outputs** across grammar, specificity, claims, and confidence
- **Route uncertain outputs** to human review automatically
- **Store corrections** for dataset generation

## Why

Most LLM debugging happens in production with no visibility into failures. This framework brings:

- **Data sovereignty** — prompts, outputs, and corrections never leave your machine
- **Transparent evaluation** — understand exactly why outputs pass or fail
- **Continuous improvement** — build proprietary datasets from human feedback
- **Cost control** — no per-token API costs, no vendor lock-in

## Quick Example

```python
from pipelines import LocalPipeline
from evaluation import EvaluationEngine
from routing import ThresholdRouter

pipeline = LocalPipeline(model="llama3", adapter="ollama")
engine = EvaluationEngine()

# Generate
output = await pipeline.run("Explain quantum entanglement")

# Evaluate
scores = await engine.evaluate(output)
print(f"Score: {scores.final}")  # 0.78

# Auto-route based on threshold
router = ThresholdRouter(threshold=0.7)
decision = router.decide(scores)
print(decision.decision)  # pass or escalate
```

## Installation

```bash
pip install -e ".[dev]"
ollama serve
```

## CLI Usage

```bash
# Interactive debug session
litdebug session --model llama3

# List pending reviews
litdebug pending

# Review flagged outputs
litdebug review
```

## Architecture

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   Adapter    │────▶│  Evaluation │────▶│   Routing   │
│(Ollama/cpp)  │     │   Engine    │     │(Threshold) │
└──────────────┘     └──────────────┘     └──────────────┘
                                            │
                        ┌───────────────────┼───────────────────┐
                        ▼                   ▼                   ▼
                   ┌─────────┐        ┌─────────┐        ┌─────────┐
                   │  Pass   │        │Escalate │        │  Store  │
                   │(deliver)│        │ to human│        │(dataset)│
                   └─────────┘        └─────────┘        └─────────┘
```

## Evaluation Dimensions

| Dimension | What It Measures | Weight |
|-----------|------------------|--------|
| Grammar | Syntactic correctness | 0.25 |
| Specificity | Concrete details vs. generic text | 0.30 |
| Claims | Factual assertion density | 0.25 |
| Confidence | Overall quality signals | 0.20 |

## Human Review Flow

1. Model generates output → evaluated → scored
2. Below threshold → added to review queue
3. Human reviews: accepts, rejects, or edits
4. Corrections stored for fine-tuning

```
Actions: [a]ccept, [r]eject, [e]dit
> a
✓ Stored to dataset
```

## Documentation

- [Quickstart](docs/quickstart.md) — local setup with Ollama
- [Architecture](docs/architecture.md) — system design
- [Evaluation](docs/evaluation.md) — scoring philosophy
- [Workflow Example](docs/workflow.md) — full walkthrough
- [Contributing](docs/contributing.md) — development guide

## Requirements

- Python 3.10+
- [Ollama](https://github.com/ollama/ollama) for local inference

## Status

**Alpha** — core abstractions stable, expect minor API changes.

## License

MIT