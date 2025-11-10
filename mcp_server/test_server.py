import pytest
import asyncio
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
import json
from main import app
from tools import AWSTool, GitHubTool, PipelineTool, LogTool

client = TestClient(app)

@pytest.fixture
def mock_jwt_secret():
    return "test-secret-key"

@pytest.fixture
def valid_jwt_token():
    from jose import jwt
    payload = {"user_id": "test-user", "exp": 9999999999}
    return jwt.encode(payload, "test-secret-key", algorithm="HS256")

class TestAuthentication:
    @patch('auth.get_jwt_secret')
    def test_valid_jwt_authentication(self, mock_secret, valid_jwt_token):
        mock_secret.return_value = "test-secret-key"
        
        headers = {"Authorization": f"Bearer {valid_jwt_token}"}
        response = client.post(
            "/tools/aws",
            json={"tool": "aws", "params": {"service": "s3", "operation": "list_buckets"}},
            headers=headers
        )
        assert response.status_code in [200, 400]  # 400 for missing AWS creds in test

    def test_missing_authentication(self):
        response = client.post(
            "/tools/aws",
            json={"tool": "aws", "params": {"service": "s3", "operation": "list_buckets"}}
        )
        assert response.status_code == 403

    def test_invalid_jwt_token(self):
        headers = {"Authorization": "Bearer invalid-token"}
        response = client.post(
            "/tools/aws",
            json={"tool": "aws", "params": {"service": "s3", "operation": "list_buckets"}},
            headers=headers
        )
        assert response.status_code == 401

class TestAWSTool:
    @pytest.mark.asyncio
    @patch('boto3.Session')
    async def test_aws_tool_execution(self, mock_session):
        mock_client = MagicMock()
        mock_client.list_buckets.return_value = {"Buckets": []}
        mock_session.return_value.client.return_value = mock_client
        
        aws_tool = AWSTool()
        result = await aws_tool.execute({
            "service": "s3",
            "operation": "list_buckets",
            "parameters": {}
        })
        
        assert "Buckets" in result
        mock_client.list_buckets.assert_called_once()

    @pytest.mark.asyncio
    async def test_aws_tool_invalid_service(self):
        aws_tool = AWSTool()
        
        with pytest.raises(Exception):
            await aws_tool.execute({
                "service": "invalid-service",
                "operation": "list_buckets",
                "parameters": {}
            })

class TestGitHubTool:
    @pytest.mark.asyncio
    @patch('requests.get')
    async def test_github_commits(self, mock_get):
        mock_response = MagicMock()
        mock_response.json.return_value = [{"sha": "abc123", "message": "test commit"}]
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response
        
        github_tool = GitHubTool()
        result = await github_tool.execute({
            "action": "commits",
            "repo": "owner/repo",
            "parameters": {}
        })
        
        assert "commits" in result
        assert len(result["commits"]) == 1

    @pytest.mark.asyncio
    async def test_github_invalid_action(self):
        github_tool = GitHubTool()
        
        with pytest.raises(Exception):
            await github_tool.execute({
                "action": "invalid-action",
                "repo": "owner/repo",
                "parameters": {}
            })

class TestPipelineTool:
    @pytest.mark.asyncio
    @patch('boto3.client')
    async def test_start_pipeline(self, mock_client):
        mock_codepipeline = MagicMock()
        mock_codepipeline.start_pipeline_execution.return_value = {
            "pipelineExecutionId": "exec-123"
        }
        mock_client.return_value = mock_codepipeline
        
        pipeline_tool = PipelineTool()
        result = await pipeline_tool.execute({
            "action": "start",
            "pipeline_name": "test-pipeline",
            "parameters": {}
        })
        
        assert result["status"] == "started"
        assert result["execution_id"] == "exec-123"

    @pytest.mark.asyncio
    @patch('boto3.client')
    async def test_pipeline_status(self, mock_client):
        mock_codepipeline = MagicMock()
        mock_codepipeline.get_pipeline_state.return_value = {
            "pipelineVersion": 1,
            "stageStates": []
        }
        mock_codepipeline.list_pipeline_executions.return_value = {
            "pipelineExecutionSummaries": []
        }
        mock_client.return_value = mock_codepipeline
        
        pipeline_tool = PipelineTool()
        result = await pipeline_tool.execute({
            "action": "status",
            "pipeline_name": "test-pipeline",
            "parameters": {}
        })
        
        assert "pipeline_version" in result
        assert "stage_states" in result

class TestLogTool:
    @pytest.mark.asyncio
    @patch('boto3.client')
    async def test_send_log(self, mock_client):
        mock_logs = MagicMock()
        mock_logs.create_log_group.side_effect = Exception("ResourceAlreadyExistsException")
        mock_logs.create_log_stream.side_effect = Exception("ResourceAlreadyExistsException")
        mock_logs.put_log_events.return_value = {}
        mock_client.return_value = mock_logs
        
        log_tool = LogTool()
        result = await log_tool.send_log("test-group", {"message": "test"})
        
        assert result["status"] == "sent"
        assert result["log_group"] == "test-group"

class TestSchemaValidation:
    @patch('auth.get_jwt_secret')
    def test_invalid_request_schema(self, mock_secret, valid_jwt_token):
        mock_secret.return_value = "test-secret-key"
        
        headers = {"Authorization": f"Bearer {valid_jwt_token}"}
        response = client.post(
            "/tools/aws",
            json={"invalid": "schema"},
            headers=headers
        )
        assert response.status_code == 422

    @patch('auth.get_jwt_secret')
    def test_missing_required_fields(self, mock_secret, valid_jwt_token):
        mock_secret.return_value = "test-secret-key"
        
        headers = {"Authorization": f"Bearer {valid_jwt_token}"}
        response = client.post(
            "/tools/aws",
            json={"tool": "aws", "params": {"service": "s3"}},  # missing operation
            headers=headers
        )
        assert response.status_code == 400

class TestHealthCheck:
    def test_health_endpoint(self):
        response = client.get("/health")
        assert response.status_code == 200
        assert "status" in response.json()
        assert response.json()["status"] == "healthy"

if __name__ == "__main__":
    pytest.main([__file__])
