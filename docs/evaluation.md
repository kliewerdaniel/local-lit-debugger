# Evaluation

## Scoring Philosophy

The evaluation engine measures LLM output quality across multiple dimensions. We believe:

1. **No single metric is sufficient** - Quality is multidimensional
2. **Transparency over accuracy** - Scores should be explainable
3. **Domain-adaptive weights** - Different use cases need different priorities
4. **Human feedback as ground truth** - Corrections improve scoring over time

## Dimensions

### Grammar Score

Measures syntactic correctness.

**What it checks:**
- Sentence structure validity
- Punctuation and capitalization
- No malformed tokens or truncation
- Basic coherence

**Implementation:**

```python
# Rule-based scorer with LLM fallback
class GrammarScorer:
    async def score(self, output: ModelOutput) -> Score:
        # Rule-based checks
        issues = []
        
        if not output.text:
            issues.append("empty")
            return Score(value=0.0, issues=issues)
        
        # Check for truncation indicators
        if output.text.endswith(("...", "…")):
            issues.append("possibly_truncated")
        
        # Check for basic sentence structure
        sentences = sent_tokenize(output.text)
        if any(len(s) < 5 for s in sentences):
            issues.append("very_short_sentences")
        
        # Calculate base score
        base_score = 1.0 - (len(issues) * 0.1)
        
        return Score(value=max(0.0, base_score), issues=issues)
```

**When to use:** All outputs should pass grammar checks. Use as gate before other evaluations.

### Specificity Score

Measures concrete detail vs. generic hand-waving.

**What it checks:**
- Presence of specific entities (names, numbers, dates)
- Concrete examples vs. vague statements
- Actionable content depth

**Heuristics:**

| Pattern | Score Impact |
|---------|---------------|
| Numbers/dates (+0.15) | Specific temporal or quantitative info |
| Named entities (+0.10) | People, places, organizations |
| Verbs vs. adjectives (+0.10) | Action-oriented content |
| Generic phrases (-0.10) | "some things", "various aspects" |
| Template phrases (-0.15) | "in conclusion", "it's important to note" |

**Implementation:**

```python
class SpecificityScorer:
    async def score(self, output: ModelOutput) -> Score:
        text = output.text.lower()
        score = 0.5  # Base score
        
        # Bonus: Specific indicators
        if any(char.isdigit() for char in text):
            score += 0.15
        
        if re.search(r'\b(demonstrates|shows|results|data)\b', text):
            score += 0.10
        
        # Penalty: Generic fillers
        generic_patterns = [
            r'\bsome\s+\w+',
            r'\bvarious\s+\w+',
            r'\bcertain\s+\w+',
        ]
        for pattern in generic_patterns:
            if re.search(pattern, text):
                score -= 0.10
        
        return Score(value=min(1.0, max(0.0, score)), details=self.analyze(text))
```

**When to use:** Customer-facing outputs, technical documentation, instructional content.

### Claim Extraction

Identifies factual statements that could be verified.

**What it extracts:**
- Factual assertions (`X is Y`, `X causes Y`)
- Quantitative claims (`X is 50%`, `costs $5`)
- Definitive statements without hedging

**Implementation:**

```python
class ClaimExtractor:
    async def extract(self, output: ModelOutput) -> list[Claim]:
        claims = []
        
        # Split into sentences
        for sentence in sent_tokenize(output.text):
            claim = self._parse_claim(sentence)
            if claim:
                claims.append(claim)
        
        return claims
    
    def _parse_claim(self, sentence: str) -> Claim | None:
        # Match factual patterns
        patterns = [
            r'(\w+)\s+is\s+(\w+)',           # X is Y
            r'(\w+)\s+causes\s+(\w+)',       # X causes Y
            r'(\w+)\s+has\s+(\d+)\s+(\w+)', # X has N Y
        ]
        
        for pattern in patterns:
            match = re.search(pattern, sentence, re.IGNORECASE)
            if match:
                return Claim(
                    text=sentence,
                    type=self._classify(match),
                    verified=False
                )
        
        return None
```

**Output:**

```python
Claim(
    text="Water boils at 100 degrees Celsius",
    type="quantitative",
    subject="water",
    predicate="boils at 100 degrees celsius",
    verified=False
)
```

**When to use:** Research summaries, factual Q&A, any output requiring accuracy.

### Confidence Score

Overall quality signal using multiple weak signals.

**What it measures:**
- Length appropriateness (not too short, not bloated)
- Structure presence (headers, lists)
- Repetition avoidance
- Edge indicator patterns

**Implementation:**

