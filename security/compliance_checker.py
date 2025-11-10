import json
import yaml
import re
from typing import Dict, Any, List
from dataclasses import dataclass

@dataclass
class ComplianceViolation:
    rule_id: str
    severity: str
    resource_type: str
    resource_name: str
    description: str
    recommendation: str
    line_number: int = None

class IaCComplianceChecker:
    def __init__(self):
        self.rules = self._load_compliance_rules()
        
    def _load_compliance_rules(self) -> Dict[str, Any]:
        """Load compliance rules for IaC scanning"""
        return {
            'aws_s3_bucket_public_read': {
                'severity': 'CRITICAL',
                'description': 'S3 bucket allows public read access',
                'pattern': r'PublicRead|public-read',
                'resource_types': ['AWS::S3::Bucket']
            },
            'aws_s3_bucket_public_write': {
                'severity': 'CRITICAL', 
                'description': 'S3 bucket allows public write access',
                'pattern': r'PublicReadWrite|public-read-write',
                'resource_types': ['AWS::S3::Bucket']
            },
            'aws_security_group_open_ssh': {
                'severity': 'HIGH',
                'description': 'Security group allows SSH access from 0.0.0.0/0',
                'check': 'security_group_ssh_open',
                'resource_types': ['AWS::EC2::SecurityGroup']
            },
            'aws_security_group_open_rdp': {
                'severity': 'HIGH',
                'description': 'Security group allows RDP access from 0.0.0.0/0',
                'check': 'security_group_rdp_open',
                'resource_types': ['AWS::EC2::SecurityGroup']
            },
            'aws_rds_public_access': {
                'severity': 'HIGH',
                'description': 'RDS instance allows public access',
                'pattern': r'PubliclyAccessible.*true',
                'resource_types': ['AWS::RDS::DBInstance']
            },
            'aws_iam_wildcard_actions': {
                'severity': 'MEDIUM',
                'description': 'IAM policy uses wildcard actions',
                'pattern': r'Action.*\*',
                'resource_types': ['AWS::IAM::Policy', 'AWS::IAM::Role']
            },
            'aws_encryption_disabled': {
                'severity': 'MEDIUM',
                'description': 'Resource does not have encryption enabled',
                'check': 'encryption_disabled',
                'resource_types': ['AWS::S3::Bucket', 'AWS::RDS::DBInstance', 'AWS::EBS::Volume']
            }
        }
    
    async def scan_cloudformation_template(self, template_content: str) -> List[ComplianceViolation]:
        """Scan CloudFormation template for compliance violations"""
        violations = []
        
        try:
            # Parse CloudFormation template
            if template_content.strip().startswith('{'):
                template = json.loads(template_content)
            else:
                template = yaml.safe_load(template_content)
            
            resources = template.get('Resources', {})
            
            for resource_name, resource_config in resources.items():
                resource_type = resource_config.get('Type', '')
                properties = resource_config.get('Properties', {})
                
                # Check each compliance rule
                for rule_id, rule_config in self.rules.items():
                    if resource_type in rule_config['resource_types']:
                        violation = await self._check_rule(
                            rule_id, rule_config, resource_name, 
                            resource_type, properties, template_content
                        )
                        if violation:
                            violations.append(violation)
            
        except Exception as e:
            violations.append(ComplianceViolation(
                rule_id='template_parse_error',
                severity='ERROR',
                resource_type='Template',
                resource_name='N/A',
                description=f'Failed to parse template: {str(e)}',
                recommendation='Fix template syntax errors'
            ))
        
        return violations
    
    async def scan_terraform_config(self, config_content: str) -> List[ComplianceViolation]:
        """Scan Terraform configuration for compliance violations"""
        violations = []
        
        # Simple Terraform parsing (in production, use proper HCL parser)
        lines = config_content.split('\n')
        
        for i, line in enumerate(lines):
            line_num = i + 1
            
            # Check for public S3 buckets
            if 'acl' in line and any(public in line for public in ['public-read', 'public-read-write']):
                violations.append(ComplianceViolation(
                    rule_id='terraform_s3_public_acl',
                    severity='CRITICAL',
                    resource_type='aws_s3_bucket',
                    resource_name=self._extract_resource_name(lines, i),
                    description='S3 bucket configured with public ACL',
                    recommendation='Use private ACL and configure bucket policy if public access needed',
                    line_number=line_num
                ))
            
            # Check for open security groups
            if 'cidr_blocks' in line and '0.0.0.0/0' in line:
                if any(port in lines[max(0, i-5):i+5] for port in ['22', '3389']):
                    violations.append(ComplianceViolation(
                        rule_id='terraform_sg_open_access',
                        severity='HIGH',
                        resource_type='aws_security_group_rule',
                        resource_name=self._extract_resource_name(lines, i),
                        description='Security group rule allows access from 0.0.0.0/0',
                        recommendation='Restrict access to specific IP ranges',
                        line_number=line_num
                    ))
        
        return violations
    
    async def _check_rule(self, rule_id: str, rule_config: Dict[str, Any], 
                         resource_name: str, resource_type: str, 
                         properties: Dict[str, Any], template_content: str) -> ComplianceViolation:
        """Check individual compliance rule"""
        
        # Pattern-based checks
        if 'pattern' in rule_config:
            if re.search(rule_config['pattern'], json.dumps(properties), re.IGNORECASE):
                return ComplianceViolation(
                    rule_id=rule_id,
                    severity=rule_config['severity'],
                    resource_type=resource_type,
                    resource_name=resource_name,
                    description=rule_config['description'],
                    recommendation=self._get_recommendation(rule_id)
                )
        
        # Custom check functions
        if 'check' in rule_config:
            check_function = getattr(self, f"_check_{rule_config['check']}", None)
            if check_function and check_function(properties):
                return ComplianceViolation(
                    rule_id=rule_id,
                    severity=rule_config['severity'],
                    resource_type=resource_type,
                    resource_name=resource_name,
                    description=rule_config['description'],
                    recommendation=self._get_recommendation(rule_id)
                )
        
        return None
    
    def _check_security_group_ssh_open(self, properties: Dict[str, Any]) -> bool:
        """Check if security group allows SSH from 0.0.0.0/0"""
        ingress_rules = properties.get('SecurityGroupIngress', [])
        
        for rule in ingress_rules:
            if (rule.get('FromPort') == 22 and 
                rule.get('ToPort') == 22 and
                rule.get('CidrIp') == '0.0.0.0/0'):
                return True
        
        return False
    
    def _check_security_group_rdp_open(self, properties: Dict[str, Any]) -> bool:
        """Check if security group allows RDP from 0.0.0.0/0"""
        ingress_rules = properties.get('SecurityGroupIngress', [])
        
        for rule in ingress_rules:
            if (rule.get('FromPort') == 3389 and 
                rule.get('ToPort') == 3389 and
                rule.get('CidrIp') == '0.0.0.0/0'):
                return True
        
        return False
    
    def _check_encryption_disabled(self, properties: Dict[str, Any]) -> bool:
        """Check if resource has encryption disabled"""
        # S3 bucket encryption
        if 'BucketEncryption' not in properties:
            return True
        
        # RDS encryption
        if 'StorageEncrypted' in properties and not properties['StorageEncrypted']:
            return True
        
        # EBS encryption
        if 'Encrypted' in properties and not properties['Encrypted']:
            return True
        
        return False
    
    def _get_recommendation(self, rule_id: str) -> str:
        """Get remediation recommendation for rule"""
        recommendations = {
            'aws_s3_bucket_public_read': 'Set bucket ACL to private and use bucket policies for controlled access',
            'aws_s3_bucket_public_write': 'Remove public write access and use IAM policies for write permissions',
            'aws_security_group_open_ssh': 'Restrict SSH access to specific IP ranges or use bastion hosts',
            'aws_security_group_open_rdp': 'Restrict RDP access to specific IP ranges or use VPN',
            'aws_rds_public_access': 'Set PubliclyAccessible to false and access via private subnets',
            'aws_iam_wildcard_actions': 'Use specific actions instead of wildcards in IAM policies',
            'aws_encryption_disabled': 'Enable encryption at rest for all data storage resources'
        }
        
        return recommendations.get(rule_id, 'Review resource configuration for security best practices')
    
    def _extract_resource_name(self, lines: List[str], current_line: int) -> str:
        """Extract resource name from Terraform configuration"""
        # Look backwards for resource declaration
        for i in range(current_line, max(0, current_line - 10), -1):
            line = lines[i].strip()
            if line.startswith('resource '):
                parts = line.split('"')
                if len(parts) >= 4:
                    return f"{parts[1]}.{parts[3]}"
        
        return 'unknown_resource'
    
    async def generate_compliance_report(self, violations: List[ComplianceViolation]) -> Dict[str, Any]:
        """Generate compliance report from violations"""
        
        severity_counts = {'CRITICAL': 0, 'HIGH': 0, 'MEDIUM': 0, 'LOW': 0, 'ERROR': 0}
        resource_types = {}
        
        for violation in violations:
            severity_counts[violation.severity] += 1
            
            if violation.resource_type not in resource_types:
                resource_types[violation.resource_type] = 0
            resource_types[violation.resource_type] += 1
        
        # Calculate compliance score
        total_violations = len(violations)
        critical_weight = severity_counts['CRITICAL'] * 10
        high_weight = severity_counts['HIGH'] * 5
        medium_weight = severity_counts['MEDIUM'] * 2
        low_weight = severity_counts['LOW'] * 1
        
        total_weight = critical_weight + high_weight + medium_weight + low_weight
        compliance_score = max(0, 100 - total_weight)
        
        return {
            'compliance_score': compliance_score,
            'total_violations': total_violations,
            'severity_breakdown': severity_counts,
            'resource_breakdown': resource_types,
            'violations': [
                {
                    'rule_id': v.rule_id,
                    'severity': v.severity,
                    'resource_type': v.resource_type,
                    'resource_name': v.resource_name,
                    'description': v.description,
                    'recommendation': v.recommendation,
                    'line_number': v.line_number
                } for v in violations
            ],
            'requires_approval': compliance_score < 80 or severity_counts['CRITICAL'] > 0
        }
