# AutoDeploy AI - Project Overview

## Core Purpose
Autonomous CI/CD system that uses AI agents to automatically handle deployments from PR merge to production, eliminating manual DevOps work.

## Key Components

### 1. AI Agents (Strand Framework)
- **Planner**: Analyzes code changes, determines deployment strategy
- **Builder**: Generates CI/CD configs (buildspec.yml, Dockerfiles)  
- **Guardian**: Security scanning, compliance checking, approval workflows
- **Executor**: Triggers pipelines, monitors deployments, handles rollbacks

### 2. Dashboard (React + TailwindCSS)
- Real-time agent monitoring with WebSocket updates
- Interactive chat feed with agents
- Human approval system for high-risk deployments
- Pipeline visualization and progress tracking

### 3. Infrastructure (AWS CDK)
- ECS Fargate for agent runtime
- DynamoDB for state persistence
- S3 for log storage
- CodePipeline for CI/CD execution

### 4. Security & Compliance
- Complete audit logging with encryption
- Infrastructure compliance scanning
- Automatic rollback on failure detection
- TLS 1.3 encrypted communication

## Workflow
1. Developer merges PR
2. Planner analyzes changes
3. Builder updates CI/CD configs
4. Guardian validates security
5. Executor deploys with monitoring
6. Automatic rollback if issues detected

## Benefits
- 10x faster deployments (5-15 minutes vs 2-4 hours)
- Zero DevOps knowledge required for developers
- Enterprise security with audit trails
- Automatic compliance checking and rollback
