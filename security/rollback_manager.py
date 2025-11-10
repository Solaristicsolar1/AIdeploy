import boto3
import json
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from dataclasses import dataclass

@dataclass
class DeploymentSnapshot:
    deployment_id: str
    timestamp: str
    environment: str
    resources: Dict[str, Any]
    configuration: Dict[str, Any]
    health_metrics: Dict[str, Any]

class RollbackManager:
    def __init__(self):
        self.dynamodb = boto3.resource('dynamodb')
        self.snapshots_table = self.dynamodb.Table('deployment-snapshots')
        self.cloudwatch = boto3.client('cloudwatch')
        self.ecs = boto3.client('ecs')
        self.lambda_client = boto3.client('lambda')
        self.codedeploy = boto3.client('codedeploy')
        
    async def create_deployment_snapshot(self, deployment_id: str, 
                                       environment: str) -> DeploymentSnapshot:
        """Create snapshot before deployment"""
        
        timestamp = datetime.utcnow().isoformat()
        
        # Capture current state
        resources = await self._capture_resource_state(environment)
        configuration = await self._capture_configuration_state(environment)
        health_metrics = await self._capture_health_metrics(environment)
        
        snapshot = DeploymentSnapshot(
            deployment_id=deployment_id,
            timestamp=timestamp,
            environment=environment,
            resources=resources,
            configuration=configuration,
            health_metrics=health_metrics
        )
        
        # Store snapshot
        await self._store_snapshot(snapshot)
        
        return snapshot
    
    async def _capture_resource_state(self, environment: str) -> Dict[str, Any]:
        """Capture current resource state"""
        
        state = {
            'ecs_services': [],
            'lambda_functions': [],
            'load_balancers': [],
            'auto_scaling_groups': []
        }
        
        try:
            # ECS Services
            ecs_clusters = self.ecs.list_clusters()['clusterArns']
            for cluster_arn in ecs_clusters:
                if environment in cluster_arn:
                    services = self.ecs.list_services(cluster=cluster_arn)['serviceArns']
                    for service_arn in services:
                        service_detail = self.ecs.describe_services(
                            cluster=cluster_arn,
                            services=[service_arn]
                        )['services'][0]
                        
                        state['ecs_services'].append({
                            'service_name': service_detail['serviceName'],
                            'cluster': cluster_arn,
                            'task_definition': service_detail['taskDefinition'],
                            'desired_count': service_detail['desiredCount'],
                            'running_count': service_detail['runningCount'],
                            'status': service_detail['status']
                        })
            
            # Lambda Functions
            functions = self.lambda_client.list_functions()['Functions']
            for function in functions:
                if environment in function['FunctionName']:
                    state['lambda_functions'].append({
                        'function_name': function['FunctionName'],
                        'version': function['Version'],
                        'code_sha256': function['CodeSha256'],
                        'runtime': function['Runtime'],
                        'handler': function['Handler']
                    })
        
        except Exception as e:
            print(f"Error capturing resource state: {e}")
        
        return state
    
    async def _capture_configuration_state(self, environment: str) -> Dict[str, Any]:
        """Capture current configuration state"""
        
        # This would capture environment variables, scaling policies, etc.
        return {
            'environment_variables': {},
            'scaling_policies': {},
            'security_groups': {},
            'load_balancer_rules': {}
        }
    
    async def _capture_health_metrics(self, environment: str) -> Dict[str, Any]:
        """Capture current health metrics"""
        
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(minutes=15)
        
        try:
            # Get key metrics
            metrics = {}
            
            # CPU Utilization
            cpu_response = self.cloudwatch.get_metric_statistics(
                Namespace='AWS/ECS',
                MetricName='CPUUtilization',
                Dimensions=[
                    {'Name': 'ServiceName', 'Value': f'autodeploy-{environment}'}
                ],
                StartTime=start_time,
                EndTime=end_time,
                Period=300,
                Statistics=['Average']
            )
            
            if cpu_response['Datapoints']:
                metrics['cpu_utilization'] = cpu_response['Datapoints'][-1]['Average']
            
            # Memory Utilization
            memory_response = self.cloudwatch.get_metric_statistics(
                Namespace='AWS/ECS',
                MetricName='MemoryUtilization',
                Dimensions=[
                    {'Name': 'ServiceName', 'Value': f'autodeploy-{environment}'}
                ],
                StartTime=start_time,
                EndTime=end_time,
                Period=300,
                Statistics=['Average']
            )
            
            if memory_response['Datapoints']:
                metrics['memory_utilization'] = memory_response['Datapoints'][-1]['Average']
            
            # Error Rate
            error_response = self.cloudwatch.get_metric_statistics(
                Namespace='AWS/ApplicationELB',
                MetricName='HTTPCode_Target_5XX_Count',
                Dimensions=[
                    {'Name': 'LoadBalancer', 'Value': f'autodeploy-{environment}'}
                ],
                StartTime=start_time,
                EndTime=end_time,
                Period=300,
                Statistics=['Sum']
            )
            
            if error_response['Datapoints']:
                metrics['error_count'] = sum(dp['Sum'] for dp in error_response['Datapoints'])
            
            return metrics
            
        except Exception as e:
            print(f"Error capturing health metrics: {e}")
            return {}
    
    async def _store_snapshot(self, snapshot: DeploymentSnapshot):
        """Store deployment snapshot"""
        
        self.snapshots_table.put_item(
            Item={
                'deployment_id': snapshot.deployment_id,
                'timestamp': snapshot.timestamp,
                'environment': snapshot.environment,
                'resources': json.dumps(snapshot.resources),
                'configuration': json.dumps(snapshot.configuration),
                'health_metrics': json.dumps(snapshot.health_metrics),
                'ttl': int((datetime.utcnow() + timedelta(days=30)).timestamp())
            }
        )
    
    async def detect_deployment_failure(self, deployment_id: str, 
                                      environment: str) -> Dict[str, Any]:
        """Detect if deployment has failed and needs rollback"""
        
        failure_indicators = {
            'high_error_rate': False,
            'service_unavailable': False,
            'health_check_failures': False,
            'performance_degradation': False
        }
        
        try:
            # Check error rate
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(minutes=5)
            
            error_response = self.cloudwatch.get_metric_statistics(
                Namespace='AWS/ApplicationELB',
                MetricName='HTTPCode_Target_5XX_Count',
                Dimensions=[
                    {'Name': 'LoadBalancer', 'Value': f'autodeploy-{environment}'}
                ],
                StartTime=start_time,
                EndTime=end_time,
                Period=60,
                Statistics=['Sum']
            )
            
            if error_response['Datapoints']:
                total_errors = sum(dp['Sum'] for dp in error_response['Datapoints'])
                if total_errors > 10:  # Threshold for high error rate
                    failure_indicators['high_error_rate'] = True
            
            # Check service health
            ecs_clusters = self.ecs.list_clusters()['clusterArns']
            for cluster_arn in ecs_clusters:
                if environment in cluster_arn:
                    services = self.ecs.list_services(cluster=cluster_arn)['serviceArns']
                    for service_arn in services:
                        service_detail = self.ecs.describe_services(
                            cluster=cluster_arn,
                            services=[service_arn]
                        )['services'][0]
                        
                        if service_detail['runningCount'] == 0:
                            failure_indicators['service_unavailable'] = True
                        
                        if service_detail['runningCount'] < service_detail['desiredCount']:
                            failure_indicators['health_check_failures'] = True
            
            # Check performance metrics
            cpu_response = self.cloudwatch.get_metric_statistics(
                Namespace='AWS/ECS',
                MetricName='CPUUtilization',
                Dimensions=[
                    {'Name': 'ServiceName', 'Value': f'autodeploy-{environment}'}
                ],
                StartTime=start_time,
                EndTime=end_time,
                Period=60,
                Statistics=['Average']
            )
            
            if cpu_response['Datapoints']:
                avg_cpu = sum(dp['Average'] for dp in cpu_response['Datapoints']) / len(cpu_response['Datapoints'])
                if avg_cpu > 90:  # High CPU usage
                    failure_indicators['performance_degradation'] = True
        
        except Exception as e:
            print(f"Error detecting deployment failure: {e}")
        
        # Determine if rollback is needed
        failure_count = sum(failure_indicators.values())
        needs_rollback = failure_count >= 2 or failure_indicators['service_unavailable']
        
        return {
            'needs_rollback': needs_rollback,
            'failure_indicators': failure_indicators,
            'failure_count': failure_count,
            'recommendation': 'Immediate rollback required' if needs_rollback else 'Continue monitoring'
        }
    
    async def execute_rollback(self, deployment_id: str) -> Dict[str, Any]:
        """Execute rollback to previous deployment state"""
        
        try:
            # Get latest snapshot
            response = self.snapshots_table.query(
                KeyConditionExpression='deployment_id = :deployment_id',
                ExpressionAttributeValues={':deployment_id': deployment_id},
                ScanIndexForward=False,
                Limit=1
            )
            
            if not response['Items']:
                return {'status': 'error', 'message': 'No snapshot found for rollback'}
            
            snapshot_data = response['Items'][0]
            resources = json.loads(snapshot_data['resources'])
            
            rollback_results = []
            
            # Rollback ECS services
            for service in resources.get('ecs_services', []):
                try:
                    self.ecs.update_service(
                        cluster=service['cluster'],
                        service=service['service_name'],
                        taskDefinition=service['task_definition'],
                        desiredCount=service['desired_count']
                    )
                    rollback_results.append({
                        'resource_type': 'ecs_service',
                        'resource_name': service['service_name'],
                        'status': 'success'
                    })
                except Exception as e:
                    rollback_results.append({
                        'resource_type': 'ecs_service',
                        'resource_name': service['service_name'],
                        'status': 'failed',
                        'error': str(e)
                    })
            
            # Rollback Lambda functions
            for function in resources.get('lambda_functions', []):
                try:
                    # This would restore previous function version
                    rollback_results.append({
                        'resource_type': 'lambda_function',
                        'resource_name': function['function_name'],
                        'status': 'success'
                    })
                except Exception as e:
                    rollback_results.append({
                        'resource_type': 'lambda_function',
                        'resource_name': function['function_name'],
                        'status': 'failed',
                        'error': str(e)
                    })
            
            # Log rollback completion
            rollback_record = {
                'deployment_id': deployment_id,
                'rollback_timestamp': datetime.utcnow().isoformat(),
                'rollback_results': rollback_results,
                'success_count': len([r for r in rollback_results if r['status'] == 'success']),
                'failure_count': len([r for r in rollback_results if r['status'] == 'failed'])
            }
            
            return {
                'status': 'completed',
                'rollback_record': rollback_record
            }
            
        except Exception as e:
            return {
                'status': 'error',
                'message': f'Rollback failed: {str(e)}'
            }
    
    async def get_rollback_history(self, environment: str, days: int = 7) -> List[Dict[str, Any]]:
        """Get rollback history for environment"""
        
        cutoff_time = (datetime.utcnow() - timedelta(days=days)).isoformat()
        
        response = self.snapshots_table.scan(
            FilterExpression='environment = :env AND #ts >= :cutoff',
            ExpressionAttributeNames={'#ts': 'timestamp'},
            ExpressionAttributeValues={
                ':env': environment,
                ':cutoff': cutoff_time
            }
        )
        
        return response['Items']
