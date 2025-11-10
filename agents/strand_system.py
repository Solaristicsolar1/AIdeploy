#!/usr/bin/env python3
import asyncio
from strand import AgentSystem, Workflow, Task
from strand.memory import SharedMemory
from strand.communication import MessageBus
from typing import Dict, Any
from datetime import datetime

from .strand_agents import (
    StrandPlannerAgent,
    StrandBuilderAgent, 
    StrandGuardianAgent,
    StrandExecutorAgent,
    StrandCoordinatorAgent
)

class AutoDeployStrandSystem:
    """AutoDeploy AI system powered by Strand Agentic AI"""
    
    def __init__(self):
        self.agent_system = AgentSystem(name="AutoDeploy-AI")
        self.shared_memory = SharedMemory(provider="dynamodb")
        self.message_bus = MessageBus()
        self.agents = {}
        self._initialize_agents()
        
    def _initialize_agents(self):
        """Initialize all agents using Strand framework"""
        
        # Create Strand-powered agents
        self.agents['planner'] = StrandPlannerAgent()
        self.agents['builder'] = StrandBuilderAgent()
        self.agents['guardian'] = StrandGuardianAgent()
        self.agents['executor'] = StrandExecutorAgent()
        self.agents['coordinator'] = StrandCoordinatorAgent()
        
        # Register agents with Strand system
        for agent in self.agents.values():
            self.agent_system.add_agent(agent)
            
        # Setup inter-agent communication
        self.message_bus.connect_agents(list(self.agents.values()))
    
    async def deploy_project(self, project_config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute deployment using Strand's workflow orchestration"""
        
        # Create Strand workflow
        workflow = Workflow(
            name="pr-deployment-workflow",
            description="Complete PR merge to deployment workflow"
        )
        
        # Define workflow steps using Strand's task dependencies
        analyze_task = Task(
            id="analyze-changes",
            agent=self.agents['planner'],
            action="analyze_pr_impact",
            data=project_config
        )
        
        build_task = Task(
            id="update-cicd",
            agent=self.agents['builder'],
            action="update_cicd_config",
            dependencies=["analyze-changes"]
        )
        
        validate_task = Task(
            id="security-validation",
            agent=self.agents['guardian'],
            action="validate_pr_security",
            dependencies=["update-cicd"]
        )
        
        execute_task = Task(
            id="trigger-pipeline",
            agent=self.agents['executor'],
            action="trigger_pr_pipeline",
            dependencies=["security-validation"]
        )
        
        coordinate_task = Task(
            id="coordinate-workflow",
            agent=self.agents['coordinator'],
            action="orchestrate_deployment_workflow",
            dependencies=["trigger-pipeline"]
        )
        
        # Add tasks to workflow
        workflow.add_task(analyze_task)
        workflow.add_task(build_task)
        workflow.add_task(validate_task)
        workflow.add_task(execute_task)
        workflow.add_task(coordinate_task)
        
        # Execute workflow with Strand's orchestration
        workflow_result = await self.agent_system.execute_workflow(workflow)
        
        return {
            'status': 'success' if workflow_result.success else 'failed',
            'workflow_id': workflow_result.workflow_id,
            'execution_time': workflow_result.execution_time,
            'results': workflow_result.task_results,
            'summary': workflow_result.summary
        }
    
    async def get_system_status(self) -> Dict[str, Any]:
        """Get system status using Strand's monitoring capabilities"""
        
        agent_statuses = {}
        
        for agent_id, agent in self.agents.items():
            status = await agent.get_status()
            agent_statuses[agent_id] = {
                'status': status.state,
                'memory_usage': status.memory_usage,
                'task_count': status.active_tasks,
                'last_activity': status.last_activity
            }
        
        # Get shared memory statistics
        memory_stats = await self.shared_memory.get_statistics()
        
        return {
            'system_status': 'active',
            'agents': agent_statuses,
            'shared_memory': memory_stats,
            'message_bus_status': self.message_bus.get_status(),
            'timestamp': datetime.utcnow().isoformat()
        }
    
    async def handle_approval_request(self, approval_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle human approval requests using Strand's approval system"""
        
        # Use Strand's built-in approval mechanism
        approval_task = Task(
            id=f"approval-{approval_data.get('scenario_id')}",
            agent=self.agents['guardian'],
            action="request_human_approval",
            data=approval_data,
            requires_human_approval=True
        )
        
        result = await self.agent_system.execute_task(approval_task)
        
        return {
            'approval_id': result.task_id,
            'status': result.status,
            'approved': result.data.get('approved', False),
            'approver': result.data.get('approver'),
            'timestamp': result.completion_time
        }
    
    async def get_agent_memory(self, agent_id: str, hours: int = 24) -> Dict[str, Any]:
        """Get agent memory using Strand's memory management"""
        
        if agent_id not in self.agents:
            return {'error': 'Agent not found'}
        
        agent = self.agents[agent_id]
        memory_data = await agent.memory.get_recent_memories(hours=hours)
        
        return {
            'agent_id': agent_id,
            'memory_entries': len(memory_data),
            'memories': memory_data,
            'memory_summary': await agent.memory.summarize_memories(memory_data)
        }
    
    async def cleanup_system_memory(self, days: int = 30) -> Dict[str, Any]:
        """Cleanup old memories using Strand's memory management"""
        
        cleanup_results = {}
        
        for agent_id, agent in self.agents.items():
            result = await agent.memory.cleanup_old_memories(days=days)
            cleanup_results[agent_id] = result
        
        # Cleanup shared memory
        shared_cleanup = await self.shared_memory.cleanup_old_data(days=days)
        cleanup_results['shared_memory'] = shared_cleanup
        
        return {
            'cleanup_results': cleanup_results,
            'total_cleaned': sum(r.get('cleaned_count', 0) for r in cleanup_results.values()),
            'timestamp': datetime.utcnow().isoformat()
        }

# Example usage with Strand integration
async def main():
    """Example of running AutoDeploy AI with Strand Agentic AI"""
    
    print("🚀 Starting AutoDeploy AI with Strand Agentic AI")
    
    # Initialize Strand-powered system
    system = AutoDeployStrandSystem()
    
    # Example PR data
    pr_data = {
        'repository': {'name': 'fastapi-app', 'clone_url': 'https://github.com/user/fastapi-app'},
        'head': {'ref': 'feature/new-deployment', 'sha': 'abc123'},
        'changed_files': ['agents/planner.py', 'infrastructure/compute-stack.ts'],
        'commits': [{'sha': 'abc123', 'message': 'Add new deployment strategy'}]
    }
    
    print("📋 Executing deployment workflow with Strand orchestration...")
    
    # Execute deployment using Strand's workflow system
    result = await system.deploy_project(pr_data)
    
    print(f"✅ Workflow completed: {result['status']}")
    print(f"🆔 Workflow ID: {result['workflow_id']}")
    print(f"⏱️  Execution time: {result['execution_time']}")
    
    # Get system status
    status = await system.get_system_status()
    print(f"\n📊 System Status:")
    for agent_id, agent_status in status['agents'].items():
        print(f"   {agent_id}: {agent_status['status']} ({agent_status['task_count']} tasks)")
    
    print(f"\n🧠 Shared Memory: {status['shared_memory']['total_entries']} entries")

if __name__ == "__main__":
    asyncio.run(main())
