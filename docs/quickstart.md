# Quickstart

Getting started with the Local Human-in-the-Loop LLM Debugger in 5 minutes.

## Prerequisites

- Python 3.10+
- [Ollama](https://github.com/ollama/ollama) installed and running
- ~10GB free disk space for models

## Step 1: Install

```bash
# Clone repository
git clone https://github.com/your-org/local-lit-debugger.git
cd local-lit-debugger

# Create virtual environment (optional but recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -e ".[dev]"

# Verify installation
litdebug --version
```

## Step 2: Start Ollama

```bash
# Start Ollama service (if not running)
ollama serve

# Verify it's running
ollama list
```

If you haven't downloaded any models yet:

```bash
ollama pull llama3
```

## Step 3: Run Your First Debug Session

```bash
# Start interactive session
litdebug session --model llama3
```

This will:
1. Ask for a prompt
2. Generate output from local model
3. Evaluate the output
4. Present results

Example interaction:

```
> litdebug session --model llama3

Model: llama3 (loaded ✓)

Enter your prompt (or 'q' to quit):
> What is quantum entanglement?

┌─────────────────────────────────────────────────────┐
│ OUTPUT                                             │
├─────────────────────────────────────────────────────┤
│ Quantum entanglement is a phenomenon where two or  │
│ more particles become connected in such a way that │
│ the quantum state of one particle cannot be         │
│ described independently of the other, even when    │
│ separated by large distances.                       │
│                                                   │
│ When you measure the spin of one entangled particle, │
│ the other will instantly have the opposite spin,  │
│ regardless of the distance between them.          │
└─────────────────────────────────────────────────────┘

EVALUATION:
  Grammar:      ████████████░░░ 0.88
  Specificity:  ██████████░░░░░ 0.71
  Claims:       ████████████░░░ 0.83
  Confidence:   ██████████░░░░░ 0.79
  ────────────────────────────────────
  Final Score:  0.80

ROUTE: PASS (delivered to user)

Actions: [r]un again, [n]ew prompt, [q]uit
>
```

## Step 4: Configure (Optional)

Create a config file for your preferences:

```bash
# Create default config
mkdir -p ~/.litdebug
cat > ~/.litdebug/config.yaml << 'EOF'
model:
  adapter: ollama
  default: llama3

evaluation:
  weights:
    grammar: 0.25
    specificity: 0.30
    claims: 0.25
    confidence: 0.20

routing:
  threshold: 0.7

storage:
  data_dir: ~/.litdebug/data
EOF
```

## Step 5: Try Human Review

To see the escalation workflow:

```bash
# Run with lower threshold to force escalation
litdebug session --model llama3 --threshold 0.9
```

When output scores below threshold, you'll see:

```
ROUTE: ESCALATE (human review required)

┌─────────────────────────────────────────────────────┐
│ HUMAN REVIEW                                        │
├─────────────────────────────────────────────────────┤
│ Please review the output above.                    │
│                                                   │
│ Actions: [a]ccept, [r]eject, [e]dit, [q]uit       │
│ > 
```

- **[a]ccept**: Mark as correct, store to dataset
- **[r]eject**: Mark as incorrect, tag failure type
- **[e]dit**: Open editor to correct the output

## Programmatic Usage

### Python API

```python
import asyncio
from pipelines import LocalPipeline
from evaluation import EvaluationEngine
from routing import ThresholdRouter

async def main():
    # Initialize components
    pipeline = LocalPipeline(model="llama3", adapter="ollama")
    engine = EvaluationEngine()
    router = ThresholdRouter(threshold=0.7)
    
    # Run pipeline
    output = await pipeline.run("Explain recursion")
    
    # Evaluate
    scores = await engine.evaluate(output)
    
    # Route
    if router.should_escalate(scores):
        print("Needs human review")
    else:
        print(f"Output: {output.text}")

asyncio.run(main())
```

### Integrate with Existing Code

```python
from local_lit_debugger import LocalLLMAdapter

# Use as drop-in replacement for OpenAI
adapter = LocalLLMAdapter(
    base_url="http://localhost:11434",
    model="llama3"
)

# Now use like OpenAI client
response = adapter.chat.completions.create(
    model="llama3",
    messages=[{"role": "user", "content": "Hello"}]
)
```

## Common Issues

### Ollama Not Running

```
Error: Cannot connect to Ollama at http://localhost:11434
```

**Fix**: Start Ollama with `ollama serve`

### Model Not Found

```
Error: model 'llama3' not found
```

**Fix**: Download with `ollama pull llama3`

### Port Already in Use

```
Error: Address already in use
```

**Fix**: Check if another Ollama is running, or set `OLLAMA_BASE_URL` to a different port

## Next Steps

- Read [evaluation.md](evaluation.md) for scoring philosophy
- See [architecture.md](architecture.md) for system design
- Check [contributing.md](contributing.md) to add features

## Example: Full Debug Workflow

```bash
# 1. List all sessions
litdebug list-sessions

# 2. Review pending corrections
litdebug pending

# 3. Export dataset for fine-tuning
litdebug export --format jsonl --output training_data.jsonl
```