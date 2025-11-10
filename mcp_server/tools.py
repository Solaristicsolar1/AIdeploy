import boto3
import requests
import json
from datetime import datetime
from typing import Dict, Any
from .schemas import AWSParams, GitHubParams, PipelineParams, LogParams
from .auth import is_whitelisted_domain
from fastapi import HTTPException
import os

class AWSTool:
    def __init__(self):
        self.session = boto3.Session()
    
    async def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute AWS service operations"""
        aws_params = AWSParams(**params)
        
        try:
            client = self.session.client(aws_params.service, region_name=aws_params.region)
            operation = getattr(client, aws_params.operation)
            result = operation(**aws_params.parameters)
            
            # Convert datetime objects to strings for JSON serialization
            return self._serialize_response(result)
            
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"AWS operation failed: {str(e)}")
    
    def _serialize_response(self, obj):
        """Convert AWS response to JSON serializable format"""
        if isinstance(obj, dict):
            return {k: self._serialize_response(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._serialize_response(item) for item in obj]
        elif isinstance(obj, datetime):
            return obj.isoformat()
        else:
            return obj

class GitHubTool:
    def __init__(self):
        self.base_url = "https://api.github.com"
        self.token = os.getenv("GITHUB_TOKEN")
    
    async def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute GitHub operations"""
        github_params = GitHubParams(**params)
        
        if not is_whitelisted_domain(self.base_url):
            raise HTTPException(status_code=403, detail="Domain not whitelisted")
        
        headers = {
            "Authorization": f"token {self.token}",
            "Accept": "application/vnd.github.v3+json"
        }
        
        if github_params.action == "commits":
            return await self._get_commits(github_params.repo, github_params.parameters, headers)
        elif github_params.action == "pulls":
            return await self._get_pull_requests(github_params.repo, github_params.parameters, headers)
        elif github_params.action == "workflows":
            return await self._get_workflows(github_params.repo, github_params.parameters, headers)
        else:
            raise HTTPException(status_code=400, detail="Invalid GitHub action")
    
    async def _get_commits(self, repo: str, params: Dict, headers: Dict) -> Dict[str, Any]:
        """Get repository commits"""
        url = f"{self.base_url}/repos/{repo}/commits"
        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()
        return {"commits": response.json()}
    
    async def _get_pull_requests(self, repo: str, params: Dict, headers: Dict) -> Dict[str, Any]:
        """Get repository pull requests"""
        url = f"{self.base_url}/repos/{repo}/pulls"
        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()
        return {"pull_requests": response.json()}
    
    async def _get_workflows(self, repo: str, params: Dict, headers: Dict) -> Dict[str, Any]:
        """Get repository workflows"""
        url = f"{self.base_url}/repos/{repo}/actions/workflows"
        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()
        return {"workflows": response.json()}

class PipelineTool:
    def __init__(self):
        self.client = boto3.client('codepipeline')
    
    async def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute CodePipeline operations"""
        pipeline_params = PipelineParams(**params)
        
        try:
            if pipeline_params.action == "start":
                return await self._start_pipeline(pipeline_params.pipeline_name)
            elif pipeline_params.action == "stop":
                return await self._stop_pipeline(pipeline_params.pipeline_name)
            elif pipeline_params.action == "status":
                return await self._get_pipeline_status(pipeline_params.pipeline_name)
            else:
                raise HTTPException(status_code=400, detail="Invalid pipeline action")
                
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Pipeline operation failed: {str(e)}")
    
    async def _start_pipeline(self, pipeline_name: str) -> Dict[str, Any]:
        """Start pipeline execution"""
        response = self.client.start_pipeline_execution(name=pipeline_name)
        return {
            "pipeline_name": pipeline_name,
            "execution_id": response["pipelineExecutionId"],
            "status": "started"
        }
    
    async def _stop_pipeline(self, pipeline_name: str) -> Dict[str, Any]:
        """Stop pipeline execution"""
        # Get current execution
        executions = self.client.list_pipeline_executions(pipelineName=pipeline_name)
        if executions["pipelineExecutionSummaries"]:
            execution_id = executions["pipelineExecutionSummaries"][0]["pipelineExecutionId"]
            self.client.stop_pipeline_execution(
                pipelineName=pipeline_name,
                pipelineExecutionId=execution_id
            )
            return {
                "pipeline_name": pipeline_name,
                "execution_id": execution_id,
                "status": "stopped"
            }
        return {"pipeline_name": pipeline_name, "status": "no_active_execution"}
    
    async def _get_pipeline_status(self, pipeline_name: str) -> Dict[str, Any]:
        """Get pipeline status"""
        pipeline = self.client.get_pipeline_state(name=pipeline_name)
        executions = self.client.list_pipeline_executions(pipelineName=pipeline_name, maxResults=1)
        
        current_execution = None
        if executions["pipelineExecutionSummaries"]:
            current_execution = executions["pipelineExecutionSummaries"][0]
        
        return {
            "pipeline_name": pipeline_name,
            "pipeline_version": pipeline["pipelineVersion"],
            "current_execution": current_execution,
            "stage_states": pipeline["stageStates"]
        }

class LogTool:
    def __init__(self):
        self.client = boto3.client('logs')
    
    async def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Send structured logs to CloudWatch"""
        log_params = LogParams(**params)
        return await self.send_log(log_params.log_group, log_params.message, log_params.log_stream)
    
    async def send_log(self, log_group: str, message: Dict[str, Any], log_stream: str = None) -> Dict[str, Any]:
        """Send log message to CloudWatch"""
        try:
            if not log_stream:
                log_stream = f"mcp-server-{datetime.utcnow().strftime('%Y-%m-%d')}"
            
            # Ensure log group exists
            try:
                self.client.create_log_group(logGroupName=log_group)
            except self.client.exceptions.ResourceAlreadyExistsException:
                pass
            
            # Ensure log stream exists
            try:
                self.client.create_log_stream(logGroupName=log_group, logStreamName=log_stream)
            except self.client.exceptions.ResourceAlreadyExistsException:
                pass
            
            # Send log event
            log_event = {
                'timestamp': int(datetime.utcnow().timestamp() * 1000),
                'message': json.dumps(message)
            }
            
            self.client.put_log_events(
                logGroupName=log_group,
                logStreamName=log_stream,
                logEvents=[log_event]
            )
            
            return {
                "log_group": log_group,
                "log_stream": log_stream,
                "status": "sent",
                "timestamp": log_event['timestamp']
            }
            
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Log operation failed: {str(e)}")
