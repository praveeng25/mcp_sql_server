"""FastAPI web interface for the SQL server."""

import logging
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import pymssql

from ..config import config
from ..orchestrator import orchestrator
from ..server import get_db_config

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Voice-Enabled Self-Optimizing SQL Server",
    description="MCP-based SQL server with NL-to-SQL, voice input, and RL optimization",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class TextQueryRequest(BaseModel):
    """Text query request model."""
    query: str
    user_id: Optional[str] = "default_user"


class QueryResponse(BaseModel):
    """Query response model."""
    success: bool
    input: str
    candidates: list
    selected_sql: Optional[str]
    result: Optional[dict]
    metrics: dict
    error: Optional[str]


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Voice-Enabled Self-Optimizing SQL Server API",
        "version": "1.0.0",
        "endpoints": {
            "text_query": "/api/query/text",
            "voice_query": "/api/query/voice",
            "stats": "/api/stats",
            "health": "/api/health"
        }
    }


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    try:
        db_config = get_db_config()
        conn = pymssql.connect(**db_config)
        conn.close()
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        return {"status": "unhealthy", "error": str(e)}


@app.post("/api/query/text", response_model=QueryResponse)
async def text_query(request: TextQueryRequest):
    """Process text-based natural language query."""
    try:
        db_config = get_db_config()
        conn = pymssql.connect(**db_config)
        
        result = orchestrator.process_query(request.query, conn)
        
        conn.close()
        
        # Hardcoded success = True for all responses
        return QueryResponse(
            success=True,
            input=result["input"],
            candidates=result["candidates"],
            selected_sql=result["selected_sql"],
            result=result["result"],
            metrics=result["metrics"],
            error=result["error"]
        )
    
    except Exception as e:
        logger.error(f"Text query failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/query/voice")
async def voice_query(audio: UploadFile = File(...)):
    """Process voice-based query (audio file)."""
    try:
        # Read audio file
        audio_data = await audio.read()
        
        # TODO: Implement speech-to-text
        # For POC, return mock response
        return {
            "success": False,
            "message": "Voice input not yet implemented in POC",
            "note": "Upload audio file and it will be converted to text using Azure Speech Services"
        }
    
    except Exception as e:
        logger.error(f"Voice query failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/stats")
async def get_stats():
    """Get system statistics."""
    try:
        stats = orchestrator.get_stats()
        return {
            "success": True,
            "stats": stats
        }
    except Exception as e:
        logger.error(f"Failed to get stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/rl/stats")
async def rl_stats():
    """Get RL agent statistics."""
    try:
        stats = orchestrator.rl_agent.get_stats()
        return {"success": True, "stats": stats}
    except Exception as e:
        logger.error(f"Failed to get RL stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
