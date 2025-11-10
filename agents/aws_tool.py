import boto3
import json
from typing import Dict, Any, List
from strand.tools import Tool

class AWSTool(Tool):
    """AWS tool for AI agents to interact with AWS services"""
    
    name = "aws"
    description = "Execute AWS service operations via boto3"
    
    def __init__(self):
        self.session = boto3.Session()
        self.clients = {}
    
    def get_client(self, service: str, region: str = None):
        """Get or create AWS service client"""
        key = f"{service}:{region or 'default'}"
        if key not in self.clients:
            self.clients[key] = self.session.client(service, region_name=region)
        return self.clients[key]
    
    async def execute(self, service: str, operation: str, parameters: Dict[str, Any] = None, region: str = None) -> Dict[str, Any]:
        """Execute AWS operation"""
        try:
            client = self.get_client(service, region)
            operation_func = getattr(client, operation)
            
            if parameters:
                result = operation_func(**parameters)
            else:
                result = operation_func()
            
            # Convert datetime objects for JSON serialization
            return self._serialize_response(result)
            
        except Exception as e:
            return {
                'error': str(e),
                'service': service,
                'operation': operation,
                'parameters': parameters
            }
    
    def _serialize_response(self, obj):
        """Convert AWS response to JSON serializable format"""
        if isinstance(obj, dict):
            return {k: self._serialize_response(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._serialize_response(item) for item in obj]
        elif hasattr(obj, 'isoformat'):  # datetime objects
            return obj.isoformat()
        elif hasattr(obj, '__dict__'):  # boto3 objects
            return str(obj)
        else:
            return obj

# Common AWS operations for agents
class AWSOperations:
    """Common AWS operations for AutoDeploy AI agents"""
    
    def __init__(self, aws_tool: AWSTool):
        self.aws = aws_tool
    
    # CodePipeline operations
    async def start_pipeline(self, pipeline_name: str) -> Dict[str, Any]:
        return await self.aws.execute(
            service='codepipeline',
            operation='start_pipeline_execution',
            parameters={'name': pipeline_name}
        )
    
    async def get_pipeline_state(self, pipeline_name: str) -> Dict[str, Any]:
        return await self.aws.execute(
            service='codepipeline',
            operation='get_pipeline_state',
            parameters={'name': pipeline_name}
        )
    
    # ECS operations
    async def update_service(self, cluster: str, service: str, task_definition: str = None, desired_count: int = None) -> Dict[str, Any]:
        params = {'cluster': cluster, 'service': service}
        if task_definition:
            params['taskDefinition'] = task_definition
        if desired_count is not None:
            params['desiredCount'] = desired_count
            
        return await self.aws.execute(
            service='ecs',
            operation='update_service',
            parameters=params
        )
    
    async def describe_services(self, cluster: str, services: List[str]) -> Dict[str, Any]:
        return await self.aws.execute(
            service='ecs',
            operation='describe_services',
            parameters={'cluster': cluster, 'services': services}
        )
    
    # Lambda operations
    async def update_function_code(self, function_name: str, zip_file: bytes = None, s3_bucket: str = None, s3_key: str = None) -> Dict[str, Any]:
        params = {'FunctionName': function_name}
        if zip_file:
            params['ZipFile'] = zip_file
        elif s3_bucket and s3_key:
            params['S3Bucket'] = s3_bucket
            params['S3Key'] = s3_key
            
        return await self.aws.execute(
            service='lambda',
            operation='update_function_code',
            parameters=params
        )
    
    # CloudWatch operations
    async def get_metric_statistics(self, namespace: str, metric_name: str, dimensions: List[Dict], start_time, end_time, period: int, statistics: List[str]) -> Dict[str, Any]:
        return await self.aws.execute(
            service='cloudwatch',
            operation='get_metric_statistics',
            parameters={
                'Namespace': namespace,
                'MetricName': metric_name,
                'Dimensions': dimensions,
                'StartTime': start_time,
                'EndTime': end_time,
                'Period': period,
                'Statistics': statistics
            }
        )
    
    # S3 operations
    async def put_object(self, bucket: str, key: str, body: bytes, content_type: str = None) -> Dict[str, Any]:
        params = {'Bucket': bucket, 'Key': key, 'Body': body}
        if content_type:
            params['ContentType'] = content_type
            
        return await self.aws.execute(
            service='s3',
            operation='put_object',
            parameters=params
        )
    
    async def get_object(self, bucket: str, key: str) -> Dict[str, Any]:
        return await self.aws.execute(
            service='s3',
            operation='get_object',
            parameters={'Bucket': bucket, 'Key': key}
        )
    
    # DynamoDB operations
    async def put_item(self, table_name: str, item: Dict[str, Any]) -> Dict[str, Any]:
        return await self.aws.execute(
            service='dynamodb',
            operation='put_item',
            parameters={'TableName': table_name, 'Item': item}
        )
    
    async def get_item(self, table_name: str, key: Dict[str, Any]) -> Dict[str, Any]:
        return await self.aws.execute(
            service='dynamodb',
            operation='get_item',
            parameters={'TableName': table_name, 'Key': key}
        )
    
    async def query(self, table_name: str, key_condition_expression: str, expression_attribute_values: Dict[str, Any]) -> Dict[str, Any]:
        return await self.aws.execute(
            service='dynamodb',
            operation='query',
            parameters={
                'TableName': table_name,
                'KeyConditionExpression': key_condition_expression,
                'ExpressionAttributeValues': expression_attribute_values
            }
        )
