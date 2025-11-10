# AutoDeploy AI

**Autonomous CI/CD system powered by AI agents that automatically handle code deployment from PR merge to production.**

## What This Project Does

AutoDeploy AI eliminates manual DevOps work by using AI agents to automatically:

1. **Detect when code is merged** to your main branch
2. **Analyze the changes** and determine the best deployment strategy  
3. **Generate CI/CD configurations** automatically
4. **Check security and compliance** before deployment
5. **Execute the deployment** with real-time monitoring
6. **Roll back automatically** if issues are detected

## The Problem We Solve

**Traditional DevOps Process:**
```
Developer merges PR → DevOps engineer reviews changes → Manually updates CI/CD → 
Security team reviews → Manual deployment → Manual monitoring → Manual rollback
⏱️ Time: 2-4 hours | 👥 People: 3-4 | 🐛 Error-prone: High
```

**With AutoDeploy AI:**
```
Developer merges PR → AI agents handle everything automatically → Deployment complete
⏱️ Time: 5-15 minutes | 👥 People: 0 | 🐛 Error-prone: Low
```

## How It Works

### 🤖 AI Agents

**Planner Agent**
- Analyzes your code changes
- Determines impact (infrastructure, code, tests)
- Selects deployment strategy (rolling, blue-green, canary)

**Builder Agent**  
- Generates buildspec.yml files
- Creates Dockerfiles
- Updates CI/CD configurations

**Guardian Agent**
- Scans for security vulnerabilities
- Checks compliance rules
- Requests human approval for risky changes

**Executor Agent**
- Triggers AWS CodePipeline
- Monitors deployment progress
- Handles rollbacks on failure

### 🔄 Workflow Example

```mermaid
graph LR
    A[PR Merged] --> B[Planner Analyzes]
    B --> C[Builder Updates CI/CD]
    C --> D[Guardian Security Check]
    D --> E[Executor Deploys]
    E --> F[Monitor & Rollback if Needed]
```

## Real-World Use Cases

### Startup (5-10 developers)
- **Problem**: No dedicated DevOps engineer
- **Solution**: Developers push code, AI handles deployment
- **Benefit**: Focus on product, not infrastructure

### Scale-up (50-100 developers)  
- **Problem**: DevOps team bottleneck
- **Solution**: AI handles routine deployments
- **Benefit**: DevOps team focuses on architecture

### Enterprise (500+ developers)
- **Problem**: Inconsistent deployment practices
- **Solution**: Standardized AI-driven deployments
- **Benefit**: Compliance, audit trails, reliability

## Technology Stack

**AI & Reasoning**
- Strand Agentic AI framework for agent orchestration
- AWS Bedrock Claude Sonnet 4 for decision making
- Amazon Q Developer for code analysis
- **Direct AWS tool integration** for real-time AWS service operations

**Infrastructure**
- AWS ECS Fargate for agent runtime
- DynamoDB for state persistence
- S3 for log storage
- CodePipeline for CI/CD execution

**Frontend**
- React + TailwindCSS dashboard
- WebSocket for real-time updates
- Claude-inspired UI design

## Quick Start

### Prerequisites
- AWS Account with admin permissions
- GitHub repository
- Node.js 18+ and Python 3.11+

### Development Setup

After cloning the repository, install dependencies for each component:

**Frontend:**
```bash
cd frontend
npm install
```

**Dashboard:**
```bash
cd dashboard
npm install
```

**Backend:**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

**Infrastructure:**
```bash
cd infrastructure
npm install
```

### 1. Deploy Infrastructure
```bash
cd infrastructure
cdk deploy --context env=staging
```

### 2. Start Dashboard
```bash
cd dashboard  
npm run dev
# Opens at http://localhost:3000
```

### 3. Run Demo Scenario
```bash
cd scenarios
python run_scenario.py
# Simulates complete PR → deployment workflow
```

## Security & Compliance

### Audit Logging
- Every agent action logged with encryption
- CloudWatch integration for monitoring
- 30-day retention with automatic cleanup

### Human Approval System
- Automatic approval for low-risk changes
- Human approval required for:
  - Production deployments
  - Infrastructure changes  
  - Security violations
  - Public resource creation

### Compliance Checking
- Scans CloudFormation/Terraform templates
- Detects security violations (public S3, open security groups)
- Compliance scoring with automatic thresholds

