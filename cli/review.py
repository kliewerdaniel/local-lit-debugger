import os
import sys
from pathlib import Path
import json
from datetime import datetime
import uuid


FAILURE_TYPES = [
    ("g", "grammar", "Syntactic errors, malformed text"),
    ("s", "specificity", "Too generic, lacks concrete details"),
    ("i", "inaccurate", "Factual errors"),
    ("h", "harmful", "Unsafe or inappropriate content"),
    ("o", "off_topic", "Doesn't address the prompt"),
    ("x", "other", "Miscellaneous"),
]


def load_config() -> dict:
    """Load configuration."""
    config_paths = [
        Path.cwd() / "litdebug.yaml",
        Path.home() / ".litdebug" / "config.yaml",
    ]
    
    for path in config_paths:
        if path.exists():
            import yaml
            with open(path) as f:
                return yaml.safe_load(f) or {}
    
    return {}


def print_evaluation_scores(scores: dict):
    """Print evaluation in readable format."""
    
    def bar(value: float, width: int = 16) -> str:
        filled = int(value * width)
        return "█" * filled + "░" * (width - filled)
    
    print("\nEVALUATION:")
    print(f"  Grammar:      {bar(scores.get('grammar', 0))} {scores.get('grammar', 0):.2f}")
    print(f"  Specificity: {bar(scores.get('specificity', 0))} {scores.get('specificity', 0):.2f}")
    print(f"  Claims:      {bar(scores.get('claims', 0))} {scores.get('claims', 0):.2f}")
    print(f"  Confidence: {bar(scores.get('confidence', 0))} {scores.get('confidence', 0):.2f}")
    print("  ─" * 18)
    print(f"  Final:       {bar(scores.get('final', 0))} {scores.get('final', 0):.2f}")
    print()


def get_verdict() -> str | None:
    """Get reviewer verdict from input."""
    
    print("Actions: [a]ccept, [r]eject, [e]dit, [q]uit")
    choice = input("> ").strip().lower()
    
    if choice == "a":
        return "accept"
    elif choice == "r":
        return "reject"
    elif choice == "e":
        return "edit"
    elif choice == "q":
        return "quit"
    
    return None


def get_failure_types() -> list[str]:
    """Get failure types when rejecting."""
    
    print("\nSelect failure types (comma-separated, or Enter for none):")
    for key, code, desc in FAILURE_TYPES:
        print(f"  [{key}] {code:12} - {desc}")
    
    choice = input("> ").strip().lower()
    
    if not choice:
        return []
    
    selected = []
    for key, code, desc in FAILURE_TYPES:
        if key in choice or code in choice:
            selected.append(code)
    
    return selected


def get_edit(original: str) -> str:
    """Get edited text from reviewer."""
    
    print("\n--- Current Output ---")
    print(original)
    print("--- End ---")
    print("\nEnter edited text (empty to keep original, 'c' to cancel):")
    
    new_text = input("> ").strip()
    
    if new_text.lower() == "c":
        return None
    
    return new_text or original


async def review_item(item: dict, output_path: Path) -> dict | None:
    """Review a single item."""
    
    print("\n" + "=" * 50)
    print("PROMPT:")
    print(item.get("prompt", ""))
    print("-" * 50)
    print("\nOUTPUT:")
    print(item.get("output_text", ""))
    print("-" * 50)
    
    print_evaluation_scores(item.get("scores", {}))
    
    verdict = get_verdict()
    if verdict == "quit" or verdict is None:
        return None
    
    feedback = {
        "feedback_id": str(uuid.uuid4()),
        "output_id": item.get("output_id"),
        "session_id": item.get("item_id"),
        "verdict": verdict,
        "timestamp": datetime.now().isoformat(),
    }
    
    if verdict == "reject":
        feedback["failure_types"] = get_failure_types()
    elif verdict == "edit":
        corrected = get_edit(item.get("output_text", ""))
        if corrected is None:
            print("Edit cancelled.")
            return None
        feedback["corrected_text"] = corrected if corrected != item.get("output_text") else None
        if feedback.get("corrected_text"):
            print("\nCorrection saved.")
    
    feedback_path = output_path / "feedback" / f"{item['item_id']}.json"
    feedback_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(feedback_path, "w") as f:
        json.dump(feedback, f, indent=2)
    
    correction_path = output_path / "corrections" / f"{item['item_id']}.json"
    correction_path.parent.mkdir(parents=True, exist_ok=True)
    
    correction = {
        "correction_id": str(uuid.uuid4()),
        "output_id": item.get("output_id"),
        "prompt_id": item.get("prompt_id", ""),
        "original_text": item.get("output_text", ""),
        "corrected_text": feedback.get("corrected_text", item.get("output_text", "")),
        "source": "reviewer_accepted" if verdict == "accept" else "reviewer_edited" if verdict == "edit" else "reviewer_rejected",
        "failure_types": feedback.get("failure_types", []),
        "original_scores": item.get("scores", {}),
        "feedback_id": feedback["feedback_id"],
        "timestamp": datetime.now().isoformat(),
    }
    
    with open(correction_path, "w") as f:
        json.dump(correction, f, indent=2)
    
    review_file = item.get("_review_file")
    if review_file and review_file.exists():
        review_file.unlink()
    
    status_map = {"accept": "accepted", "reject": "rejected", "edit": "edited"}
    print(f"\n✓ Marked as {status_map.get(verdict, verdict)}")
    
    return feedback