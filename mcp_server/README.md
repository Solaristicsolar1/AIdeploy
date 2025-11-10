# Secure MCP Server

Self-hosted Model Context Protocol (MCP) server with authenticated access to AWS services, GitHub, and CodePipeline management.

## Features

- **AWS Tool**: Authenticated boto3 access to AWS services
- **GitHub Tool**: Repository commits, pull requests, and workflows
- **Pipeline Tool**: Start/stop/query AWS CodePipeline states  
- **Log Tool**: Send structured JSON logs to CloudWatch
- **Security**: JWT and AWS SigV4 authentication
- **Validation**: JSON schema validation for all requests
- **Logging**: Complete request/response audit trail

## Quick Start

### Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Set environment variables
cp .env.example .env
# Edit .env with your credentials

# Run server
python main.py
```

### Docker Deployment

```bash
# Build and run
docker-compose up --build

# Or build manually
docker build -t mcp-server .
docker run -p 8000:8000 -e GITHUB_TOKEN=your_token mcp-server
```

## Authentication

### JWT Authentication
Store JWT secret in AWS Secrets Manager:
```bash
aws secretsmanager create-secret \
  --name "mcp-server/jwt-secret" \
  --secret-string "your-jwt-secret-key"
```

### AWS SigV4 Authentication
Configure AWS credentials via:
- Environment variables
- AWS credentials file
- IAM roles (recommended for EC2/Lambda)

## API Endpoints

### AWS Tool
```bash
curl -X POST http://localhost:8000/tools/aws \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "tool": "aws",
    "params": {
      "service": "s3",
      "operation": "list_buckets",
      "parameters": {}
    }
  }'
```

### GitHub Tool
```bash
curl -X POST http://localhost:8000/tools/github \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "tool": "github", 
    "params": {
      "action": "commits",
      "repo": "owner/repository",
      "parameters": {"per_page": 10}
    }
  }'
```

### Pipeline Tool
```bash
curl -X POST http://localhost:8000/tools/pipeline \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "tool": "pipeline",
    "params": {
      "action": "start",
      "pipeline_name": "my-pipeline"
    }
  }'
```

### Log Tool
```bash
curl -X POST http://localhost:8000/tools/log \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "tool": "log",
    "params": {
      "log_group": "mcp-server-logs",
      "message": {"event": "deployment", "status": "success"}
    }
  }'
```

## Testing

```bash
# Run tests
pytest test_server.py -v

# Run with coverage
pytest test_server.py --cov=. --cov-report=html
```

## Security Features

- **Domain Whitelisting**: Only allows calls to approved external APIs
- **Request Logging**: All requests logged to CloudWatch
- **Schema Validation**: Strict JSON schema validation
- **Non-root Container**: Runs as non-privileged user
- **Health Checks**: Built-in health monitoring

## Configuration

Environment variables:
- `AWS_DEFAULT_REGION`: AWS region (default: us-east-1)
- `JWT_SECRET_NAME`: Secrets Manager secret name
- `GITHUB_TOKEN`: GitHub personal access token
- `HOST`: Server host (default: 0.0.0.0)
- `PORT`: Server port (default: 8000)
