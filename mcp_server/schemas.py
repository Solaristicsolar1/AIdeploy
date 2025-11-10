from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, List

class MCPRequest(BaseModel):
    tool: str = Field(..., description="Tool name to execute")
    params: Dict[str, Any] = Field(..., description="Tool parameters")
    
class MCPResponse(BaseModel):
    success: bool
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None

class AWSParams(BaseModel):
    service: str = Field(..., description="AWS service name")
    operation: str = Field(..., description="AWS operation")
    parameters: Dict[str, Any] = Field(default_factory=dict)
    region: Optional[str] = Field(default="us-east-1")

class GitHubParams(BaseModel):
    action: str = Field(..., description="GitHub action: commits, pulls, workflows")
    repo: str = Field(..., description="Repository in format owner/repo")
    parameters: Dict[str, Any] = Field(default_factory=dict)

class PipelineParams(BaseModel):
    action: str = Field(..., description="Pipeline action: start, stop, status")
    pipeline_name: str = Field(..., description="CodePipeline name")
    parameters: Dict[str, Any] = Field(default_factory=dict)

class LogParams(BaseModel):
    log_group: str = Field(..., description="CloudWatch log group")
    log_stream: Optional[str] = Field(default=None)
    message: Dict[str, Any] = Field(..., description="Structured log message")
