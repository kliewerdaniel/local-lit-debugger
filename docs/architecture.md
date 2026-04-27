# Architecture

## System Design

The Local Human-in-the-Loop LLM Debugger is built on four core pillars:

1. **Model Adapters** - Unified interface for local LLM providers
2. **Evaluation Engine** - Multi-dimensional output scoring
3. **Routing System** - Decision logic for pass/escalate/store
4. **Human Review Interface** - CLI-first feedback collection

## Component Overview

```
┌─────────────────────────────────────────────────────────────┐
│                     Entry Points                            │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ CLI Session  │  │  Python API │  │ DeerFlow Ext │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    Pipeline Layer                          │
│         (orchestrates adapters → evaluation → routing)     │
└─────────────────────────────────────────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                    ▼                    ▼
┌─────────────┐      ┌─────────────┐      ┌─────────────┐
│  Adapters   │      │  Evaluation │      │  Routing    │
│  ─────────  │      │  ─────────  │      │  ─────────  │
│  • Ollama   │      │  • Grammar  │      │  • Threshold│
│  • llama.cpp│      │  • Specific│      │  • Human    │
│             │      │  • Claims  │       │  • Queue    │
│             │      │  • Confid. │       │            │
└─────────────┘      └─────────────┘      └─────────────┘
        │                    │                    │
        └────────────────────┼────────────────────┘
                             ▼
                    ┌─────────────┐
                    │   Storage   │
                    │  (JSON/PQ)  │
                    └─────────────┘
```

---

## Model Adapters

### Design Goals

- Single interface for multiple backends
- Lazy connection management
- Async-first API
- Transparent fallback handling

### Interface

```python
class ModelAdapter(Protocol):
    async def generate(self, prompt: str, **kwargs) -> ModelOutput:
        """Generate completion from prompt."""
    
    async def list_models(self) -> list[str]:
        """List available models."""
    
    def health_check(self) -> bool:
        """Verify adapter connectivity."""
```

### Implemented Adapters

| Adapter | Protocol | Use Case |
|---------|----------|----------|
| `OllamaAdapter` | REST (HTTP) | Developer workstations |
| `LlamaCppAdapter` | Server (HTTP) | Production inference |
| `MockAdapter` | In-process | Testing / prototyping |

---

## Evaluation Engine

### Architecture

```
EvaluationEngine
│
 ├── Scorers (pluggable)
 │   ├── GrammarScorer
 │   ├── SpecificityScorer  
 │   ├── ClaimExtractor
 │   └── ConfidenceScorer
 │
 └── Aggregator
       └── Combines individual scores into EvaluationResult
```

### Scorer Contract

```python
class Scorer(Protocol):
    name: str
    
    async def score(self, output: ModelOutput) -> Score:
        """Return a Score with value 0.0-1.0 and optional metadata."""
```

### Default Scoring Dimensions

| Dimension | Description | Weight |
|-----------|-------------|--------|
| Grammar | Syntactic correctness, no malformed text | 0.25 |
| Specificity | Concrete details vs. generic hand-waving | 0.30 |
| Claims | Factual assertion density | 0.25 |
| Confidence | Overall quality signal | 0.20 |

### Aggregation

```python
final_score = sum(
    score.value * score.weight 
    for score in scored_outputs
) / total_weight
```

---

## Routing System

### Flow

```
 Pipeline Output
       │
       ▼
┌──────────────┐
│ Check Scores │────▶ Below threshold?
└──────────────┘
       │
   ┌───▼───┐
   │ Yes   │ No──────────┐
   ▼      ▼             ▼
┌──────────┐    ┌──────────┐
│ Escalate │    │  Deliver │
│ to Human │    │  Output  │
└──────────┘    └──────────┘
       │
       ▼
┌──────────┐
│  Store   │
│ Correction│
└──────────┘
```

### Routing Strategies

