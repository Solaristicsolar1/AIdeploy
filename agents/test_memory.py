import pytest
import asyncio
from unittest.mock import patch, MagicMock
from memory import PersistentMemory
from base_agent import BaseAgent
from coordinator import CoordinatorAgent

class TestAgent(BaseAgent):
    async def execute_task(self, task):
        return {"status": "success", "task_type": task.get("type")}

@pytest.fixture
def mock_aws_resources():
    with patch('boto3.resource') as mock_resource, \
         patch('boto3.client') as mock_client, \
         patch('redis.Redis') as mock_redis:
        
        # Mock DynamoDB
        mock_table = MagicMock()
        mock_resource.return_value.Table.return_value = mock_table
        
        # Mock S3
        mock_s3 = MagicMock()
        mock_client.return_value = mock_s3
        
        # Mock Redis
        mock_redis_instance = MagicMock()
        mock_redis.return_value = mock_redis_instance
        
        yield {
            'dynamodb_table': mock_table,
            's3_client': mock_s3,
            'redis_client': mock_redis_instance
        }

class TestPersistentMemory:
    @pytest.mark.asyncio
    async def test_save_and_load_state(self, mock_aws_resources):
        memory = PersistentMemory()
        
        # Test data
        agent_id = "test-agent"
        context = {
            "small_data": "test value",
            "large_data": "x" * 15000  # Exceeds 10KB threshold
        }
        
        # Mock S3 put_object
        mock_aws_resources['s3_client'].put_object.return_value = {}
        
        # Save state
        timestamp = await memory.save_state(agent_id, context)
        
        # Verify DynamoDB put_item was called
        mock_aws_resources['dynamodb_table'].put_item.assert_called_once()
        
        # Verify S3 put_object was called for large data
        mock_aws_resources['s3_client'].put_object.assert_called_once()
        
        assert timestamp is not None

    @pytest.mark.asyncio
    async def test_load_state_from_cache(self, mock_aws_resources):
        memory = PersistentMemory()
        
        # Mock Redis cache hit
        cached_data = {
            "timestamp": "2023-01-01T00:00:00",
            "context": {"test": "value"},
            "s3_keys": []
        }
        mock_aws_resources['redis_client'].get.return_value = str(cached_data).replace("'", '"')
        
        # Load state
        result = await memory.load_state("test-agent")
        
        # Verify Redis was checked first
        mock_aws_resources['redis_client'].get.assert_called_once()

    @pytest.mark.asyncio
    async def test_summarize_state(self, mock_aws_resources):
        memory = PersistentMemory()
        
        # Mock DynamoDB query response
        mock_aws_resources['dynamodb_table'].query.return_value = {
            'Items': [
                {
                    'agent_id': 'test-agent',
                    'timestamp': '2023-01-01T00:00:00',
                    'context': {'action': 'test1'}
                },
                {
                    'agent_id': 'test-agent', 
                    'timestamp': '2023-01-01T01:00:00',
                    'context': {'action': 'test2'}
                }
            ]
        }
        
        # Generate summary
        summary = await memory.summarize_state("test-agent", 24)
        
        assert summary['agent_id'] == 'test-agent'
        assert summary['total_states'] == 2
        assert 'activity_summary' in summary

class TestBaseAgentMemory:
    @pytest.mark.asyncio
    async def test_agent_context_loading(self, mock_aws_resources):
        coordinator = CoordinatorAgent()
        agent = TestAgent("test-agent", coordinator)
        
        # Mock memory load_state
        with patch.object(agent.memory, 'load_state') as mock_load:
            mock_load.return_value = {"previous_task": "completed"}
            
            # Load context
            await agent.load_context()
            
            # Verify context was loaded
            assert agent.context_loaded is True
            assert "previous_task" in agent.state
            mock_load.assert_called_once_with("test-agent")

    @pytest.mark.asyncio
    async def test_agent_context_saving(self, mock_aws_resources):
        coordinator = CoordinatorAgent()
        agent = TestAgent("test-agent", coordinator)
        
        # Set some state
        agent.state = {"test_key": "test_value"}
        
        # Mock memory save_state
        with patch.object(agent.memory, 'save_state') as mock_save:
            mock_save.return_value = "timestamp-123"
            
            # Save context
            timestamp = await agent.save_context()
            
            # Verify context was saved
            assert timestamp == "timestamp-123"
            mock_save.assert_called_once_with("test-agent", agent.state)

    @pytest.mark.asyncio
    async def test_auto_save_on_important_state(self, mock_aws_resources):
        coordinator = CoordinatorAgent()
        agent = TestAgent("test-agent", coordinator)
        
        # Mock save_context
        with patch.object(agent, 'save_context') as mock_save:
            mock_save.return_value = "timestamp-123"
            
            # Update important state
            await agent.update_state("current_task", {"type": "test"})
            
            # Verify auto-save was triggered
            mock_save.assert_called_once()

class TestCoordinatorMemory:
    @pytest.mark.asyncio
    async def test_workflow_with_context(self, mock_aws_resources):
        coordinator = CoordinatorAgent()
        agent = TestAgent("test-agent", coordinator)
        coordinator.register_agent(agent)
        
        # Mock agent methods
        with patch.object(agent, 'load_context') as mock_load, \
             patch.object(agent, 'save_context') as mock_save:
            
            mock_load.return_value = None
            mock_save.return_value = "timestamp-123"
            
            # Execute task with context
            result = await coordinator.execute_task_with_context(
                "test-agent", 
                {"type": "test_task"}
            )
            
            # Verify context management
            mock_load.assert_called_once()
            mock_save.assert_called_once()
            assert result["status"] == "success"

    @pytest.mark.asyncio
    async def test_workflow_orchestration_with_memory(self, mock_aws_resources):
        coordinator = CoordinatorAgent()
        agent = TestAgent("test-agent", coordinator)
        coordinator.register_agent(agent)
        
        # Mock memory operations
        with patch.object(coordinator.memory, 'load_state') as mock_load, \
             patch.object(coordinator.memory, 'save_state') as mock_save, \
             patch.object(agent, 'load_context'), \
             patch.object(agent, 'save_context'):
            
            mock_load.return_value = {}
            mock_save.return_value = "timestamp-123"
            
            workflow_config = {
                'id': 'test-workflow',
                'steps': [
                    {
                        'agent': 'test-agent',
                        'task': {'type': 'test_task'}
                    }
                ]
            }
            
            # Execute workflow
            result = await coordinator.orchestrate_workflow(workflow_config)
            
            # Verify workflow completion
            assert result['workflow_id'] == 'test-workflow'
            assert len(result['results']) == 1
            assert 'summary' in result

if __name__ == "__main__":
    pytest.main([__file__])
