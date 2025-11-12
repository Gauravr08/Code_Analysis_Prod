"""
FastAPI Application with SSE Streaming Support
"""

import uuid
import time
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
project_root = Path(__file__).parent.parent.parent
env_path = project_root / '.env'
if env_path.exists():
    load_dotenv(env_path)
else:
    load_dotenv()

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse, JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, model_validator
from typing import Optional, Literal
import json
import asyncio
from sse_starlette.sse import EventSourceResponse

from src.graph.builder import compile_graph, get_checkpointer
from src.graph.state import AnalysisState
from src.config import Config
from src.utils.cache import get_cache_manager


app = FastAPI(title="Code Analyzer API", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global graph instance
_graph = None
_analysis_storage: dict[str, dict] = {}


class AnalyzeRequest(BaseModel):
    """Request model for analysis"""
    code: Optional[str] = None
    github_url: Optional[str] = None
    format: Literal["json", "markdown", "sarif"] = "json"
    model_choice: Literal["auto", "claude", "gpt5", "both"] = "auto"
    
    @model_validator(mode='after')
    def validate_input(self):
        """Ensure either code or github_url is provided, but not both"""
        if not self.code and not self.github_url:
            raise ValueError("Either 'code' or 'github_url' must be provided")
        if self.code and self.github_url:
            raise ValueError("Provide either 'code' or 'github_url', not both")
        return self


class AnalyzeResponse(BaseModel):
    """Response model for analysis"""
    analysis_id: str
    status: str
    message: str


def get_graph():
    """Get or create compiled graph"""
    global _graph
    if _graph is None:
        try:
            checkpointer = get_checkpointer()
            _graph = compile_graph(checkpointer)
        except Exception:
            # Fallback without checkpointing
            _graph = compile_graph(None)
    return _graph


@app.post("/api/analyze/snippet", response_model=AnalyzeResponse)
async def analyze_snippet(request: AnalyzeRequest, background_tasks: BackgroundTasks):
    """Analyze a code snippet"""
    if not request.code:
        raise HTTPException(status_code=400, detail="Code snippet is required")
    
    analysis_id = str(uuid.uuid4())
    
    # Check cache
    cache = get_cache_manager()
    # TODO: Calculate hash and check cache
    
    # Start analysis in background
    background_tasks.add_task(run_analysis, analysis_id, request.code, None, request.format, request.model_choice)
    
    return {
        "analysis_id": analysis_id,
        "status": "started",
        "message": "Analysis started"
    }


@app.post("/api/analyze/github", response_model=AnalyzeResponse)
async def analyze_github(request: AnalyzeRequest, background_tasks: BackgroundTasks):
    """Analyze a GitHub repository"""
    if not request.github_url:
        raise HTTPException(status_code=400, detail="GitHub URL is required")
    
    analysis_id = str(uuid.uuid4())
    
    # Start analysis in background
    background_tasks.add_task(run_analysis, analysis_id, None, request.github_url, request.format, request.model_choice)
    
    return {
        "analysis_id": analysis_id,
        "status": "started",
        "message": "Analysis started"
    }


@app.get("/api/analysis/{analysis_id}/stream")
async def stream_analysis(analysis_id: str):
    """Stream analysis progress via SSE"""
    async def event_generator():
        while True:
            if analysis_id in _analysis_storage:
                data = _analysis_storage[analysis_id]
                yield {
                    "event": "progress",
                    "data": json.dumps(data)
                }
                
                if data.get("status") in ["completed", "error"]:
                    break
            
            await asyncio.sleep(1)
    
    return EventSourceResponse(event_generator())


@app.get("/api/analysis/{analysis_id}")
async def get_analysis(analysis_id: str, format: Literal["json", "markdown", "sarif"] = "json"):
    """Get completed analysis result"""
    if analysis_id not in _analysis_storage:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    data = _analysis_storage[analysis_id]
    
    if data["status"] != "completed":
        return {"status": data["status"], "message": data.get("message", "Analysis in progress")}
    
    # Return in requested format
    if format == "json":
        return JSONResponse(content=data.get("report_json", {}))
    elif format == "markdown":
        return {"content": data.get("report_markdown", ""), "content_type": "text/markdown"}
    elif format == "sarif":
        return JSONResponse(content=data.get("report_sarif", {}))


def run_analysis(analysis_id: str, code: Optional[str], github_url: Optional[str], output_format: str, model_choice: str = "auto"):
    """Run analysis in background"""
    try:
        _analysis_storage[analysis_id] = {"status": "running", "progress": 0}
        
        # Prepare initial state
        initial_state: AnalysisState = {
            "raw_input": code or github_url or "",
            "input_type": "snippet" if code else "github_url",
            "validated": True,
            "error": None,
            "code_path": None,
            "cloned_repo_path": None,
            "file_hash": None,
            "complexity_score": 0.0,
            "model_choice": model_choice,
            "model_route": "claude",
            "analysis_tasks": [],
            "ast_data": None,
            "dependency_graph": None,
            "language": None,
            "file_structure": None,
            "security_issues": [],
            "quality_issues": [],
            "performance_issues": [],
            "architecture_issues": [],
            "dependency_issues": [],
            "aggregated_result": None,
            "report_json": None,
            "report_markdown": None,
            "report_sarif": None,
            "analysis_id": analysis_id,
            "start_time": time.time(),
            "end_time": None,
            "model_used": None,
            "files_analyzed": 0,
            "human_feedback": None,
            "requires_feedback": False
        }
        
        # Run graph
        graph = get_graph()
        config = {"configurable": {"thread_id": analysis_id}}
        
        # Define progress steps
        steps = [
            "input_parser",
            "code_fetcher", 
            "code_indexer",
            "router",
            "security_analyzer",
            "quality_analyzer",
            "performance_analyzer",
            "architecture_analyzer",
            "dependency_analyzer",
            "aggregator",
            "report_generator"
        ]
        total_steps = len(steps)
        
        final_state = None
        step_count = 0
        for state in graph.stream(initial_state, config):
            final_state = state
            step_count += 1
            # Update progress based on steps completed
            progress = min(int((step_count / total_steps) * 90), 90)
            _analysis_storage[analysis_id]["progress"] = progress
            _analysis_storage[analysis_id]["current_step"] = steps[min(step_count - 1, len(steps) - 1)] if step_count <= len(steps) else "finalizing"
        
        if final_state:
            final_node_state = list(final_state.values())[0] if final_state else {}
            _analysis_storage[analysis_id] = {
                "status": "completed",
                "progress": 100,
                "report_json": final_node_state.get("report_json"),
                "report_markdown": final_node_state.get("report_markdown"),
                "report_sarif": final_node_state.get("report_sarif")
            }
        else:
            _analysis_storage[analysis_id] = {
                "status": "error",
                "message": "Analysis failed"
            }
    except Exception as e:
        _analysis_storage[analysis_id] = {
            "status": "error",
            "message": str(e)
        }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "version": "1.0.0"}


# Serve static files
static_path = project_root / "static"
if static_path.exists():
    app.mount("/static", StaticFiles(directory=str(static_path)), name="static")
    
    @app.get("/")
    async def serve_index():
        """Serve the frontend"""
        index_path = static_path / "index.html"
        if index_path.exists():
            return FileResponse(str(index_path))
        return {"message": "Frontend not found. Please ensure static/index.html exists."}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

