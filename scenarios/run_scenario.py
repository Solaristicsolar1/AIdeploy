#!/usr/bin/env python3
import asyncio
import json
from datetime import datetime
from pr_merge_scenario import PRMergeScenario
from websocket_server import WebSocketServer, ScenarioWebSocketIntegration

async def simulate_github_pr_webhook():
    """Simulate GitHub PR merge webhook payload"""
    return {
        "action": "closed",
        "number": 42,
        "pull_request": {
            "merged": True,
            "head": {
                "ref": "feature/new-deployment-strategy",
                "sha": "abc123def456"
            },
            "base": {
                "ref": "main"
            }
        },
        "repository": {
            "name": "autodeploy-ai",
            "clone_url": "https://github.com/company/autodeploy-ai.git"
        },
        "changed_files": [
            "agents/planner.py",
            "infrastructure/lib/compute-stack.ts",
            "buildspec.yml",
            "tests/test_planner.py"
        ],
        "commits": [
            {
                "sha": "abc123def456",
                "message": "Add new deployment strategy with security enhancements"
            }
        ]
    }

async def run_complete_scenario():
    """Run the complete PR merge to deployment scenario"""
    print("🚀 Starting AutoDeploy AI Scenario Demo")
    print("=" * 50)
    
    # Start WebSocket server for dashboard
    ws_server = WebSocketServer(host="localhost", port=8765)
    server = await ws_server.start_server()
    
    # Create scenario integration
    scenario_integration = ScenarioWebSocketIntegration(ws_server)
    
    # Create PR merge scenario
    pr_scenario = PRMergeScenario()
    
    # Connect scenario to WebSocket for live updates
    pr_scenario.websocket_clients = [scenario_integration]
    
    # Override broadcast method to use WebSocket
    original_broadcast = pr_scenario.broadcast_event
    async def enhanced_broadcast(event):
        await original_broadcast(event)
        await scenario_integration.broadcast_scenario_event(event)
    
    pr_scenario.broadcast_event = enhanced_broadcast
    
    # Override approval request to use WebSocket
    original_approval = pr_scenario.request_human_approval
    async def enhanced_approval(guardian_result):
        approval_request = {
            'scenario_id': pr_scenario.scenario_id,
            'agent': 'guardian',
            'action': 'Deploy with security concerns',
            'description': f"Security validation found {len(guardian_result.get('violations', []))} issues that require human review.",
            'risks': guardian_result.get('violations', []),
            'timestamp': datetime.utcnow().isoformat()
        }
        
        return await scenario_integration.request_approval(approval_request)
    
    pr_scenario.request_human_approval = enhanced_approval
    
    try:
        print("\n📡 WebSocket server running on ws://localhost:8765")
        print("🌐 Open dashboard at http://localhost:3000 to view live updates")
        print("\n⏳ Waiting 5 seconds for dashboard connection...")
        await asyncio.sleep(5)
        
        # Simulate GitHub PR merge webhook
        print("\n📥 Simulating GitHub PR merge webhook...")
        pr_data = await simulate_github_pr_webhook()
        
        print(f"📋 PR #{pr_data['number']}: {pr_data['pull_request']['head']['ref']} → {pr_data['pull_request']['base']['ref']}")
        print(f"📁 Changed files: {len(pr_data['changed_files'])}")
        
        # Execute the complete scenario
        print("\n🤖 Starting autonomous agent workflow...")
        result = await pr_scenario.execute_scenario(pr_data)
        
        # Display results
        print("\n" + "=" * 50)
        print("📊 SCENARIO RESULTS")
        print("=" * 50)
        
        if result['status'] == 'success':
            print("✅ Deployment completed successfully!")
            print(f"🆔 Scenario ID: {result['scenario_id']}")
            
            summary = result.get('summary', {})
            print(f"📈 Success Rate: {summary.get('success_rate', 0):.1%}")
            print(f"⏱️  Total Steps: {summary.get('total_steps', 0)}")
            print(f"✅ Successful: {summary.get('successful_steps', 0)}")
            print(f"❌ Failed: {summary.get('failed_steps', 0)}")
            
            print("\n🎯 Key Outcomes:")
            for outcome in summary.get('key_outcomes', []):
                print(f"   • {outcome}")
                
        else:
            print(f"❌ Scenario failed: {result.get('reason', 'Unknown error')}")
        
        print(f"\n📝 Full results saved to scenario log")
        print(f"🔍 Check CloudWatch logs for detailed execution trace")
        
        # Keep server running for a bit to see final updates
        print(f"\n⏳ Keeping server running for 30 seconds to view final updates...")
        await asyncio.sleep(30)
        
    except KeyboardInterrupt:
        print("\n🛑 Scenario interrupted by user")
    except Exception as e:
        print(f"\n💥 Scenario failed with error: {e}")
    finally:
        print("\n🔌 Shutting down WebSocket server...")
        server.close()
        await server.wait_closed()
        print("✅ Scenario demo completed")

def print_scenario_overview():
    """Print scenario overview"""
    print("""
🎯 SCENARIO OVERVIEW
==================

This demo simulates a complete autonomous CI/CD workflow:

1️⃣  PLANNER AGENT
   • Detects PR merge to main branch
   • Analyzes changed files and impact
   • Determines deployment strategy

2️⃣  BUILDER AGENT  
   • Updates CI/CD configuration if needed
   • Generates deployment-specific buildspecs
   • Commits configuration changes

3️⃣  GUARDIAN AGENT
   • Performs security validation
   • Checks for policy violations
   • Requests human approval if needed

4️⃣  EXECUTOR AGENT
   • Triggers AWS CodePipeline
   • Monitors build progress in real-time
   • Handles failures and notifications

5️⃣  COORDINATOR
   • Orchestrates agent communication
   • Logs all activities to CloudWatch
   • Generates deployment summary

🌐 LIVE DASHBOARD
================
• Real-time agent status updates
• Interactive chat feed with agents  
• Pipeline visualization with progress
• Human approval system with one-click responses
• Complete audit trail and metrics

🔧 INTEGRATION POINTS
====================
• GitHub webhook simulation
• AWS CodePipeline integration
• CloudWatch logging
• WebSocket real-time updates
• Human-in-the-loop approvals
""")

if __name__ == "__main__":
    print_scenario_overview()
    
    try:
        asyncio.run(run_complete_scenario())
    except KeyboardInterrupt:
        print("\n👋 Demo terminated by user")
    except Exception as e:
        print(f"\n💥 Demo failed: {e}")
        import traceback
        traceback.print_exc()
