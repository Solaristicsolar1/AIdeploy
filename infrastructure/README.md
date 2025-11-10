# AutoDeploy AI Infrastructure

AWS CDK infrastructure for the AutoDeploy AI system with complete CI/CD pipelines.

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   VPC + Subnets │    │  ECS Fargate    │    │   DynamoDB      │
│                 │    │                 │    │                 │
│ - Public (NAT)  │◄──►│ - Agent Runtime │◄──►│ - Agent State   │
│ - Private (App) │    │ - Auto Scaling  │    │ - TTL Enabled   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│  API Gateway    │    │   S3 Bucket     │    │  CodePipeline   │
│                 │    │                 │    │                 │
│ - MCP Endpoints │    │ - Agent Logs    │    │ - Lint → Test   │
│ - WebSocket     │    │ - Lifecycle     │    │ - Build → Deploy│
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## 🚀 Quick Deploy

```bash
# Install dependencies
npm install

# Deploy to staging
npm run deploy:staging

# Deploy to production  
npm run deploy:prod

# Or use the script
../scripts/deploy.sh staging
```

## 📦 Stacks

### NetworkStack
- **VPC** with public/private subnets across 2 AZs
- **NAT Gateway** for private subnet internet access
- **VPC Endpoints** for S3 and DynamoDB

### DataStack  
- **DynamoDB Table** for agent state with TTL
- **S3 Bucket** for logs with lifecycle policies
- **Encryption** at rest for all data

### ComputeStack
- **ECS Fargate** service for agent runtime
- **IAM Roles** with least privilege permissions
- **API Gateway** with MCP tool endpoints
- **CloudWatch Logs** for monitoring

### PipelineStack
- **CodePipeline** with GitHub integration
- **CodeBuild** projects for lint, test, build, deploy
- **ECR Repository** for Docker images
- **Automated deployments** on git push

## 🔧 Configuration

### Environment Variables

```bash
# Set target environment
export CDK_DEFAULT_ACCOUNT=123456789012
export CDK_DEFAULT_REGION=us-east-1

# Deploy specific environment
cdk deploy --context env=staging
cdk deploy --context env=prod
```

### IAM Permissions

Each agent gets minimal required permissions:

```typescript
// Agent task role
{
  "dynamodb:GetItem",
  "dynamodb:PutItem", 
  "dynamodb:Query",
  "s3:GetObject",
  "s3:PutObject",
  "bedrock:InvokeModel"
}
```

## 🔄 CI/CD Pipeline

### GitHub Actions Workflow

1. **Lint** - Code quality checks (flake8, black, mypy)
2. **Test** - Unit tests with coverage reporting  
3. **Build** - Docker image creation and ECR push
4. **Deploy** - CDK deployment to target environment

### Branch Strategy

- `develop` → **staging** environment
- `main` → **production** environment
- Pull requests trigger lint/test only

### Pipeline Stages

```yaml
Source (GitHub) → Quality (Lint + Test) → Build (Docker) → Deploy (CDK)
```

## 🛡️ Security

### Network Security
- Private subnets for all application components
- VPC endpoints to avoid internet routing
- Security groups with minimal required access

### Data Security  
- Encryption at rest for DynamoDB and S3
- IAM roles with least privilege principle
- No hardcoded credentials in code

### Runtime Security
- Non-root container execution
- Read-only root filesystem where possible
- Regular security scanning in pipeline

## 📊 Monitoring

### CloudWatch Integration
- ECS service metrics and alarms
- Application logs centralized
- Custom metrics for agent performance

### Cost Optimization
- Fargate Spot for non-critical workloads
- S3 lifecycle policies for log retention
- DynamoDB on-demand billing

## 🔧 Local Development

```bash
# Install CDK CLI
npm install -g aws-cdk

# Bootstrap CDK (first time only)
cdk bootstrap

# Synthesize CloudFormation
cdk synth

# Deploy with approval
cdk deploy --context env=staging

# Destroy resources
cdk destroy --context env=staging
```

## 📋 Prerequisites

- AWS CLI configured with appropriate permissions
- Node.js 18+ and npm
- Docker for local container builds
- GitHub token for pipeline integration

## 🚨 Troubleshooting

### Common Issues

1. **Bootstrap Error**: Run `cdk bootstrap` first
2. **Permission Denied**: Check IAM permissions
3. **Resource Conflicts**: Use unique stack names per environment
4. **Build Failures**: Check CodeBuild logs in AWS Console

### Useful Commands

```bash
# Check stack status
aws cloudformation describe-stacks --stack-name AutoDeploy-Network-staging

# View ECS service
aws ecs describe-services --cluster autodeploy-staging --services agent-service

# Check DynamoDB table
aws dynamodb describe-table --table-name agent-states-staging
```
