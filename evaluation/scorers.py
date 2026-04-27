from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

import re


@dataclass
class Score:
    value: float
    issues: list[str] = None
    details: dict = None
    
    def __post_init__(self):
        if self.issues is None:
            self.issues = []
        if self.details is None:
            self.details = {}


class Scorer(ABC):
    """Base class for evaluation scorers."""
    
    name: str = "base"
    
    @abstractmethod
    async def score(self, text: str) -> Score:
        """Score the input text."""
        pass


class GrammarScorer(Scorer):
    """Score syntactic correctness."""
    
    name = "grammar"
    
    TRUNCATION_MARKERS = ("...", "…", "──", "___")
    SHORT_SENTENCE_THRESHOLD = 5
    
    async def score(self, text: str) -> Score:
        issues = []
        
        if not text or not text.strip():
            return Score(value=0.0, issues=["empty_output"])
        
        if text.strip()[-3:] in self.TRUNCATION_MARKERS:
            issues.append("possibly_truncated")
        
        sentences = re.split(r"[.!?]+", text)
        if sentences and any(len(s.strip()) < self.SHORT_SENTENCE_THRESHOLD for s in sentences if s.strip()):
            issues.append("very_short_sentences")
        
        if text.count("(") != text.count(")"):
            issues.append("mismatched_parentheses")
        
        base = max(0.0, 1.0 - (len(issues) * 0.15))
        
        return Score(value=base, issues=issues)


class SpecificityScorer(Scorer):
    """Score specificity and concreteness."""
    
    name = "specificity"
    
    async def score(self, text: str) -> Score:
        text_lower = text.lower()
        score = 0.5
        
        if any(c.isdigit() for c in text):
            score += 0.15
        
        if re.search(r"\b(demonstrates|shows|results|data|studies)\b", text_lower):
            score += 0.10
        
        if re.search(r"\b[A-Z][a-z]+\s+[A-Z][a-z]+\b", text):
            score += 0.10
        
        if re.search(r"\b\d+\s*(%|percent|degrees?|°C|F|celsius)\b", text_lower):
            score += 0.15
        
        generic_patterns = [
            (r"\bsome\s+\w+", -0.10),
            (r"\bvarious\s+\w+", -0.10),
            (r"\bcertain\s+\w+", -0.10),
            (r"\bthings\b", -0.10),
            (r"\bstuff\b", -0.10),
            (r"\bin\s+conclusion\b", -0.10),
            (r"\bit's\s+important\s+to\s+note\b", -0.10),
        ]
        
        for pattern, penalty in generic_patterns:
            if re.search(pattern, text_lower):
                score += penalty
        
        details = {
            "has_numbers": any(c.isdigit() for c in text),
            "has_entities": bool(re.search(r"\b[A-Z][a-z]+\s+[A-Z][a-z]+\b", text)),
            "has_data_refs": bool(re.search(r"\b(demonstrates|shows|data)\b", text_lower)),
        }
        
        return Score(
            value=max(0.0, min(1.0, score)),
            details=details,
        )


class ClaimsScorer(Scorer):
    """Score claim density and extraction."""
    
    name = "claims"
    
    DEFINITIVE_PATTERNS = [
        r"(\w+)\s+is\s+(\w+)",
        r"(\w+)\s+are\s+(\w+)",
        r"(\w+)\s+causes\s+(\w+)",
        r"(\w+)\s+has\s+\d+",
        r"(\w+)\s+equals?\s+\d+",
    ]
    
    async def score(self, text: str) -> Score:
        if not text:
            return Score(value=0.0)
        
        sentences = re.split(r"[.!?]+", text)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        claims = []
        for sentence in sentences:
            for pattern in self.DEFINITIVE_PATTERNS:
                if re.search(pattern, sentence, re.IGNORECASE):
                    claims.append(sentence)
                    break
        
        density = len(claims) / len(sentences) if sentences else 0.0
        mapped = min(1.0, density * 2)
        
        details = {
            "sentences": len(sentences),
            "claims_found": len(claims),
            "claim_texts": claims[:5],
        }
        
        return Score(value=mapped, details=details)


class ConfidenceScorer(Scorer):
    """Overall confidence via quality signals."""
    
    name = "confidence"
    
    async def score(self, text: str) -> Score:
        signals = []
        
        length = len(text)
        if 50 < length < 3000:
            signals.append(0.25)
        elif length < 50:
            signals.append(0.10)
        else:
            signals.append(0.15)
        
        if re.search(r"^##?\s+\w+", text, re.MULTILINE):
            signals.append(0.20)
        
        if re.search(r"^\s*[-*•]\s+", text, re.MULTILINE):
            signals.append(0.15)
        
        words = text.lower().split()
        if words:
            unique_ratio = len(set(words)) / len(words)
            signals.append(unique_ratio * 0.25)
        
        if not text.startswith(" ") and text[0].isupper():
            signals.append(0.10)
        
        total = sum(signals)
        
        return Score(
            value=min(1.0, total),
            details={"signals": signals, "word_count": len(words)},
        )