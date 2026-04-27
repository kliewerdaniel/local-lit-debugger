from enum import Enum
from dataclasses import dataclass


class RouteDecision(str, Enum):
    PASS = "pass"
    ESCALATE = "escalate"
    STORE = "store"


@dataclass
class RouteResult:
    decision: RouteDecision
    reason: str
    score: float = 0.0


class Router:
    """Base router class."""
    
    def decide(self, evaluation_result) -> RouteResult:
        """Determine routing decision based on evaluation."""
        raise NotImplementedError


class ThresholdRouter(Router):
    """Simple threshold-based routing."""
    
    def __init__(
        self,
        threshold: float = 0.7,
        escalate_categories: list[str] = None,
    ):
        self.threshold = threshold
        self.escalate_categories = escalate_categories or []
    
    def decide(self, evaluation_result) -> RouteResult:
        """Route based on threshold."""
        score = evaluation_result.final
        
        if score >= self.threshold:
            return RouteResult(
                decision=RouteDecision.PASS,
                reason=f"Score {score:.2f} >= threshold {self.threshold}",
                score=score,
            )
        else:
            return RouteResult(
                decision=RouteDecision.ESCALATE,
                reason=f"Score {score:.2f} < threshold {self.threshold}",
                score=score,
            )


class WeightedDimensionRouter(Router):
    """Route based on specific dimensions."""
    
    def __init__(
        self,
        dimension_thresholds: dict[str, float] = None,
    ):
        self.dimension_thresholds = dimension_thresholds or {
            "grammar": 0.6,
            "specificity": 0.5,
            "claims": 0.5,
            "confidence": 0.5,
        }
    
    def decide(self, evaluation_result) -> RouteResult:
        """Route based on dimension thresholds."""
        failures = []
        
        for dim, threshold in self.dimension_thresholds.items():
            value = getattr(evaluation_result, dim, None)
            if value is not None and value < threshold:
                failures.append(f"{dim}={value:.2f}<{threshold}")
        
        if failures:
            return RouteResult(
                decision=RouteDecision.ESCALATE,
                reason=f"Failed: {', '.join(failures)}",
                score=evaluation_result.final,
            )
        
        return RouteResult(
            decision=RouteDecision.PASS,
            reason="All dimensions passed",
            score=evaluation_result.final,
        )