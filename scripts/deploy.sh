#!/bin/bash

set -e

ENV=${1:-staging}
REGION=${AWS_REGION:-us-east-1}

echo "🚀 Deploying AutoDeploy AI to $ENV environment in $REGION"

# Validate environment
if [[ "$ENV" != "staging" && "$ENV" != "prod" ]]; then
    echo "❌ Invalid environment. Use 'staging' or 'prod'"
    exit 1
fi

# Check AWS credentials
if ! aws sts get-caller-identity > /dev/null 2>&1; then
    echo "❌ AWS credentials not configured"
    exit 1
fi

# Install dependencies
echo "📦 Installing dependencies..."
cd infrastructure
npm install

# Bootstrap CDK (if needed)
echo "🔧 Bootstrapping CDK..."
cdk bootstrap aws://$(aws sts get-caller-identity --query Account --output text)/$REGION

# Deploy stacks
echo "🏗️  Deploying infrastructure..."
cdk deploy --context env=$ENV --require-approval never --all

echo "✅ Deployment completed successfully!"
echo "📊 Check the AWS Console for resource details"

# Output important endpoints
echo ""
echo "🔗 Important endpoints:"
aws cloudformation describe-stacks \
    --stack-name "AutoDeploy-Compute-$ENV" \
    --query 'Stacks[0].Outputs[?OutputKey==`ApiEndpoint`].OutputValue' \
    --output text 2>/dev/null | sed 's/^/   API Gateway: /'

aws cloudformation describe-stacks \
    --stack-name "AutoDeploy-Data-$ENV" \
    --query 'Stacks[0].Outputs[?OutputKey==`StateTableName`].OutputValue' \
    --output text 2>/dev/null | sed 's/^/   DynamoDB Table: /'