```python
class ConfidenceScorer:
    async def score(self, output: ModelOutput) -> Score:
        signals = []
        
        # Length check
        length = len(output.text)
        if 50 < length < 2000:
            signals.append(0.2)
        
        # Structure check
        if re.search(r'^##?\s+\w+', output.text, re.MULTILINE):
            signals.append(0.2)
        
        # No repetition
        words = output.text.lower().split()
        unique_ratio = len(set(words)) / len(words)
        signals.append(unique_ratio * 0.3)
        
        return Score(value=sum(signals), details={"signals": signals})
```

---

## Aggregating Scores

### Default Weights

```python
DEFAULT_WEIGHTS = {
    "grammar": 0.25,
    "specificity": 0.30,
    "claims": 0.25,
    "confidence": 0.20,
}

def aggregate(scores: dict[str, Score], weights: dict[str, float]) -> float:
    return sum(s.value * weights[k] for k, s in scores.items())
```

### Custom Weights

Different use cases need different priorities:

| Use Case | Grammar | Specificity | Claims | Confidence |
|----------|---------|-------------|--------|-------------|
| Chat/General | 0.20 | 0.25 | 0.25 | 0.30 |
| Technical Docs | 0.30 | 0.35 | 0.20 | 0.15 |
| Research | 0.15 | 0.20 | 0.45 | 0.20 |
| Creative | 0.10 | 0.40 | 0.20 | 0.30 |

---

## Human-in-the-Loop Scoring

### LLM-Assisted Evaluation

For complex edge cases, use the model itself to evaluate:

```python
class LLMGrader:
    async def grade(self, output: ModelOutput, criteria: str) -> Score:
        prompt = f"""Rate the following output on a scale of 0-1.

Criteria: {criteria}

Output:
{output.text}

Respond with only a number between 0 and 1."""
        
        response = await self.llm.generate(prompt)
        
        # Parse response
        try:
            score = float(response.text.strip())
            return Score(value=score / 100)
        except ValueError:
            return Score(value=0.5, issues=["parse_failed"])
```

### Calibration

Human corrections improve scoring:

```python
async def calibrate(scorer: Scorer, corrections: list[Correction]):
    """Adjust weights based on human feedback."""
    
    # Track false positives/negatives
    for correction in corrections:
        output = correction.original_output
        human_verdict = correction.verdict  # accept/reject
        
        # Get model scores
        scores = await scorer.score(output)
        
        # If human disagrees with model, adjust
        if human_verdict == "accept" and scores.value < 0.5:
            scorer.weight *= 1.1  # Increase weight
        
        if human_verdict == "reject" and scores.value > 0.7:
            scorer.weight *= 0.9  # Decrease weight
```

---

## Source Validation (Stub)

### Hook Interface

```python
class SourceValidator(Protocol):
    async def validate(self, claim: Claim) -> ValidationResult:
        """Verify a claim against known sources."""
    
    async def search(self, query: str) -> list[SourceResult]:
        """Search for sources matching query."""
```

### Mock Implementation

```python
class MockSourceValidator:
    """Stub for development - always returns unverified."""
    
    async def validate(self, claim: Claim) -> ValidationResult:
        return ValidationResult(
            verified=False,
            confidence=0.0,
            sources=[]
        )
    
    async def search(self, query: str) -> list[SourceResult]:
        return []
```

### Integration

```python
async def evaluate_with_sources(
    output: ModelOutput,
    engine: EvaluationEngine,
    validator: SourceValidator
) -> EvaluationResult:
    # Standard evaluation
    result = await engine.evaluate(output)
    
    # Extract and validate claims
    claims = await engine.claim_extractor.extract(output)
    
    validated_claims = []
    for claim in claims:
        validation = await validator.validate(claim)
        validated_claims.append((claim, validation))
    
    result.claim_validations = validated_claims
    
    return result
```

---

## Reporting

### Score Breakdown

```python
# Example output
{
    "final_score": 0.78,
    "dimensions": {
        "grammar": {
            "score": 0.92,
            "issues": []
        },
        "specificity": {
            "score": 0.71,
            "details": {
                "specific_entities": 5,
                "generic_phrases": 2,
                "numerical_references": 3
            }
        },
        "claims": {
            "score": 0.75,
            "extracted": [
                {
                    "text": "Water boils at 100°C",
                    "type": "quantitative",
                    "verified": False
                }
            ]
        },
        "confidence": {
            "score": 0.74,
            "details": {
                "signals": [0.2, 0.2, 0.34]
            }
        }
    },
    "threshold": 0.70,
    "route": "pass"
}
```

### Visualization

```
GRAMMAR     ████████████████████░░░░ 0.92
SPECIFICITY ██████████████░░░░░░░░░ 0.71
CLAIMS     ████████████████░░░░░░░░ 0.75
CONFIDENCE ███████████████░░░░░░░░░ 0.74
─────────────────────────────────────
FINAL      ███████████████░░░░░░░░░ 0.78 ▸ PASS
```