### Automatic Rollback
- Pre-deployment snapshots
- Real-time failure detection
- Automatic rollback triggers:
  - High error rates (>10 errors/5min)
  - Service unavailability
  - Performance degradation

## Dashboard Features

### Real-Time Monitoring
- Live agent status with CPU/memory usage
- Pipeline progress visualization
- Interactive chat feed with agents
- Deployment metrics and success rates

### Human Oversight
- Approval modals for high-risk deployments
- One-click approve/reject with risk assessment
- Complete audit trail of all decisions
- Ability to abort deployments at any time

## Configuration

### Environment Variables
```bash
# AWS Configuration
AWS_REGION=us-east-1
DYNAMODB_TABLE=agent-states
S3_BUCKET=agent-logs

# AI Configuration  
BEDROCK_MODEL_ID=anthropic.claude-3-sonnet-20240229-v1:0
GITHUB_TOKEN=your_github_token

# Dashboard
REACT_APP_WS_URL=ws://localhost:8765
```

### Deployment Strategies
- **Direct**: Simple deployments for low-risk changes
- **Rolling**: Gradual replacement for standard updates
- **Blue-Green**: Zero-downtime for critical services
- **Canary**: Gradual rollout for high-risk changes

## Benefits

### For Developers
- **10x faster deployments** (minutes vs hours)
- **Zero DevOps knowledge required**
- **Immediate feedback** on deployment status
- **Confidence in deployments** with automatic rollback

### For DevOps Teams  
- **Standardized processes** across all projects
- **Reduced manual work** by 80%
- **Complete visibility** with audit trails
- **Focus on architecture** instead of routine deployments

### For Organizations
- **Faster time to market** with reduced deployment bottlenecks
- **Lower operational costs** with automation
- **Improved security** with automated compliance
- **Better reliability** with consistent processes

## Example Scenarios

### Scenario 1: Simple Web App
```bash
git push origin main
# AI agents automatically:
# 1. Detect React app changes
# 2. Generate Dockerfile
# 3. Create buildspec.yml  
# 4. Deploy to staging
# 5. Run tests
# 6. Deploy to production
# Time: 5 minutes
```

### Scenario 2: Microservices Update
```bash
git push origin feature/new-api
# AI agents automatically:
# 1. Detect API changes
# 2. Update infrastructure templates
# 3. Generate database migration
# 4. Request human approval (infrastructure change)
# 5. Deploy with blue-green strategy
# 6. Monitor and validate
# Time: 12 minutes + approval time
```

### Scenario 3: Hotfix Deployment
```bash
git push origin hotfix/critical-bug
# AI agents automatically:
# 1. Detect critical priority
# 2. Fast-track deployment
# 3. Skip non-essential tests
# 4. Deploy with immediate monitoring
# 5. Alert on-call team
# Time: 3 minutes
```

## Project Structure

```
AutoDeploy AI/
├── agents/                 # AI agent implementations
│   ├── strand_system.py   # Main agent orchestration
│   ├── strand_agents.py   # Individual agent classes
│   └── memory.py          # Persistent state management
├── dashboard/             # React frontend
│   ├── src/components/    # UI components
│   └── src/utils/         # WebSocket & API utilities
├── infrastructure/        # AWS CDK deployment
│   ├── lib/              # CDK stack definitions
│   └── bin/              # CDK app entry point
├── mcp_server/           # Tool server for agents
│   ├── main.py           # FastAPI server
│   └── tools.py          # AWS/GitHub integrations
├── scenarios/            # Demo workflows
│   ├── run_scenario.py   # Complete demo
│   └── websocket_server.py # Real-time updates
└── security/             # Compliance & audit
    ├── audit_logger.py   # Comprehensive logging
    ├── compliance_checker.py # IaC scanning
    └── rollback_manager.py # Failure recovery
```

## Getting Help

- **Documentation**: Detailed guides in each directory
- **Examples**: Working scenarios in `/scenarios`
- **Issues**: GitHub Issues for bug reports
- **Discussions**: GitHub Discussions for questions

## License

MIT License - See LICENSE for details.

---

**AutoDeploy AI transforms your deployment pipeline from manual, error-prone processes to intelligent, autonomous workflows that scale with your team.**
