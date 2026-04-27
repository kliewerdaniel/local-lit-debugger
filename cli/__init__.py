import asyncio
import json
import sys
from pathlib import Path

import click

from pipelines import LocalPipeline
from evaluation import EvaluationEngine
from routing import HumanReviewQueue
from cli.review import print_evaluation_scores, review_item


@click.group()
@click.version_option(version="0.1.0")
def cli():
    """Local Human-in-the-Loop LLM Debugger."""
    pass


@cli.command()
@click.option("--model", default="llama3", help="Model to use")
@click.option("--adapter", default="ollama", help="Adapter (ollama, llama.cpp)")
@click.option("--threshold", default=0.7, type=float, help="Confidence threshold")
@click.option("--system", default=None, help="System prompt")
def session(model: str, adapter: str, threshold: float, system: str):
    """Run an interactive debug session."""
    
    click.echo(f"Model: {model} (adapter: {adapter})")
    click.echo("Type 'q' to quit\n")
    
    pipeline = LocalPipeline(model=model, adapter=adapter)
    engine = EvaluationEngine()
    
    while True:
        try:
            prompt = click.prompt("Enter your prompt", prompt_suffix="\n> ")
        except click.Abort:
            break
        
        if prompt.lower() in ("q", "quit"):
            break
        
        click.echo("\n[Generating...]")
        
        result = asyncio.run(pipeline.run(prompt, system_prompt=system, threshold=threshold))
        
        click.echo("\n" + "=" * 50)
        click.echo("OUTPUT:")
        click.echo("-" * 50)
        click.echo(result.output.text)
        click.echo("=" * 50)
        
        scores_dict = {
            "grammar": result.evaluation.grammar,
            "specificity": result.evaluation.specificity,
            "claims": result.evaluation.claims,
            "confidence": result.evaluation.confidence,
            "final": result.evaluation.final,
        }
        
        print_evaluation_scores(scores_dict)
        
        if result.needs_review:
            click.echo("ROUTE: ESCALATE (human review required)")
        else:
            click.echo(f"ROUTE: PASS (delivered - score {result.evaluation.final:.2f})")
        
        click.echo()


@cli.command()
@click.option("--data-dir", default="./data", type=click.Path(), help="Data directory")
def pending(data_dir: str):
    """List pending review items."""
    
    queue = HumanReviewQueue(data_dir)
    items = queue.get_pending()
    
    if not items:
        click.echo("No pending items.")
        return
    
    click.echo(f"Found {len(items)} pending items:\n")
    
    for item in items:
        scores = item.scores
        click.echo(f"[{item.item_id}] Score: {scores.get('final', 0):.2f}")
        click.echo(f"  Output: {item.output_text[:100]}...")
        click.echo()


@cli.command()
@click.option("--data-dir", default="./data", type=click.Path(), help="Data directory")
def review(data_dir: str):
    """Review pending items."""
    
    data_path = Path(data_dir)
    queue_path = data_path / "review_queue"
    
    if not queue_path.exists():
        click.echo("No pending items to review.")
        return
    
    pending_files = sorted(queue_path.glob("*.json"), key=lambda p: p.stat().st_mtime)
    
    if not pending_files:
        click.echo("No pending items to review.")
        return
    
    for review_file in pending_files:
        with open(review_file) as f:
            item = json.load(f)
        
        item["_review_file"] = review_file
        
        result = asyncio.run(review_item(item, data_path))
        
        if result is None:
            click.echo("Review cancelled.")
            break


@cli.command()
@click.option("--model", default="llama3", help="Model to use")
def list_models(model: str):
    """List available local models."""
    
    from adapters import get_adapter
    
    adapter = get_adapter("ollama")
    models = asyncio.run(adapter.list_models())
    
    for m in models:
        click.echo(f"  {m}")


def main():
    cli()


if __name__ == "__main__":
    main()