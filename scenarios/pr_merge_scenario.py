import asyncio
import json
from datetime import datetime
from typing import Dict, Any
from agents.system import AutoDeploySystem
from agents.memory import PersistentMemory

class PRMergeScenario:
    def __init__(self):
        self.system = AutoDeploySystem()
        self.memory = PersistentMemory()
        self.scenario_id = None
        self.websocket_clients = []
        
    async def execute_scenario(self, pr_data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute complete PR merge to deployment scenario"""
        self.scenario_id = f"pr-merge-{datetime.utcnow().timestamp()}"
        
        await self.broadcast_event({
            'type': 'scenario_started',
            'scenario_id': self.scenario_id,
            'pr_data': pr_data,
            'timestamp': datetime.utcnow().isoformat()
        })
        
        try:
            # Step 1: Planner detects and analyzes
            planner_result = await self.step_1_analyze_change(pr_data)
            
            # Step 2: Builder updates CI/CD if needed
            builder_result = await self.step_2_update_cicd(planner_result)
            
            # Step 3: Guardian security check
            guardian_result = await self.step_3_security_check(pr_data, builder_result)
            
            # Check for human approval if needed
            if guardian_result.get('requires_approval'):
                approval_result = await self.request_human_approval(guardian_result)
                if not approval_result.get('approved'):
                    return await self.abort_scenario('Human rejected deployment')
            
            # Step 4: Executor triggers pipeline
            executor_result = await self.step_4_execute_pipeline(pr_data)
            
            # Step 5: Coordinator summarizes
            summary = await self.step_5_generate_summary([
                planner_result, builder_result, guardian_result, executor_result
            ])
            
            await self.broadcast_event({
                'type': 'scenario_completed',
                'scenario_id': self.scenario_id,
                'summary': summary,
                'timestamp': datetime.utcnow().isoformat()
            })
            
            return {
                'status': 'success',
                'scenario_id': self.scenario_id,
                'steps': [planner_result, builder_result, guardian_result, executor_result],
                'summary': summary
            }
            
        except Exception as e:
            return await self.abort_scenario(str(e))
    
    async def step_1_analyze_change(self, pr_data: Dict[str, Any]) -> Dict[str, Any]:
        """Planner Agent analyzes repository changes"""
        await self.broadcast_event({
            'type': 'step_started',
            'step': 1,
            'agent': 'planner',
            'action': 'Analyzing repository changes',
            'timestamp': datetime.utcnow().isoformat()
        })
        
        result = await self.system.coordinator.execute_task_with_context('planner', {
            'type': 'analyze_pr_impact',
            'data': {
                'repo_url': pr_data['repository']['clone_url'],
                'branch': pr_data['head']['ref'],
                'changed_files': pr_data.get('changed_files', []),
                'commits': pr_data.get('commits', [])
            }
        })
        
        await self.broadcast_event({
            'type': 'step_completed',
            'step': 1,
            'agent': 'planner',
            'result': result,
            'timestamp': datetime.utcnow().isoformat()
        })
        
        return result
    
    async def step_2_update_cicd(self, planner_result: Dict[str, Any]) -> Dict[str, Any]:
        """Builder Agent updates CI/CD configuration if needed"""
        await self.broadcast_event({
            'type': 'step_started',
            'step': 2,
            'agent': 'builder',
            'action': 'Checking CI/CD configuration',
            'timestamp': datetime.utcnow().isoformat()
        })
        
        result = await self.system.coordinator.execute_task_with_context('builder', {
            'type': 'update_cicd_config',
            'data': {
                'analysis': planner_result,
                'pipeline_changes_needed': planner_result.get('pipeline_changes', [])
            }
        })
        
        await self.broadcast_event({
            'type': 'step_completed',
            'step': 2,
            'agent': 'builder',
            'result': result,
            'timestamp': datetime.utcnow().isoformat()
        })
        
        return result
    
    async def step_3_security_check(self, pr_data: Dict[str, Any], builder_result: Dict[str, Any]) -> Dict[str, Any]:
        """Guardian Agent performs security validation"""
        await self.broadcast_event({
            'type': 'step_started',
            'step': 3,
            'agent': 'guardian',
            'action': 'Performing security validation',
            'timestamp': datetime.utcnow().isoformat()
        })
        
        result = await self.system.coordinator.execute_task_with_context('guardian', {
            'type': 'validate_pr_security',
            'data': {
                'pr_data': pr_data,
                'builder_changes': builder_result,
                'changed_files': pr_data.get('changed_files', [])
            }
        })
        
        await self.broadcast_event({
            'type': 'step_completed',
            'step': 3,
            'agent': 'guardian',
            'result': result,
            'timestamp': datetime.utcnow().isoformat()
        })
        
        return result
    
    async def step_4_execute_pipeline(self, pr_data: Dict[str, Any]) -> Dict[str, Any]:
        """Executor Agent triggers and monitors pipeline"""
        await self.broadcast_event({
            'type': 'step_started',
            'step': 4,
            'agent': 'executor',
            'action': 'Triggering AWS CodePipeline',
            'timestamp': datetime.utcnow().isoformat()
        })
        
        result = await self.system.coordinator.execute_task_with_context('executor', {
            'type': 'trigger_pr_pipeline',
            'data': {
                'repository': pr_data['repository']['name'],
                'branch': pr_data['head']['ref'],
                'commit_sha': pr_data['head']['sha']
            }
        })
        
        # Monitor pipeline execution
        if result.get('status') == 'success':
            pipeline_id = result.get('pipeline_id')
            await self.monitor_pipeline_execution(pipeline_id)
        
        await self.broadcast_event({
            'type': 'step_completed',
            'step': 4,
            'agent': 'executor',
            'result': result,
            'timestamp': datetime.utcnow().isoformat()
        })
        
        return result
    
    async def step_5_generate_summary(self, step_results: list) -> Dict[str, Any]:
        """Coordinator generates comprehensive summary"""
        await self.broadcast_event({
            'type': 'summary_started',
            'agent': 'coordinator',
            'action': 'Generating deployment summary',
            'timestamp': datetime.utcnow().isoformat()
        })
        
        summary = await self.system.coordinator.summarize_workflow(self.scenario_id, [
            {'agent': 'planner', 'result': step_results[0]},
            {'agent': 'builder', 'result': step_results[1]},
            {'agent': 'guardian', 'result': step_results[2]},
            {'agent': 'executor', 'result': step_results[3]}
        ])
        
        # Log to CloudWatch
        await self.log_to_cloudwatch(summary)
        
        return summary
    
    async def request_human_approval(self, guardian_result: Dict[str, Any]) -> Dict[str, Any]:
        """Request human approval for risky deployments"""
        approval_request = {
            'type': 'approval_required',
            'scenario_id': self.scenario_id,
            'agent': 'guardian',
            'action': 'Deploy with security concerns',
            'description': f"Security validation found {len(guardian_result.get('violations', []))} issues that require human review.",
            'risks': guardian_result.get('violations', []),
            'timestamp': datetime.utcnow().isoformat()
        }
        
        await self.broadcast_event(approval_request)
        
        # Wait for human response (in real implementation, this would be event-driven)
        await asyncio.sleep(1)  # Simulate approval delay
        
        return {'approved': True, 'approver': 'human_operator'}
    
    async def monitor_pipeline_execution(self, pipeline_id: str):
        """Monitor pipeline execution and broadcast updates"""
        stages = ['Source', 'Build', 'Test', 'Deploy']
        
        for i, stage in enumerate(stages):
            await asyncio.sleep(2)  # Simulate stage execution time
            
            await self.broadcast_event({
                'type': 'pipeline_update',
                'pipeline_id': pipeline_id,
                'stage': stage,
                'status': 'in_progress' if i < len(stages) - 1 else 'completed',
                'timestamp': datetime.utcnow().isoformat()
            })
    
    async def abort_scenario(self, reason: str) -> Dict[str, Any]:
        """Abort scenario execution"""
        await self.broadcast_event({
            'type': 'scenario_aborted',
            'scenario_id': self.scenario_id,
            'reason': reason,
            'timestamp': datetime.utcnow().isoformat()
        })
        
        return {
            'status': 'aborted',
            'scenario_id': self.scenario_id,
            'reason': reason
        }
    
    async def broadcast_event(self, event: Dict[str, Any]):
        """Broadcast event to all connected WebSocket clients"""
        event_json = json.dumps(event)
        
        # Log to coordinator
        await self.system.coordinator.log_action('scenario', 'broadcast_event', event)
        
        # Broadcast to WebSocket clients (simulated)
        print(f"📡 Broadcasting: {event_json}")
        
        # In real implementation, send to actual WebSocket clients
        for client in self.websocket_clients:
            try:
                await client.send(event_json)
            except Exception:
                continue
    
    async def log_to_cloudwatch(self, summary: Dict[str, Any]):
        """Log scenario summary to CloudWatch"""
        log_entry = {
            'scenario_id': self.scenario_id,
            'timestamp': datetime.utcnow().isoformat(),
            'summary': summary,
            'log_level': 'INFO'
        }
        
        # Use the log tool from MCP server
        await self.system.agents['guardian'].memory.log_tool.send_log(
            'autodeploy-scenarios',
            log_entry
        )
