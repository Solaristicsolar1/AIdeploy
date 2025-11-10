import boto3
import json
import hashlib
from datetime import datetime
from typing import Dict, Any, Optional
from cryptography.fernet import Fernet
import os

class AuditLogger:
    def __init__(self):
        self.cloudwatch = boto3.client('logs')
        self.dynamodb = boto3.resource('dynamodb')
        self.audit_table = self.dynamodb.Table('audit-trail')
        self.encryption_key = self._get_encryption_key()
        self.cipher = Fernet(self.encryption_key)
        
    def _get_encryption_key(self) -> bytes:
        """Get encryption key from AWS Secrets Manager"""
        secrets = boto3.client('secretsmanager')
        try:
            response = secrets.get_secret_value(SecretId='audit-encryption-key')
            return response['SecretString'].encode()
        except:
            # Generate new key if not exists
            key = Fernet.generate_key()
            secrets.create_secret(
                Name='audit-encryption-key',
                SecretString=key.decode()
            )
            return key
    
    async def log_action(self, agent_id: str, action: str, details: Dict[str, Any], 
                        severity: str = 'INFO', requires_approval: bool = False):
        """Log agent action with full audit trail"""
        timestamp = datetime.utcnow()
        
        # Create audit record
        audit_record = {
            'audit_id': self._generate_audit_id(agent_id, action, timestamp),
            'timestamp': timestamp.isoformat(),
            'agent_id': agent_id,
            'action': action,
            'severity': severity,
            'requires_approval': requires_approval,
            'details': details,
            'user_context': self._get_user_context(),
            'system_context': self._get_system_context()
        }
        
        # Encrypt sensitive details
        encrypted_details = self._encrypt_sensitive_data(details)
        
        # Store in DynamoDB
        await self._store_audit_record(audit_record, encrypted_details)
        
        # Log to CloudWatch
        await self._log_to_cloudwatch(audit_record)
        
        # Alert on high-severity actions
        if severity in ['ERROR', 'CRITICAL'] or requires_approval:
            await self._send_security_alert(audit_record)
        
        return audit_record['audit_id']
    
    def _generate_audit_id(self, agent_id: str, action: str, timestamp: datetime) -> str:
        """Generate unique audit ID"""
        data = f"{agent_id}:{action}:{timestamp.isoformat()}"
        return hashlib.sha256(data.encode()).hexdigest()[:16]
    
    def _encrypt_sensitive_data(self, details: Dict[str, Any]) -> str:
        """Encrypt sensitive data in audit logs"""
        sensitive_keys = ['password', 'secret', 'key', 'token', 'credential']
        
        for key, value in details.items():
            if any(sensitive in key.lower() for sensitive in sensitive_keys):
                details[key] = '***ENCRYPTED***'
        
        return self.cipher.encrypt(json.dumps(details).encode()).decode()
    
    async def _store_audit_record(self, record: Dict[str, Any], encrypted_details: str):
        """Store audit record in DynamoDB"""
        self.audit_table.put_item(
            Item={
                'audit_id': record['audit_id'],
                'timestamp': record['timestamp'],
                'agent_id': record['agent_id'],
                'action': record['action'],
                'severity': record['severity'],
                'requires_approval': record['requires_approval'],
                'encrypted_details': encrypted_details,
                'user_context': record['user_context'],
                'system_context': record['system_context'],
                'ttl': int((datetime.utcnow().timestamp() + 2592000))  # 30 days
            }
        )
    
    async def _log_to_cloudwatch(self, record: Dict[str, Any]):
        """Log to CloudWatch for monitoring"""
        log_group = '/aws/autodeploy/audit'
        log_stream = f"audit-{datetime.utcnow().strftime('%Y-%m-%d')}"
        
        try:
            self.cloudwatch.create_log_group(logGroupName=log_group)
        except self.cloudwatch.exceptions.ResourceAlreadyExistsException:
            pass
        
        try:
            self.cloudwatch.create_log_stream(
                logGroupName=log_group,
                logStreamName=log_stream
            )
        except self.cloudwatch.exceptions.ResourceAlreadyExistsException:
            pass
        
        self.cloudwatch.put_log_events(
            logGroupName=log_group,
            logStreamName=log_stream,
            logEvents=[{
                'timestamp': int(datetime.utcnow().timestamp() * 1000),
                'message': json.dumps(record)
            }]
        )
    
    async def _send_security_alert(self, record: Dict[str, Any]):
        """Send security alert for high-risk actions"""
        sns = boto3.client('sns')
        
        message = {
            'alert_type': 'SECURITY_ACTION',
            'severity': record['severity'],
            'agent_id': record['agent_id'],
            'action': record['action'],
            'timestamp': record['timestamp'],
            'requires_approval': record['requires_approval']
        }
        
        try:
            sns.publish(
                TopicArn=os.getenv('SECURITY_ALERT_TOPIC'),
                Message=json.dumps(message),
                Subject=f"AutoDeploy Security Alert: {record['action']}"
            )
        except Exception as e:
            print(f"Failed to send security alert: {e}")
    
    def _get_user_context(self) -> Dict[str, Any]:
        """Get current user context"""
        return {
            'user_id': os.getenv('USER_ID', 'system'),
            'session_id': os.getenv('SESSION_ID', 'unknown'),
            'ip_address': os.getenv('CLIENT_IP', 'unknown')
        }
    
    def _get_system_context(self) -> Dict[str, Any]:
        """Get system context"""
        return {
            'environment': os.getenv('ENVIRONMENT', 'unknown'),
            'region': os.getenv('AWS_REGION', 'unknown'),
            'version': os.getenv('APP_VERSION', '1.0.0')
        }
    
    async def get_audit_trail(self, agent_id: Optional[str] = None, 
                            hours: int = 24) -> list:
        """Retrieve audit trail for analysis"""
        from datetime import timedelta
        
        cutoff_time = (datetime.utcnow() - timedelta(hours=hours)).isoformat()
        
        if agent_id:
            response = self.audit_table.query(
                IndexName='agent-timestamp-index',
                KeyConditionExpression='agent_id = :agent_id AND #ts >= :cutoff',
                ExpressionAttributeNames={'#ts': 'timestamp'},
                ExpressionAttributeValues={
                    ':agent_id': agent_id,
                    ':cutoff': cutoff_time
                }
            )
        else:
            response = self.audit_table.scan(
                FilterExpression='#ts >= :cutoff',
                ExpressionAttributeNames={'#ts': 'timestamp'},
                ExpressionAttributeValues={':cutoff': cutoff_time}
            )
        
        return response['Items']
