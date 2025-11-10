# AutoDeploy AI Scenarios

## 🎯 Available Scenarios

### 1. Complete PR Merge Scenario (`run_scenario.py`)
End-to-end autonomous deployment from PR merge to production.

### 2. Deployment Target Selection (`deployment_target_scenario.py`)
Interactive scenario where AI agent asks user to choose deployment target:

**Available Targets:**
- **Amazon EC2** - Virtual servers with full control
- **AWS Lambda** - Serverless functions  
- **Amazon ECS on EC2** - Containerized apps on EC2 instances
- **Amazon ECS on Fargate** - Serverless containers
- **Amazon EKS** - Managed Kubernetes service

## 🚀 Quick Start

### Run Deployment Target Selection
```bash
cd scenarios  
python deployment_target_scenario.py
```

## 🤖 How It Works

### 1. Application Analysis
Agent analyzes your code to understand:
- Programming language (Python, Node.js, Java)
- Application type (API, frontend, microservices)
- Containerization (Dockerfile present)
- Complexity level (number of changed files)

### 2. AI Recommendations
Based on analysis, agent provides scored recommendations:
```
🤖 AI Recommendations based on your application:

1. AWS Lambda (Score: 90/100)
   📝 Serverless functions
   ✨ Best for: Event-driven, microservices, APIs
   💰 Cost: Low | 🔧 Complexity: Low
   🎯 Why: API application perfect for serverless
```

### 3. User Selection
Interactive menu with all deployment options and detailed explanations.

### 4. Automatic Configuration
Agent generates platform-specific CI/CD configurations:
- **Lambda**: ZIP deployment with buildspec
- **ECS**: Docker build and push to ECR
- **EC2**: Application packaging and deployment scripts
- **Kubernetes**: Container build and kubectl deployment

## 📊 Example Output

```
🚀 Starting Deployment Target Selection Scenario
============================================================

📋 Step 1: Analyzing application characteristics...
⚙️  Configuring deployment for Amazon ECS on Fargate...
🛡️  Performing security validation...
🚀 Deploying to Amazon ECS on Fargate...

============================================================
📊 DEPLOYMENT SCENARIO RESULTS
============================================================
✅ Successfully deployed to ecs-fargate
🌐 Deployment URL: https://my-api-app.us-east-1.elb.amazonaws.com
```

## 🔧 Benefits

- **No DevOps expertise required** - AI guides deployment decisions
- **Platform-specific optimization** - Configurations tailored to each target
- **Cost awareness** - Recommendations consider cost implications
- **Interactive guidance** - Clear explanations for each option
