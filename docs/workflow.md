# Example Workflow

This document walks through a complete human-in-the-loop debugging session.

## Scenario

**User Prompt**: "Explain quantum entanglement in simple terms"

---

## Step 1: User Prompt

```bash
$ litdebug session --model llama3

Model: llama3 (adapter: ollama)
Type 'q' to quit

Enter your prompt:
> Explain quantum entanglement in simple terms
```

---

## Step 2: Model Output

```
[Generating...]

OUTPUT:
──────────────────────────────────────────────────
Quantum entanglement is a phenomenon where two particles 
become connected in such a way that when you measure one 
particle, the other particle's state is instantly 
determined, regardless of the distance between them.

This "spooky action at a distance," as Einstein called 
it, means that measuring one particle affects the 
quantum state of its partner, even if they are on opposite 
sides of the universe.
──────────────────────────────────────────────────
```

---

## Step 3: Evaluation Scores

```
EVALUATION:
  Grammar:      ████████████░░░░░░ 0.88
  Specificity:  █████████░░░░░░░░ 0.65
  Claims:       ████████████░░░░░ 0.81
  Confidence:  ████████████░░░░░░ 0.77
  ────────────────────────────────────
  Final:       █████████████░░░░░ 0.78
```

**Analysis**:
- Grammar: Good (0.88) - No syntactic issues
- Specificity: Moderate (0.65) - Lacks concrete numbers/examples
- Claims: Good (0.81) - Several factual claims extracted
- Confidence: Good (0.77) - Well-structured response

---

## Step 4: Threshold Check

With default threshold of `0.7`:
- Final score: **0.78** ≥ 0.70 → **PASS**

```
ROUTE: PASS (delivered - score 0.78)
```

---

## Alternative: Escalation Scenario

When threshold is set higher:

```bash
$ litdebug session --model llama3 --threshold 0.85
```

With threshold `0.85`:
- Final score: **0.78** < 0.85 → **ESCALATE**

```
OUTPUT:
──────────────────────────────────────────────────
... (same output as above) ...
──────────────────────────────────────────────────

EVALUATION:
  Grammar:      ████████████░░░░░░ 0.88
  Specificity:  █████████░░░░░░░░ 0.65  ← Below threshold
  Claims:       ████████████░░░░░░ 0.81
  Confidence:   ████████████░░░░░░ 0.77
  ────────────────────────────────────
  Final:        █████████████░░░░░ 0.78

ROUTE: ESCALATE (human review required)
```

---

## Step 5: Human Review

The user is presented with the review interface:

```
────────────────────────────────────────────────────
HUMAN REVIEW
────────────────────────────────────────────────────

PROMPT:
Explain quantum entanglement in simple terms

OUTPUT:
Quantum entanglement is a phenomenon where two particles 
become connected in such a way that when you measure one 
particle, the other particle's state is instantly 
determined, regardless of the distance between them.

This "spooky action at a distance," as Einstein called 
it, means that measuring one particle affects the 
quantum state of its partner, even if they are on opposite 
sides of the universe.

EVALUATION:
  Grammar:      ████████████░░░░░░ 0.88
  Specificity:  █████████░░░░░░░░ 0.65
  Claims:       ████████████░░░░░░ 0.81
  Confidence:   ████████████░░░░░░ 0.77

Actions: [a]ccept, [r]eject, [e]dit, [q]uit
>
```

### Option A: Accept

```
> a

✓ Marked as accepted. Stored to dataset.
```

Stored correction:

```json
{
  "correction_id": "corr_abc123",
  "output_id": "out_xyz789",
  "prompt_id": "prm_001",
  "original_text": "Quantum entanglement is a phenomenon...",
  "corrected_text": "Quantum entanglement is a phenomenon...",
  "source": "reviewer_accepted",
  "failure_types": [],
  "original_scores": {
    "grammar": 0.88,
    "specificity": 0.65,
    "claims": 0.81,
    "confidence": 0.77,
    "final": 0.78
  },
  "timestamp": "2024-01-15T10:30:00Z"
}
```

### Option B: Reject with Failure Tags

```
> r

Select failure types (comma-separated, or Enter for none):
  [g] grammar      - Syntactic errors, malformed text
  [s] specificity  - Too generic, lacks concrete details
  [i] inaccurate   - Factual errors
  [h] harmful      - Unsafe or inappropriate content
  [o] off_topic    - Doesn't address the prompt
  [x] other        - Miscellaneous
> s

✓ Marked as rejected
```

Stored correction with failure tags:

```json
{
  "correction_id": "corr_def456",
  "output_id": "out_xyz789",
  "source": "reviewer_rejected",
  "failure_types": ["specificity"],
  "original_scores": {...},
  "timestamp": "2024-01-15T10:30:00Z"
}
```

### Option C: Edit

```
> e

--- Current Output ---
Quantum entanglement is a phenomenon...
--- End ---

Enter edited text (empty to keep original, 'c' to cancel):
> Quantum entanglement is a phenomenon where two particles 
become "entangled" such that measuring one instantly affects 
the other, no matter how far apart they are. Einstein called 
this "spooky action at a distance."

For example, if two photons are entangled and one has 
vertical polarization, the other will immediately show horizontal 
polarization when measured.

Correction saved.

✓ Marked as edited
```

---

## Step 6: Dataset Storage

All corrections are stored for future use:

```
data/
├── sessions/
│   ├── sess_001.json    # Original session
│   └── ...
├── corrections/
│   ├── corr_abc123.json  # Accepted
│   ├── corr_def456.json  # Rejected
│   ├── corr_ghi789.json  # Edited
│   └── ...
└── datasets/
    └── training/
        └── corrections.jsonl
```

The `corrections.jsonl` file can be exported for fine-tuning:

```jsonl
{"prompt": "Explain quantum entanglement in simple terms", "output": "Quantum entanglement is a phenomenon where two particles become 'entangled'...", "corrected": "Quantum entanglement is a phenomenon..."}
```

---

## Programmatic Version

The same workflow via Python:

```python
import asyncio
from pipelines import LocalPipeline
from evaluation import EvaluationEngine
from routing import ThresholdRouter

async def workflow():
    pipeline = LocalPipeline(model="llama3", adapter="ollama")
    engine = EvaluationEngine()
    router = ThresholdRouter(threshold=0.85)
    
    # Run pipeline
    prompt = "Explain quantum entanglement in simple terms"
    result = await pipeline.run(prompt, threshold=0.85)
    
    print(f"Output: {result.output.text}")
    print(f"Scores: {result.evaluation.final}")
    print(f"Route: {result.routing.decision}")
    
    if result.needs_review:
        # Get from queue for human review
        pending = pipeline.review_queue.get_pending()
        # ... process human feedback ...
        print("Escalated to human review")

asyncio.run(workflow())
```

---

## Failure Mode Analysis

Over time, aggregate failure types to identify patterns:

```bash
$ litdebug stats

Total corrections: 150
Failure breakdown:
  specificity:  45%  ████████████░░░░░░░
  grammar:     25%  ██████░░░░░░░░░░░░
  inaccurate:  20%  █████░░░░░░░░░░░░░
  off_topic:   10%  ███░░░░░░░░░░░░░░░
```

This helps prioritize improvements to prompts or model selection.