| Strategy | Logic | Use Case |
|----------|-------|----------|
| `ThresholdRouter` | `score >= threshold` passes | Balanced precision/recall |
| `WeightedRouter` | Custom weights per dimension | Domain-specific priorities |
| `HumanRouter` | Always escalate specific categories | High-stakes applications |

---

## Human Review System

### Workflow

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│  Present    │───▶│  Accept/    │───▶│  Store      │
│  Output     │    │  Reject/    │    │  Correction │
│             │    │  Edit       │    │  to Dataset │
└─────────────┘    └─────────────┘    └─────────────┘
```

### Review Interface (CLI)

```bash
$ litdebug review --session abc123

Output:
─────────────────────────────────────────────────
Explain quantum entanglement as a phenomenon 
where two particles become "entangled" such 
that measuring one instantly affects the other.
─────────────────────────────────────────────────

Grammar: 0.85 | Specificity: 0.62 | Confidence: 0.71

Actions: [a]ccept, [r]eject, [e]dit, [q]uit
> a

Session marked as accepted. Stored to dataset.
```

### Failure Tagging

When rejecting, the reviewer selects failure types:

- `grammar` - Syntactic errors, malformed text
- `specificity` - Too generic, lacks concrete details
- `inaccurate` - Factual errors
- `harmful` - Unsafe or inappropriate content
- `off_topic` - Doesn't address the prompt
- `other` - Miscellaneous

---

## Data Storage

### Schema

```
data/
├── sessions/
│   ├── {session_id}.json      # Full session record
│   └── ...
├── corrections/
│   ├── {correction_id}.json   # Human-reviewed outputs
│   └── ...
└── datasets/
    └── training/              # Processed for fine-tuning
```

### Session Record

```json
{
  "session_id": "sess_abc123",
  "prompt": "Explain quantum entanglement",
  "model_output": "...",
  "evaluation": {
    "grammar": 0.85,
    "specificity": 0.62,
    "claims": 0.71,
    "confidence": 0.71,
    "final": 0.72
  },
  "routing": "escalated",
  "status": "accepted",
  "timestamp": "2024-01-15T10:30:00Z"
}
```

---

## Pipeline Integration with DeerFlow

### Extending a DeerFlow Pipeline

```python
from deerflow import Pipeline
from local_lit_debugger import LocalPipeline, EvaluationEngine

# Create hybrid pipeline
class DebugPipeline(Pipeline):
    def __init__(self):
        super().__init__()
        self.llm = LocalPipeline(model="llama3:70b", adapter="ollama")
        self.evaluator = EvaluationEngine()
    
    async def execute(self, state):
        # Step 1: Generate with local model
        state.output = await self.llm.run(state.prompt)
        
        # Step 2: Evaluate
        state.scores = await self.evaluator.evaluate(state.output)
        
        # Step 3: Route
        if state.scores.final < 0.7:
            state.needs_review = True
        
        return state
```

### Adding as a Tool

```python
from deerflow.tools import tool

@tool(name="local_debug")
async def local_debug(prompt: str, model: str = "llama3:70b"):
    """Debug LLM output with human-in-the-loop."""
    # Full implementation
    pass
```

---

## Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama endpoint |
| `LLAMA_CPP_BASE_URL` | `http://localhost:8080` | llama.cpp server |
| `DEFAULT_MODEL` | `llama3:70b` | Fallback model |
| `CONFIDENCE_THRESHOLD` | `0.7` | Pass/escalate cutoff |
| `DATA_DIR` | `./data` | Storage location |

### Config File

```yaml
# litdebug.yaml
model:
  adapter: ollama
  default: llama3:70b

evaluation:
  weights:
    grammar: 0.25
    specificity: 0.30
    claims: 0.25
    confidence: 0.20

routing:
  threshold: 0.7
  always_escalate:
    - harmful
    - inaccurate

storage:
  data_dir: ./data
  retention_days: 90
```