from dataclasses import dataclass
from datetime import datetime
import uuid

from evaluation.scorers import Scorer, GrammarScorer, SpecificityScorer, ClaimsScorer, ConfidenceScorer


@dataclass
class EvaluationResult:
    output_id: str
    grammar: float
    specificity: float
    claims: float
    confidence: float
    final: float
    grammar_issues: list[str] = None
    specificity_details: dict = None
    claim_details: dict = None
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.grammar_issues is None:
            self.grammar_issues = []
        if self.specificity_details is None:
            self.specificity_details = {}
        if self.claim_details is None:
            self.claim_details = {}
        if self.timestamp is None:
            self.timestamp = datetime.now()


DEFAULT_WEIGHTS = {
    "grammar": 0.25,
    "specificity": 0.30,
    "claims": 0.25,
    "confidence": 0.20,
}


class EvaluationEngine:
    """Multi-dimensional evaluation engine."""
    
    def __init__(self, weights: dict[str, float] = None):
        self.weights = weights or DEFAULT_WEIGHTS.copy()
        self.scorers: dict[str, Scorer] = {
            "grammar": GrammarScorer(),
            "specificity": SpecificityScorer(),
            "claims": ClaimsScorer(),
            "confidence": ConfidenceScorer(),
        }
    
    async def evaluate(self, output) -> EvaluationResult:
        """Evaluate model output across all dimensions."""
        
        text = output.text if hasattr(output, "text") else str(output)
        output_id = output.output_id if hasattr(output, "output_id") else str(uuid.uuid4())
        
        grammar_score = await self.scorers["grammar"].score(text)
        specificity_score = await self.scorers["specificity"].score(text)
        claims_score = await self.scorers["claims"].score(text)
        confidence_score = await self.scorers["confidence"].score(text)
        
        final = (
            grammar_score.value * self.weights["grammar"]
            + specificity_score.value * self.weights["specificity"]
            + claims_score.value * self.weights["claims"]
            + confidence_score.value * self.weights["confidence"]
        )
        
        return EvaluationResult(
            output_id=output_id,
            grammar=grammar_score.value,
            specificity=specificity_score.value,
            claims=claims_score.value,
            confidence=confidence_score.value,
            final=final,
            grammar_issues=grammar_score.issues,
            specificity_details=specificity_score.details,
            claim_details=claims_score.details,
        )
    
    def score_bar(self, value: float, width: int = 20) -> str:
        """Generate ASCII bar chart."""
        filled = int(value * width)
        return "█" * filled + "░" * (width - filled)
    
    def format_result(self, result: EvaluationResult) -> str:
        """Format result for CLI display."""
        lines = [
            f"GRAMMAR     {self.score_bar(result.grammar)} {result.grammar:.2f}",
            f"SPECIFICITY {self.score_bar(result.specificity)} {result.specificity:.2f}",
            f"CLAIMS      {self.score_bar(result.claims)} {result.claims:.2f}",
            f"CONFIDENCE {self.score_bar(result.confidence)} {result.confidence:.2f}",
            "─" * 35,
            f"FINAL       {self.score_bar(result.final)} {result.final:.2f}",
        ]
        return "\n".join(lines)