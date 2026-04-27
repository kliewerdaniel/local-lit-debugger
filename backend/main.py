from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Local LLM Debugger API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.post("/debug")
async def debug_session(prompt: str, model: str = "llama3", threshold: float = 0.7):
    from pipelines import LocalPipeline
    from evaluation import EvaluationEngine
    from routing import ThresholdRouter
    
    pipeline = LocalPipeline(model=model, adapter="ollama")
    result = await pipeline.run(prompt, threshold=threshold)
    
    return {
        "output": result.output.text,
        "evaluation": {
            "grammar": result.evaluation.grammar,
            "specificity": result.evaluation.specificity,
            "claims": result.evaluation.claims,
            "confidence": result.evaluation.confidence,
            "final": result.evaluation.final,
        },
        "routing": result.routing.decision.value,
    }