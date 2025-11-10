import asyncio
import json
from datetime import datetime
from typing import Dict, Any, Optional
from agents.strand_system import AutoDeployStrandSystem

class DeploymentTargetScenario:
    """Scenario where agent asks user to select deployment target"""
    
    def __init__(self):
        self.system = AutoDeployStrandSystem()
        self.deployment_targets = {
            'ec2': {
                'name': 'Amazon EC2',
                'description': 'Virtual servers with full control',
                'best_for': 'Legacy applications, custom configurations',
                'cost': 'Medium',
                'complexity': 'High'
            },
            'lambda': {
                'name': 'AWS Lambda',
                'description': 'Serverless functions',
                'best_for': 'Event-driven, microservices, APIs',
                'cost': 'Low',
                'complexity': 'Low'
            },
            'ecs-ec2': {
                'name': 'Amazon ECS on EC2',
                'description': 'Containerized apps on EC2 instances',
                'best_for': 'Containerized apps needing EC2 control',
                'cost': 'Medium',
                'complexity': 'Medium'
            },
            'ecs-fargate': {
                'name': 'Amazon ECS on Fargate',
                'description': 'Serverless containers',
                'best_for': 'Containerized apps without server management',
                'cost': 'Medium-High',
                'complexity': 'Low'
            },
            'kubernetes': {
                'name': 'Amazon EKS',
                'description': 'Managed Kubernetes service',
                'best_for': 'Complex microservices, multi-cloud',
                'cost': 'High',
                'complexity': 'High'
            }
        }
        
    async def execute_scenario(self, pr_data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute deployment scenario with target selection"""
        
        scenario_id = f"deploy-target-{datetime.utcnow().timestamp()}"
        
        print("🚀 Starting Deployment Target Selection Scenario")
        print("=" * 60)
        
        # Step 1: Planner analyzes the application
        print("\n📋 Step 1: Analyzing application characteristics...")
        analysis_result = await self.system.agents['planner'].analyze_pr_impact(pr_data)
        
        # Step 2: Agent recommends deployment targets
        recommendations = await self._get_deployment_recommendations(analysis_result, pr_data)
        
        # Step 3: Present options to user
        selected_target = await self._present_deployment_options(recommendations)
        
        if not selected_target:
            return {'status': 'cancelled', 'reason': 'No deployment target selected'}
        
        # Step 4: Configure deployment for selected target
        print(f"\n⚙️  Configuring deployment for {self.deployment_targets[selected_target]['name']}...")
        deployment_config = await self._configure_deployment(selected_target, analysis_result, pr_data)
        
        # Step 5: Security validation
        print("\n🛡️  Performing security validation...")
        security_result = await self.system.agents['guardian'].validate_pr_security(
            pr_data, deployment_config
        )
        
        if not security_result.get('approved', False):
            print("❌ Security validation failed!")
            return {
                'status': 'failed',
                'phase': 'security_validation',
                'violations': security_result.get('violations', [])
            }
        
        # Step 6: Execute deployment
        print(f"\n🚀 Deploying to {self.deployment_targets[selected_target]['name']}...")
        execution_result = await self._execute_deployment(selected_target, deployment_config, pr_data)
        
        return {
            'status': 'success',
            'scenario_id': scenario_id,
            'selected_target': selected_target,
            'deployment_config': deployment_config,
            'execution_result': execution_result
        }
    
    async def _get_deployment_recommendations(self, analysis_result: Dict[str, Any], pr_data: Dict[str, Any]) -> Dict[str, Any]:
        """Get AI recommendations for deployment targets"""
        
        changed_files = pr_data.get('changed_files', [])
        repo_context = analysis_result.get('repo_context', {})
        
        # Analyze application characteristics
        has_dockerfile = any('dockerfile' in f.lower() for f in changed_files)
        has_requirements = any('requirements' in f.lower() for f in changed_files)
        has_package_json = any('package.json' in f.lower() for f in changed_files)
        is_api = any('api' in f.lower() or 'server' in f.lower() for f in changed_files)
        is_frontend = any('react' in f.lower() or 'vue' in f.lower() or 'angular' in f.lower() for f in changed_files)
        
        recommendations = []
        
        # Lambda recommendation
        if is_api and not has_dockerfile and (has_requirements or has_package_json):
            recommendations.append({
                'target': 'lambda',
                'score': 90,
                'reason': 'API application perfect for serverless'
            })
        
        # ECS Fargate recommendation
        if has_dockerfile:
            recommendations.append({
                'target': 'ecs-fargate',
                'score': 85,
                'reason': 'Containerized application ideal for Fargate'
            })
        
        # EC2 recommendation
        if not has_dockerfile and not is_api:
            recommendations.append({
                'target': 'ec2',
                'score': 70,
                'reason': 'Traditional application deployment'
            })
        
        # ECS EC2 recommendation
        if has_dockerfile and is_api:
            recommendations.append({
                'target': 'ecs-ec2',
                'score': 75,
                'reason': 'Containerized API with EC2 control'
            })
        
        # Kubernetes recommendation
        if has_dockerfile and len(changed_files) > 10:
            recommendations.append({
                'target': 'kubernetes',
                'score': 80,
                'reason': 'Complex microservices architecture'
            })
        
        # Sort by score
        recommendations.sort(key=lambda x: x['score'], reverse=True)
        
        return {
            'recommendations': recommendations[:3],  # Top 3 recommendations
            'analysis': {
                'has_dockerfile': has_dockerfile,
                'is_api': is_api,
                'is_frontend': is_frontend,
                'complexity': 'high' if len(changed_files) > 10 else 'medium' if len(changed_files) > 5 else 'low'
            }
        }
    
    async def _present_deployment_options(self, recommendations: Dict[str, Any]) -> Optional[str]:
        """Present deployment options to user and get selection"""
        
        print("\n🎯 DEPLOYMENT TARGET SELECTION")
        print("=" * 40)
        
        print("\n🤖 AI Recommendations based on your application:")
        for i, rec in enumerate(recommendations['recommendations'], 1):
            target_info = self.deployment_targets[rec['target']]
            print(f"\n{i}. {target_info['name']} (Score: {rec['score']}/100)")
            print(f"   📝 {target_info['description']}")
            print(f"   ✨ Best for: {target_info['best_for']}")
            print(f"   💰 Cost: {target_info['cost']} | 🔧 Complexity: {target_info['complexity']}")
            print(f"   🎯 Why: {rec['reason']}")
        
        print("\n📋 All Available Options:")
        options = list(self.deployment_targets.keys())
        for i, target in enumerate(options, 1):
            target_info = self.deployment_targets[target]
            recommended = "⭐ RECOMMENDED" if any(r['target'] == target for r in recommendations['recommendations']) else ""
            print(f"{i}. {target_info['name']} {recommended}")
        
        print("\n" + "=" * 40)
        
        # Get user input
        while True:
            try:
                choice = input(f"\nSelect deployment target (1-{len(options)}) or 'q' to quit: ").strip()
                
                if choice.lower() == 'q':
                    return None
                
                choice_num = int(choice)
                if 1 <= choice_num <= len(options):
                    selected_target = options[choice_num - 1]
                    target_info = self.deployment_targets[selected_target]
                    
                    print(f"\n✅ Selected: {target_info['name']}")
                    print(f"📝 {target_info['description']}")
                    
                    confirm = input("Confirm selection? (y/n): ").strip().lower()
                    if confirm == 'y':
                        return selected_target
                else:
                    print("❌ Invalid selection. Please try again.")
                    
            except ValueError:
                print("❌ Please enter a valid number.")
            except KeyboardInterrupt:
                print("\n\n👋 Deployment cancelled by user.")
                return None
    
    async def _configure_deployment(self, target: str, analysis_result: Dict[str, Any], pr_data: Dict[str, Any]) -> Dict[str, Any]:
        """Configure deployment based on selected target"""
        
        base_config = {
            'target': target,
            'repository': pr_data.get('repository', {}).get('name'),
            'branch': pr_data.get('head', {}).get('ref'),
            'commit_sha': pr_data.get('head', {}).get('sha')
        }
        
        if target == 'lambda':
            return {
                **base_config,
                'runtime': 'python3.11',
                'handler': 'main.handler',
                'memory': 512,
                'timeout': 30,
                'environment_variables': {
                    'ENV': 'production'
                }
            }
        
        elif target == 'ecs-fargate':
            return {
                **base_config,
                'cpu': 512,
                'memory': 1024,
                'desired_count': 2,
                'port': 8000,
                'health_check_path': '/health'
            }
        
        elif target == 'ecs-ec2':
            return {
                **base_config,
                'instance_type': 't3.medium',
                'desired_capacity': 2,
                'port': 8000,
                'health_check_path': '/health'
            }
        
        elif target == 'ec2':
            return {
                **base_config,
                'instance_type': 't3.medium',
                'ami_id': 'ami-0abcdef1234567890',
                'security_groups': ['default'],
                'key_pair': 'my-key-pair'
            }
        
        elif target == 'kubernetes':
            return {
                **base_config,
                'cluster_name': 'autodeploy-cluster',
                'namespace': 'default',
                'replicas': 3,
                'port': 8000,
                'service_type': 'LoadBalancer'
            }
        
        return base_config
    
    async def _execute_deployment(self, target: str, config: Dict[str, Any], pr_data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute deployment to selected target"""
        
        print(f"🔧 Configuring {self.deployment_targets[target]['name']} deployment...")
        
        # Use builder agent to create target-specific configurations
        builder_result = await self.system.agents['builder'].update_cicd_config({
            'deployment_strategy': 'rolling',
            'target_platform': target,
            'deployment_config': config
        })
        
        # Use executor agent to deploy
        executor_result = await self.system.agents['executor'].trigger_pr_pipeline(
            pr_data, {'approved': True}
        )
        
        return {
            'target': target,
            'config': config,
            'builder_result': builder_result,
            'executor_result': executor_result,
            'deployment_url': self._get_deployment_url(target, config)
        }
    
    def _get_deployment_url(self, target: str, config: Dict[str, Any]) -> str:
        """Generate deployment URL based on target"""
        
        if target == 'lambda':
            return f"https://lambda.{config.get('region', 'us-east-1')}.amazonaws.com/function/{config['repository']}"
        elif target in ['ecs-fargate', 'ecs-ec2']:
            return f"https://{config['repository']}.{config.get('region', 'us-east-1')}.elb.amazonaws.com"
        elif target == 'ec2':
            return f"http://ec2-instance.{config.get('region', 'us-east-1')}.compute.amazonaws.com"
        elif target == 'kubernetes':
            return f"https://{config['repository']}.k8s.{config.get('region', 'us-east-1')}.amazonaws.com"
        
        return "Deployment URL will be available after deployment completes"

# Example usage
async def main():
    """Run deployment target selection scenario"""
    
    scenario = DeploymentTargetScenario()
    
    # Example PR data
    pr_data = {
        'repository': {'name': 'my-api-app', 'clone_url': 'https://github.com/user/my-api-app'},
        'head': {'ref': 'main', 'sha': 'abc123'},
        'changed_files': [
            'main.py',
            'requirements.txt', 
            'Dockerfile',
            'api/routes.py',
            'tests/test_api.py'
        ],
        'commits': [{'sha': 'abc123', 'message': 'Add new API endpoints'}]
    }
    
    result = await scenario.execute_scenario(pr_data)
    
    print("\n" + "=" * 60)
    print("📊 DEPLOYMENT SCENARIO RESULTS")
    print("=" * 60)
    
    if result['status'] == 'success':
        print(f"✅ Successfully deployed to {result['selected_target']}")
        print(f"🌐 Deployment URL: {result['execution_result']['deployment_url']}")
    else:
        print(f"❌ Deployment failed: {result.get('reason', 'Unknown error')}")

if __name__ == "__main__":
    asyncio.run(main())
