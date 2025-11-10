from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, ValidationError
import boto3
import json
import logging
from datetime import datetime
from typing import Dict, Any, Optional
import os
from .auth import verify_jwt_token, verify_sigv4
from .tools import AWSTool, GitHubTool, PipelineTool, LogTool
from .schemas import MCPRequest, MCPResponse

app = FastAPI(title="Secure MCP Server", version="1.0.0")
security = HTTPBearer()

# Initialize tools
aws_tool = AWSTool()
github_tool = GitHubTool()
pipeline_tool = PipelineTool()
log_tool = LogTool()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def authenticate(request: Request, credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Authenticate requests via JWT or SigV4"""
    auth_header = request.headers.get("authorization", "")
    
    if auth_header.startswith("Bearer "):
        token = credentials.credentials
        return await verify_jwt_token(token)
    elif "AWS4-HMAC-SHA256" in auth_header:
        return await verify_sigv4(request)
    else:
        raise HTTPException(status_code=401, detail="Invalid authentication method")

async def log_request(request: Request, tool_name: str, params: Dict[str, Any]):
    """Log all requests to CloudWatch"""
    log_data = {
        "timestamp": datetime.utcnow().isoformat(),
        "tool": tool_name,
        "method": request.method,
        "path": str(request.url.path),
        "params": params,
        "client_ip": request.client.host
    }
    await log_tool.send_log("mcp_server_requests", log_data)

@app.post("/tools/aws")
async def aws_endpoint(
    request: MCPRequest,
    http_request: Request,
    user: Dict = Depends(authenticate)
):
    """AWS service access via boto3"""
    try:
        await log_request(http_request, "aws", request.params)
        result = await aws_tool.execute(request.params)
        return MCPResponse(success=True, data=result)
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"AWS tool error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.post("/tools/github")
async def github_endpoint(
    request: MCPRequest,
    http_request: Request,
    user: Dict = Depends(authenticate)
):
    """GitHub repository access"""
    try:
        await log_request(http_request, "github", request.params)
        result = await github_tool.execute(request.params)
        return MCPResponse(success=True, data=result)
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"GitHub tool error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.post("/tools/pipeline")
async def pipeline_endpoint(
    request: MCPRequest,
    http_request: Request,
    user: Dict = Depends(authenticate)
):
    """AWS CodePipeline management"""
    try:
        await log_request(http_request, "pipeline", request.params)
        result = await pipeline_tool.execute(request.params)
        return MCPResponse(success=True, data=result)
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Pipeline tool error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.post("/tools/log")
async def log_endpoint(
    request: MCPRequest,
    http_request: Request,
    user: Dict = Depends(authenticate)
):
    """Send structured logs to CloudWatch"""
    try:
        await log_request(http_request, "log", request.params)
        result = await log_tool.execute(request.params)
        return MCPResponse(success=True, data=result)
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Log tool error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
