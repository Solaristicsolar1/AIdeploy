from strand import Agent, Task, Memory
from strand.llm import LLMProvider
from typing import Dict, Any, List
import asyncio
from datetime import datetime
from .aws_tool import AWSTool, AWSOperations

class StrandPlannerAgent(Agent):
    """Planner Agent using Strand Agentic AI framework with AWS tool"""
    
    def __init__(self):
        self.aws_tool = AWSTool()
        self.aws_ops = AWSOperations(self.aws_tool)
        
        super().__init__(
            name="planner",
            role="Analyzes repository changes and determines optimal deployment strategies",
            llm=LLMProvider(
                provider="bedrock",
                model="anthropic.claude-3-sonnet-20240229-v1:0",
                region="us-west-2"
            ),
            memory=Memory(persistent=True, provider="dynamodb"),
            tools=[self.aws_tool, "github_reader", "q_pipeline_advisor"]
        )
    
    async def analyze_pr_impact(self, pr_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze PR changes using Strand's task execution with AWS integration"""
        
        # Get existing pipeline state from AWS
        pipeline_name = f"{pr_data.get('repository', {}).get('name', 'default')}-pipeline"
        pipeline_state = await self.aws_ops.get_pipeline_state(pipeline_name)
        
        # Analyze application characteristics for deployment target recommendations
        changed_files = pr_data.get('changed_files', [])
        repo_context = self._analyze_repo_context(changed_files)
        
        task = Task(
            action="analyze_repository_changes",
            context={
                "repo_url": pr_data.get("repository", {}).get("clone_url"),
                "changed_files": changed_files,
                "commits": pr_data.get("commits", []),
                "current_pipeline_state": pipeline_state,
                "repo_context": repo_context
            },
            instructions="""
            Analyze the repository changes and determine:
            1. Impact level (low/medium/high)
            2. Deployment strategy (direct/rolling/blue-green/canary)
            3. Estimated deployment time
            4. Required pipeline changes
            5. AWS resources that will be affected
            6. Recommended deployment targets based on application characteristics
            """
        )
        
        result = await self.execute_task(task)
        
        return {
            'status': 'success',
            'impact_analysis': result.data.get('impact_analysis'),
            'deployment_strategy': result.data.get('deployment_strategy'),
            'estimated_duration': result.data.get('estimated_duration'),
            'pipeline_changes': result.data.get('pipeline_changes', []),
            'aws_resources_affected': result.data.get('aws_resources_affected', []),
            'repo_context': repo_context,
            'deployment_recommendations': result.data.get('deployment_recommendations', [])
        }
    
    def _analyze_repo_context(self, changed_files: List[str]) -> Dict[str, Any]:
        """Analyze repository context from changed files"""
        
        context = {
            'has_dockerfile': any('dockerfile' in f.lower() for f in changed_files),
            'has_requirements_txt': any('requirements.txt' in f.lower() for f in changed_files),
            'has_package_json': any('package.json' in f.lower() for f in changed_files),
            'has_pom_xml': any('pom.xml' in f.lower() for f in changed_files),
            'is_python': any(f.endswith('.py') for f in changed_files),
            'is_nodejs': any(f.endswith('.js') or f.endswith('.ts') for f in changed_files),
            'is_java': any(f.endswith('.java') for f in changed_files),
            'is_api': any('api' in f.lower() or 'server' in f.lower() or 'handler' in f.lower() for f in changed_files),
            'is_frontend': any('react' in f.lower() or 'vue' in f.lower() or 'angular' in f.lower() or 'index.html' in f.lower() for f in changed_files),
            'has_kubernetes': any('k8s' in f.lower() or 'kubernetes' in f.lower() or f.endswith('.yaml') or f.endswith('.yml') for f in changed_files),
            'complexity': 'high' if len(changed_files) > 10 else 'medium' if len(changed_files) > 5 else 'low'
        }
        
        # Determine primary language/framework
        if context['is_python'] and context['has_requirements_txt']:
            context['framework'] = 'python'
        elif context['is_nodejs'] and context['has_package_json']:
            context['framework'] = 'nodejs'
        elif context['is_java'] and context['has_pom_xml']:
            context['framework'] = 'java'
        else:
            context['framework'] = 'unknown'
        
        return context

class StrandBuilderAgent(Agent):
    """Builder Agent using Strand Agentic AI framework with AWS tool"""
    
    def __init__(self):
        self.aws_tool = AWSTool()
        self.aws_ops = AWSOperations(self.aws_tool)
        
        super().__init__(
            name="builder",
            role="Generates and updates CI/CD configurations based on deployment requirements",
            llm=LLMProvider(
                provider="bedrock", 
                model="anthropic.claude-3-sonnet-20240229-v1:0",
                region="us-west-2"
            ),
            memory=Memory(persistent=True, provider="dynamodb"),
            tools=[self.aws_tool, "code_writer", "q_code_assist", "github_committer"]
        )
    
    async def update_cicd_config(self, analysis_result: Dict[str, Any]) -> Dict[str, Any]:
        """Update CI/CD configuration using Strand's reasoning with AWS integration"""
        
        # Store analysis in DynamoDB for persistence
        await self.aws_ops.put_item(
            table_name="agent-analysis",
            item={
                'analysis_id': {'S': f"analysis-{datetime.utcnow().timestamp()}"},
                'agent': {'S': 'builder'},
                'data': {'S': str(analysis_result)},
                'timestamp': {'S': datetime.utcnow().isoformat()}
            }
        )
        
        target_platform = analysis_result.get('target_platform', 'ecs-fargate')
        deployment_config = analysis_result.get('deployment_config', {})
        
        task = Task(
            action="generate_cicd_configuration",
            context={
                "deployment_strategy": analysis_result.get("deployment_strategy"),
                "impact_analysis": analysis_result.get("impact_analysis"),
                "pipeline_changes": analysis_result.get("pipeline_changes", []),
                "aws_resources": analysis_result.get("aws_resources_affected", []),
                "target_platform": target_platform,
                "deployment_config": deployment_config
            },
            instructions=f"""
            Based on the deployment analysis, generate appropriate CI/CD configurations for {target_platform}:
            1. Update buildspec.yml for the deployment strategy and target platform
            2. Create platform-specific configuration files
            3. Generate infrastructure templates for {target_platform}
            4. Configure AWS service integrations
            5. Ensure security best practices are followed
            6. Create deployment scripts for the selected platform
            """
        )
        
        result = await self.execute_task(task)
        
        # Generate platform-specific configurations
        platform_configs = await self._generate_platform_configs(target_platform, deployment_config)
        
        return {
            'status': 'success',
            'updated_files': result.data.get('updated_files', []) + platform_configs['files'],
            'deployment_strategy': analysis_result.get("deployment_strategy"),
            'changes_applied': result.data.get('changes_applied', 0),
            'aws_configurations': result.data.get('aws_configurations', []),
            'target_platform': target_platform,
            'platform_configs': platform_configs
        }
    
    async def _generate_platform_configs(self, target_platform: str, config: Dict[str, Any]) -> Dict[str, Any]:
        """Generate platform-specific configuration files"""
        
        files = []
        
        if target_platform == 'lambda':
            # Generate Lambda-specific buildspec
            lambda_buildspec = {
                'version': '0.2',
                'phases': {
                    'install': {
                        'runtime-versions': {'python': '3.11'}
                    },
                    'build': {
                        'commands': [
                            'pip install -r requirements.txt -t .',
                            'zip -r deployment.zip .'
                        ]
                    }
                },
                'artifacts': {
                    'files': ['deployment.zip']
                }
            }
            files.append('buildspec-lambda.yml')
            
        elif target_platform in ['ecs-fargate', 'ecs-ec2']:
            # Generate ECS-specific buildspec
            ecs_buildspec = {
                'version': '0.2',
                'phases': {
                    'pre_build': {
                        'commands': [
                            'echo Logging in to Amazon ECR...',
                            'aws ecr get-login-password --region $AWS_DEFAULT_REGION | docker login --username AWS --password-stdin $AWS_ACCOUNT_ID.dkr.ecr.$AWS_DEFAULT_REGION.amazonaws.com'
                        ]
                    },
                    'build': {
                        'commands': [
                            'echo Build started on `date`',
                            'docker build -t $IMAGE_REPO_NAME:$IMAGE_TAG .',
                            'docker tag $IMAGE_REPO_NAME:$IMAGE_TAG $AWS_ACCOUNT_ID.dkr.ecr.$AWS_DEFAULT_REGION.amazonaws.com/$IMAGE_REPO_NAME:$IMAGE_TAG'
                        ]
                    },
                    'post_build': {
                        'commands': [
                            'docker push $AWS_ACCOUNT_ID.dkr.ecr.$AWS_DEFAULT_REGION.amazonaws.com/$IMAGE_REPO_NAME:$IMAGE_TAG',
                            'printf \'[{"name":"app","imageUri":"%s"}]\' $AWS_ACCOUNT_ID.dkr.ecr.$AWS_DEFAULT_REGION.amazonaws.com/$IMAGE_REPO_NAME:$IMAGE_TAG > imagedefinitions.json'
                        ]
                    }
                },
                'artifacts': {
                    'files': ['imagedefinitions.json']
                }
            }
            files.append('buildspec-ecs.yml')
            
        elif target_platform == 'ec2':
            # Generate EC2-specific buildspec
            ec2_buildspec = {
                'version': '0.2',
                'phases': {
                    'install': {
                        'runtime-versions': {'python': '3.11'}
                    },
                    'build': {
                        'commands': [
                            'pip install -r requirements.txt',
                            'tar -czf application.tar.gz .'
                        ]
                    }
                },
                'artifacts': {
                    'files': ['application.tar.gz', 'deploy-ec2.sh']
                }
            }
            files.append('buildspec-ec2.yml')
            files.append('deploy-ec2.sh')
            
        elif target_platform == 'kubernetes':
            # Generate Kubernetes-specific buildspec
            k8s_buildspec = {
                'version': '0.2',
                'phases': {
                    'pre_build': {
                        'commands': [
                            'echo Logging in to Amazon ECR...',
                            'aws ecr get-login-password --region $AWS_DEFAULT_REGION | docker login --username AWS --password-stdin $AWS_ACCOUNT_ID.dkr.ecr.$AWS_DEFAULT_REGION.amazonaws.com',
                            'aws eks update-kubeconfig --region $AWS_DEFAULT_REGION --name $EKS_CLUSTER_NAME'
                        ]
                    },
                    'build': {
                        'commands': [
                            'docker build -t $IMAGE_REPO_NAME:$IMAGE_TAG .',
                            'docker tag $IMAGE_REPO_NAME:$IMAGE_TAG $AWS_ACCOUNT_ID.dkr.ecr.$AWS_DEFAULT_REGION.amazonaws.com/$IMAGE_REPO_NAME:$IMAGE_TAG'
                        ]
                    },
                    'post_build': {
                        'commands': [
                            'docker push $AWS_ACCOUNT_ID.dkr.ecr.$AWS_DEFAULT_REGION.amazonaws.com/$IMAGE_REPO_NAME:$IMAGE_TAG',
                            'kubectl apply -f k8s-deployment.yaml',
                            'kubectl set image deployment/app app=$AWS_ACCOUNT_ID.dkr.ecr.$AWS_DEFAULT_REGION.amazonaws.com/$IMAGE_REPO_NAME:$IMAGE_TAG'
                        ]
                    }
                }
            }
            files.append('buildspec-k8s.yml')
            files.append('k8s-deployment.yaml')
        
        return {
            'files': files,
            'target_platform': target_platform,
            'config': config
        }

class StrandGuardianAgent(Agent):
    """Guardian Agent using Strand Agentic AI framework with AWS tool"""
    
    def __init__(self):
        self.aws_tool = AWSTool()
        self.aws_ops = AWSOperations(self.aws_tool)
        
        super().__init__(
            name="guardian",
            role="Enforces security policies, compliance rules, and manages approval workflows",
            llm=LLMProvider(
                provider="bedrock",
                model="anthropic.claude-3-sonnet-20240229-v1:0", 
                region="us-west-2"
            ),
            memory=Memory(persistent=True, provider="dynamodb"),
            tools=[self.aws_tool, "policy_checker", "compliance_scanner", "audit_logger"]
        )
    
    async def validate_pr_security(self, pr_data: Dict[str, Any], builder_changes: Dict[str, Any]) -> Dict[str, Any]:
        """Validate PR security using Strand's policy enforcement with AWS integration"""
        
        # Log security validation to CloudWatch
        await self.aws_ops.put_object(
            bucket="agent-audit-logs",
            key=f"security-validation/{datetime.utcnow().isoformat()}.json",
            body=str({
                'pr_data': pr_data,
                'builder_changes': builder_changes,
                'timestamp': datetime.utcnow().isoformat()
            }).encode(),
            content_type="application/json"
        )
        
        task = Task(
            action="security_validation",
            context={
                "pr_data": pr_data,
                "builder_changes": builder_changes,
                "changed_files": pr_data.get("changed_files", []),
                "aws_configurations": builder_changes.get("aws_configurations", [])
            },
            instructions="""
            Perform comprehensive security validation:
            1. Scan for sensitive file changes
            2. Check for potential secret exposure
            3. Validate infrastructure compliance
            4. Check AWS resource configurations for security
            5. Assess deployment risk level
            6. Determine if human approval is required
            """
        )
        
        result = await self.execute_task(task)
        
        return {
            'status': 'success',
            'approved': result.data.get('approved', False),
            'violations': result.data.get('violations', []),
            'security_score': result.data.get('security_score', 0),
            'requires_approval': result.data.get('requires_approval', False),
            'validation_id': result.task_id,
            'aws_security_issues': result.data.get('aws_security_issues', [])
        }

class StrandExecutorAgent(Agent):
    """Executor Agent using Strand Agentic AI framework with AWS tool"""
    
    def __init__(self):
        self.aws_tool = AWSTool()
        self.aws_ops = AWSOperations(self.aws_tool)
        
        super().__init__(
            name="executor",
            role="Executes deployments, monitors pipelines, and handles rollbacks",
            llm=LLMProvider(
                provider="bedrock",
                model="anthropic.claude-3-sonnet-20240229-v1:0",
                region="us-west-2"
            ),
            memory=Memory(persistent=True, provider="dynamodb"),
            tools=[self.aws_tool, "pipeline_monitor", "slack_notifier"]
        )
    
    async def trigger_pr_pipeline(self, pr_data: Dict[str, Any], validation_result: Dict[str, Any]) -> Dict[str, Any]:
        """Trigger pipeline execution using AWS CodePipeline directly"""
        
        if not validation_result.get('approved', False):
            return {
                'status': 'blocked',
                'reason': 'Security validation failed',
                'violations': validation_result.get('violations', [])
            }
        
        # Start AWS CodePipeline
        pipeline_name = f"{pr_data.get('repository', {}).get('name', 'default')}-pipeline"
        pipeline_result = await self.aws_ops.start_pipeline(pipeline_name)
        
        if 'error' in pipeline_result:
            return {
                'status': 'failed',
                'error': pipeline_result['error'],
                'pipeline_name': pipeline_name
            }
        
        # Monitor pipeline execution
        execution_id = pipeline_result.get('pipelineExecutionId')
        
        task = Task(
            action="monitor_pipeline_execution",
            context={
                "pipeline_name": pipeline_name,
                "execution_id": execution_id,
                "repository": pr_data.get("repository", {}).get("name"),
                "branch": pr_data.get("head", {}).get("ref"),
                "commit_sha": pr_data.get("head", {}).get("sha")
            },
            instructions="""
            Monitor the AWS CodePipeline execution:
            1. Track pipeline progress through stages
            2. Monitor for failures or issues
            3. Send status notifications
            4. Prepare for rollback if needed
            """
        )
        
        result = await self.execute_task(task)
        
        return {
            'status': 'success',
            'pipeline_id': execution_id,
            'pipeline_name': pipeline_name,
            'repository': pr_data.get("repository", {}).get("name"),
            'estimated_duration': '12min',
            'aws_execution_arn': pipeline_result.get('pipelineExecutionArn')
        }

class StrandCoordinatorAgent(Agent):
    """Coordinator Agent using Strand Agentic AI framework with AWS tool"""
    
    def __init__(self):
        self.aws_tool = AWSTool()
        self.aws_ops = AWSOperations(self.aws_tool)
        
        super().__init__(
            name="coordinator",
            role="Orchestrates multi-agent workflows and generates deployment summaries",
            llm=LLMProvider(
                provider="bedrock",
                model="anthropic.claude-3-sonnet-20240229-v1:0",
                region="us-west-2"
            ),
            memory=Memory(persistent=True, provider="dynamodb"),
            tools=[self.aws_tool, "workflow_engine", "summary_generator"]
        )
    
    async def orchestrate_deployment_workflow(self, pr_data: Dict[str, Any]) -> Dict[str, Any]:
        """Orchestrate complete deployment workflow with AWS state management"""
        
        workflow_id = f"deploy-{datetime.utcnow().timestamp()}"
        
        # Store workflow state in DynamoDB
        await self.aws_ops.put_item(
            table_name="workflow-states",
            item={
                'workflow_id': {'S': workflow_id},
                'status': {'S': 'started'},
                'pr_data': {'S': str(pr_data)},
                'timestamp': {'S': datetime.utcnow().isoformat()}
            }
        )
        
        # Create workflow task with AWS integration
        workflow_task = Task(
            action="coordinate_deployment",
            context={
                "workflow_id": workflow_id,
                "pr_data": pr_data
            },
            instructions="""
            Coordinate the complete deployment workflow with AWS integration:
            1. Orchestrate agent execution in proper sequence
            2. Handle inter-agent communication via AWS services
            3. Manage workflow state in DynamoDB
            4. Monitor AWS resources during deployment
            5. Generate comprehensive deployment summary
            """
        )
        
        # Execute coordinated workflow
        result = await self.execute_task(workflow_task)
        
        # Update workflow completion in DynamoDB
        await self.aws_ops.put_item(
            table_name="workflow-states",
            item={
                'workflow_id': {'S': workflow_id},
                'status': {'S': result.data.get('status', 'completed')},
                'summary': {'S': str(result.data.get('summary'))},
                'completion_time': {'S': datetime.utcnow().isoformat()}
            }
        )
        
        return {
            'workflow_id': workflow_id,
            'status': result.data.get('status', 'completed'),
            'summary': result.data.get('summary'),
            'execution_time': result.execution_time,
            'agents_involved': result.data.get('agents_involved', []),
            'aws_resources_used': result.data.get('aws_resources_used', [])
        }
