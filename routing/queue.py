from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
import json
from typing import Literal
import uuid


@dataclass
class ReviewItem:
    """Item in human review queue."""
    item_id: str
    output_id: str
    prompt: str
    output_text: str
    scores: dict
    status: Literal["pending", "accepted", "rejected", "edited"] = "pending"
    failure_types: list[str] = field(default_factory=list)
    corrected_text: str | None = None
    reviewer_notes: str = ""
    reviewer_id: str = "anonymous"
    created_at: datetime = field(default_factory=datetime.now)
    resolved_at: datetime | None = None


class HumanReviewQueue:
    """Queue for human-in-the-loop review."""
    
    def __init__(self, data_dir: Path | str = None):
        self.data_dir = Path(data_dir or "./data/review_queue")
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        self._queue: dict[str, ReviewItem] = {}
        self._load_queue()
    
    def _load_queue(self):
        """Load pending items from disk."""
        for file in self.data_dir.glob("*.json"):
            try:
                with open(file) as f:
                    data = json.load(f)
                    if data.get("status") == "pending":
                        item = ReviewItem(**data)
                        self._queue[item.item_id] = item
            except Exception:
                pass
    
    def add(self, output_id: str, prompt: str, output_text: str, scores: dict) -> str:
        """Add item to review queue."""
        item_id = f"review_{uuid.uuid4().hex[:8]}"
        
        item = ReviewItem(
            item_id=item_id,
            output_id=output_id,
            prompt=prompt,
            output_text=output_text,
            scores=scores,
        )
        
        self._queue[item_id] = item
        self._save_item(item)
        
        return item_id
    
    def get(self, item_id: str) -> ReviewItem | None:
        """Get review item by ID."""
        return self._queue.get(item_id)
    
    def get_pending(self) -> list[ReviewItem]:
        """Get all pending items."""
        return [item for item in self._queue.values() if item.status == "pending"]
    
    def resolve(
        self,
        item_id: str,
        verdict: Literal["accept", "reject", "edit"],
        corrected_text: str | None = None,
        failure_types: list[str] = None,
        notes: str = "",
    ) -> ReviewItem | None:
        """Resolve a review item."""
        item = self._queue.get(item_id)
        if not item:
            return None
        
        item.status = verdict
        item.corrected_text = corrected_text or item.output_text
        if failure_types:
            item.failure_types = failure_types
        item.reviewer_notes = notes
        item.resolved_at = datetime.now()
        
        self._save_item(item)
        
        if item_id in self._queue:
            del self._queue[item_id]
        
        return item
    
    def _save_item(self, item: ReviewItem):
        """Save item to disk."""
        file = self.data_dir / f"{item.item_id}.json"
        with open(file, "w") as f:
            json.dump(
                {
                    **item.__dict__,
                    "created_at": item.created_at.isoformat(),
                    "resolved_at": item.resolved_at.isoformat() if item.resolved_at else None,
                },
                f,
                indent=2,
            )
    
    def list_resolved(self, limit: int = 100) -> list[ReviewItem]:
        """List resolved items."""
        resolved = []
        for file in sorted(self.data_dir.glob("*.json"), reverse=True)[:limit]:
            try:
                with open(file) as f:
                    data = json.load(f)
                    if data.get("status") != "pending":
                        resolved.append(ReviewItem(**data))
            except Exception:
                pass
        return resolved