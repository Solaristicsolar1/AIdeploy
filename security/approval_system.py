import asyncio
import json
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from enum import Enum

class ActionRisk(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class ApprovalSystem:
    def __init__(self):
        self.pending_approvals = {}
        self.approval_policies = self._load_approval_policies()
        self.destructive_actions = self._get_destructive_actions()
        
    def _load_approval_policies(self) -> Dict[str, Any]:
        """Load approval policies configuration"""
        return {
            'auto_approve': {
                'risk_levels': [ActionRisk.LOW],
                'agents': ['planner'],
                'actions': ['analyze_requirements', 'read_repo_context']
            },
            'single_approval': {
                'risk_levels': [ActionRisk.MEDIUM],
                'timeout_minutes': 30,
                'approvers': ['devops_lead', 'security_team']
            },
            'dual_approval': {
                'risk_levels': [ActionRisk.HIGH, ActionRisk.CRITICAL],
                'timeout_minutes': 60,
                'required_approvers': 2,
                'approvers': ['devops_lead', 'security_lead', 'engineering_manager']
            }
        }
    
    def _get_destructive_actions(self) -> Dict[str, ActionRisk]:
        """Define destructive actions and their risk levels"""
        return {
            # Infrastructure changes
            'deploy_infrastructure': ActionRisk.HIGH,
            'modify_security_groups': ActionRisk.CRITICAL,
            'create_public_resources': ActionRisk.CRITICAL,
            'delete_resources': ActionRisk.CRITICAL,
            
            # Deployment actions
            'deploy_to_production': ActionRisk.HIGH,
            'rollback_deployment': ActionRisk.MEDIUM,
            'modify_database': ActionRisk.HIGH,
            
            # Security actions
            'modify_iam_policies': ActionRisk.CRITICAL,
            'change_encryption_settings': ActionRisk.HIGH,
            'modify_network_acls': ActionRisk.HIGH,
            
            # Pipeline actions
            'trigger_production_pipeline': ActionRisk.MEDIUM,
            'bypass_security_checks': ActionRisk.CRITICAL,
            'emergency_deployment': ActionRisk.HIGH
        }
    
    async def requires_approval(self, agent_id: str, action: str, 
                              context: Dict[str, Any]) -> Dict[str, Any]:
        """Check if action requires human approval"""
        
        # Check if action is destructive
        risk_level = self._assess_risk_level(action, context)
        
        # Get approval policy
        policy = self._get_approval_policy(risk_level)
        
        if policy['type'] == 'auto_approve':
            return {
                'requires_approval': False,
                'risk_level': risk_level.value,
                'policy': 'auto_approve'
            }
        
        # Create approval request
        approval_id = self._generate_approval_id(agent_id, action)
        
        approval_request = {
            'approval_id': approval_id,
            'agent_id': agent_id,
            'action': action,
            'context': context,
            'risk_level': risk_level.value,
            'policy': policy,
            'created_at': datetime.utcnow().isoformat(),
            'expires_at': (datetime.utcnow() + timedelta(minutes=policy['timeout_minutes'])).isoformat(),
            'status': 'pending',
            'approvals': [],
            'rejections': []
        }
        
        self.pending_approvals[approval_id] = approval_request
        
        return {
            'requires_approval': True,
            'approval_id': approval_id,
            'risk_level': risk_level.value,
            'policy': policy['type'],
            'timeout_minutes': policy['timeout_minutes'],
            'required_approvers': policy.get('required_approvers', 1)
        }
    
    def _assess_risk_level(self, action: str, context: Dict[str, Any]) -> ActionRisk:
        """Assess risk level of action"""
        
        # Check predefined destructive actions
        if action in self.destructive_actions:
            base_risk = self.destructive_actions[action]
        else:
            base_risk = ActionRisk.LOW
        
        # Escalate risk based on context
        risk_factors = []
        
        # Environment factor
        if context.get('environment') == 'production':
            risk_factors.append('production_environment')
        
        # Resource scope factor
        if context.get('affects_multiple_services', False):
            risk_factors.append('multiple_services')
        
        # Data sensitivity factor
        if context.get('involves_sensitive_data', False):
            risk_factors.append('sensitive_data')
        
        # External access factor
        if context.get('creates_public_access', False):
            risk_factors.append('public_access')
        
        # Escalate risk based on factors
        if 'public_access' in risk_factors or len(risk_factors) >= 3:
            return ActionRisk.CRITICAL
        elif 'production_environment' in risk_factors and len(risk_factors) >= 2:
            return ActionRisk.HIGH
        elif len(risk_factors) >= 1:
            return max(base_risk, ActionRisk.MEDIUM)
        
        return base_risk
    
    def _get_approval_policy(self, risk_level: ActionRisk) -> Dict[str, Any]:
        """Get approval policy for risk level"""
        
        if risk_level == ActionRisk.LOW:
            return {
                'type': 'auto_approve',
                'timeout_minutes': 0
            }
        elif risk_level == ActionRisk.MEDIUM:
            return {
                'type': 'single_approval',
                'timeout_minutes': 30,
                'required_approvers': 1,
                'approvers': ['devops_lead', 'security_team']
            }
        else:  # HIGH or CRITICAL
            return {
                'type': 'dual_approval',
                'timeout_minutes': 60,
                'required_approvers': 2,
                'approvers': ['devops_lead', 'security_lead', 'engineering_manager']
            }
    
    def _generate_approval_id(self, agent_id: str, action: str) -> str:
        """Generate unique approval ID"""
        import hashlib
        data = f"{agent_id}:{action}:{datetime.utcnow().isoformat()}"
        return f"approval-{hashlib.md5(data.encode()).hexdigest()[:8]}"
    
    async def submit_approval(self, approval_id: str, approver: str, 
                            decision: str, reason: str = "") -> Dict[str, Any]:
        """Submit approval decision"""
        
        if approval_id not in self.pending_approvals:
            return {'status': 'error', 'message': 'Approval request not found'}
        
        request = self.pending_approvals[approval_id]
        
        # Check if request expired
        if datetime.utcnow() > datetime.fromisoformat(request['expires_at']):
            request['status'] = 'expired'
            return {'status': 'expired', 'message': 'Approval request expired'}
        
        # Check if approver is authorized
        if approver not in request['policy']['approvers']:
            return {'status': 'unauthorized', 'message': 'Approver not authorized'}
        
        # Record decision
        decision_record = {
            'approver': approver,
            'decision': decision,
            'reason': reason,
            'timestamp': datetime.utcnow().isoformat()
        }
        
        if decision == 'approve':
            request['approvals'].append(decision_record)
        else:
            request['rejections'].append(decision_record)
            request['status'] = 'rejected'
            return {'status': 'rejected', 'message': 'Request rejected'}
        
        # Check if enough approvals
        required_approvers = request['policy'].get('required_approvers', 1)
        if len(request['approvals']) >= required_approvers:
            request['status'] = 'approved'
            return {'status': 'approved', 'message': 'Request approved'}
        
        return {
            'status': 'pending',
            'message': f'Need {required_approvers - len(request["approvals"])} more approvals'
        }
    
    async def wait_for_approval(self, approval_id: str, timeout_seconds: int = 3600) -> Dict[str, Any]:
        """Wait for approval decision"""
        
        start_time = datetime.utcnow()
        timeout_time = start_time + timedelta(seconds=timeout_seconds)
        
        while datetime.utcnow() < timeout_time:
            if approval_id not in self.pending_approvals:
                return {'status': 'error', 'message': 'Approval request not found'}
            
            request = self.pending_approvals[approval_id]
            
            if request['status'] in ['approved', 'rejected', 'expired']:
                return {
                    'status': request['status'],
                    'approvals': request['approvals'],
                    'rejections': request['rejections']
                }
            
            await asyncio.sleep(5)  # Check every 5 seconds
        
        # Timeout reached
        if approval_id in self.pending_approvals:
            self.pending_approvals[approval_id]['status'] = 'timeout'
        
        return {'status': 'timeout', 'message': 'Approval timeout reached'}
    
    async def get_pending_approvals(self, approver: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get pending approval requests"""
        
        pending = []
        
        for approval_id, request in self.pending_approvals.items():
            if request['status'] != 'pending':
                continue
            
            # Check if expired
            if datetime.utcnow() > datetime.fromisoformat(request['expires_at']):
                request['status'] = 'expired'
                continue
            
            # Filter by approver if specified
            if approver and approver not in request['policy']['approvers']:
                continue
            
            pending.append({
                'approval_id': approval_id,
                'agent_id': request['agent_id'],
                'action': request['action'],
                'risk_level': request['risk_level'],
                'created_at': request['created_at'],
                'expires_at': request['expires_at'],
                'context': request['context']
            })
        
        return pending
    
    async def cleanup_expired_approvals(self):
        """Clean up expired approval requests"""
        
        current_time = datetime.utcnow()
        expired_ids = []
        
        for approval_id, request in self.pending_approvals.items():
            if current_time > datetime.fromisoformat(request['expires_at']):
                request['status'] = 'expired'
                expired_ids.append(approval_id)
        
        # Remove expired requests after 24 hours
        cleanup_time = current_time - timedelta(hours=24)
        
        for approval_id in list(self.pending_approvals.keys()):
            request = self.pending_approvals[approval_id]
            if (request['status'] in ['expired', 'approved', 'rejected'] and 
                datetime.fromisoformat(request['created_at']) < cleanup_time):
                del self.pending_approvals[approval_id]
