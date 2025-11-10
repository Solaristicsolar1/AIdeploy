import boto3
import redis
import json
import gzip
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
import hashlib

class PersistentMemory:
    def __init__(self, redis_host: str = "localhost", redis_port: int = 6379):
        self.dynamodb = boto3.resource('dynamodb')
        self.s3 = boto3.client('s3')
        self.redis_client = redis.Redis(host=redis_host, port=redis_port, decode_responses=True)
        
        # Table and bucket names
        self.state_table_name = "agent-states"
        self.log_bucket = "agent-logs-bucket"
        
        self._ensure_resources()
    
    def _ensure_resources(self):
        """Create DynamoDB table and S3 bucket if they don't exist"""
        try:
            # Create DynamoDB table
            self.dynamodb.create_table(
                TableName=self.state_table_name,
                KeySchema=[
                    {'AttributeName': 'agent_id', 'KeyType': 'HASH'},
                    {'AttributeName': 'timestamp', 'KeyType': 'RANGE'}
                ],
                AttributeDefinitions=[
                    {'AttributeName': 'agent_id', 'AttributeType': 'S'},
                    {'AttributeName': 'timestamp', 'AttributeType': 'S'}
                ],
                BillingMode='PAY_PER_REQUEST'
            )
        except self.dynamodb.meta.client.exceptions.ResourceInUseException:
            pass
        
        try:
            # Create S3 bucket
            self.s3.create_bucket(Bucket=self.log_bucket)
        except self.s3.exceptions.BucketAlreadyExists:
            pass
    
    async def save_state(self, agent_id: str, context: Dict[str, Any]) -> str:
        """Save agent state to DynamoDB and large data to S3"""
        timestamp = datetime.utcnow().isoformat()
        
        # Separate large data from context
        large_data = {}
        small_context = {}
        
        for key, value in context.items():
            serialized = json.dumps(value)
            if len(serialized) > 10000:  # 10KB threshold
                large_data[key] = value
            else:
                small_context[key] = value
        
        # Save large data to S3
        s3_keys = []
        if large_data:
            for key, data in large_data.items():
                s3_key = f"{agent_id}/{timestamp}/{key}.json.gz"
                compressed_data = gzip.compress(json.dumps(data).encode())
                
                self.s3.put_object(
                    Bucket=self.log_bucket,
                    Key=s3_key,
                    Body=compressed_data,
                    ContentType='application/json',
                    ContentEncoding='gzip'
                )
                s3_keys.append(s3_key)
        
        # Save state to DynamoDB
        table = self.dynamodb.Table(self.state_table_name)
        table.put_item(
            Item={
                'agent_id': agent_id,
                'timestamp': timestamp,
                'context': small_context,
                's3_keys': s3_keys,
                'ttl': int((datetime.utcnow() + timedelta(days=30)).timestamp())
            }
        )
        
        # Cache recent state in Redis
        redis_key = f"agent:{agent_id}:latest"
        self.redis_client.setex(
            redis_key, 
            3600,  # 1 hour TTL
            json.dumps({
                'timestamp': timestamp,
                'context': small_context,
                's3_keys': s3_keys
            })
        )
        
        return timestamp
    
    async def load_state(self, agent_id: str, timestamp: Optional[str] = None) -> Dict[str, Any]:
        """Load agent state from storage"""
        # Try Redis cache first for latest state
        if not timestamp:
            redis_key = f"agent:{agent_id}:latest"
            cached_state = self.redis_client.get(redis_key)
            if cached_state:
                state_data = json.loads(cached_state)
                return await self._reconstruct_state(state_data)
        
        # Query DynamoDB
        table = self.dynamodb.Table(self.state_table_name)
        
        if timestamp:
            response = table.get_item(
                Key={'agent_id': agent_id, 'timestamp': timestamp}
            )
            if 'Item' in response:
                return await self._reconstruct_state(response['Item'])
        else:
            # Get latest state
            response = table.query(
                KeyConditionExpression='agent_id = :agent_id',
                ExpressionAttributeValues={':agent_id': agent_id},
                ScanIndexForward=False,
                Limit=1
            )
            if response['Items']:
                return await self._reconstruct_state(response['Items'][0])
        
        return {}
    
    async def _reconstruct_state(self, state_data: Dict[str, Any]) -> Dict[str, Any]:
        """Reconstruct full state by loading S3 data"""
        context = state_data.get('context', {})
        s3_keys = state_data.get('s3_keys', [])
        
        # Load large data from S3
        for s3_key in s3_keys:
            try:
                response = self.s3.get_object(Bucket=self.log_bucket, Key=s3_key)
                compressed_data = response['Body'].read()
                data = json.loads(gzip.decompress(compressed_data).decode())
                
                # Extract key name from S3 path
                key_name = s3_key.split('/')[-1].replace('.json.gz', '')
                context[key_name] = data
            except Exception:
                continue
        
        return context
    
    async def summarize_state(self, agent_id: str, history_hours: int = 24) -> Dict[str, Any]:
        """Summarize agent state history"""
        cutoff_time = (datetime.utcnow() - timedelta(hours=history_hours)).isoformat()
        
        table = self.dynamodb.Table(self.state_table_name)
        response = table.query(
            KeyConditionExpression='agent_id = :agent_id AND #ts >= :cutoff',
            ExpressionAttributeNames={'#ts': 'timestamp'},
            ExpressionAttributeValues={
                ':agent_id': agent_id,
                ':cutoff': cutoff_time
            }
        )
        
        states = response['Items']
        
        # Generate summary
        summary = {
            'agent_id': agent_id,
            'period_hours': history_hours,
            'total_states': len(states),
            'first_state': states[-1]['timestamp'] if states else None,
            'last_state': states[0]['timestamp'] if states else None,
            'activity_summary': self._analyze_activity(states),
            'key_metrics': self._extract_metrics(states)
        }
        
        return summary
    
    def _analyze_activity(self, states: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze activity patterns from states"""
        if not states:
            return {'status': 'no_activity'}
        
        # Count different types of activities
        activities = {}
        for state in states:
            context = state.get('context', {})
            for key in context.keys():
                activities[key] = activities.get(key, 0) + 1
        
        return {
            'most_active': max(activities.items(), key=lambda x: x[1]) if activities else None,
            'activity_types': len(activities),
            'total_actions': sum(activities.values())
        }
    
    def _extract_metrics(self, states: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Extract key metrics from state history"""
        if not states:
            return {}
        
        metrics = {
            'avg_context_size': sum(len(s.get('context', {})) for s in states) / len(states),
            'has_s3_data': any(s.get('s3_keys') for s in states),
            'state_frequency': len(states) / 24 if len(states) > 0 else 0  # states per hour
        }
        
        return metrics
    
    async def get_task_queue(self, agent_id: str) -> List[Dict[str, Any]]:
        """Get pending tasks from Redis queue"""
        queue_key = f"tasks:{agent_id}"
        tasks = []
        
        while True:
            task_data = self.redis_client.lpop(queue_key)
            if not task_data:
                break
            tasks.append(json.loads(task_data))
        
        return tasks
    
    async def add_task_to_queue(self, agent_id: str, task: Dict[str, Any]) -> None:
        """Add task to Redis queue"""
        queue_key = f"tasks:{agent_id}"
        task_with_timestamp = {
            **task,
            'queued_at': datetime.utcnow().isoformat()
        }
        self.redis_client.rpush(queue_key, json.dumps(task_with_timestamp))
    
    async def cleanup_old_states(self, days: int = 30) -> Dict[str, int]:
        """Clean up old states and logs"""
        cutoff_time = (datetime.utcnow() - timedelta(days=days)).isoformat()
        
        # Query old states
        table = self.dynamodb.Table(self.state_table_name)
        
        # Note: In production, use a GSI for efficient time-based queries
        response = table.scan(
            FilterExpression='#ts < :cutoff',
            ExpressionAttributeNames={'#ts': 'timestamp'},
            ExpressionAttributeValues={':cutoff': cutoff_time}
        )
        
        deleted_states = 0
        deleted_s3_objects = 0
        
        for item in response['Items']:
            # Delete S3 objects
            for s3_key in item.get('s3_keys', []):
                try:
                    self.s3.delete_object(Bucket=self.log_bucket, Key=s3_key)
                    deleted_s3_objects += 1
                except Exception:
                    continue
            
            # Delete DynamoDB item
            table.delete_item(
                Key={
                    'agent_id': item['agent_id'],
                    'timestamp': item['timestamp']
                }
            )
            deleted_states += 1
        
        return {
            'deleted_states': deleted_states,
            'deleted_s3_objects': deleted_s3_objects
        }
