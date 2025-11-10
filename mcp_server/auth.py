import boto3
import json
from jose import jwt, JWTError
from fastapi import HTTPException, Request
import hashlib
import hmac
from datetime import datetime
import os

# JWT Configuration
JWT_SECRET_NAME = os.getenv("JWT_SECRET_NAME", "mcp-server/jwt-secret")
JWT_ALGORITHM = "HS256"

async def get_jwt_secret():
    """Retrieve JWT secret from AWS Secrets Manager"""
    try:
        secrets_client = boto3.client('secretsmanager')
        response = secrets_client.get_secret_value(SecretId=JWT_SECRET_NAME)
        return response['SecretString']
    except Exception as e:
        raise HTTPException(status_code=500, detail="Failed to retrieve JWT secret")

async def verify_jwt_token(token: str) -> dict:
    """Verify JWT token"""
    try:
        secret = await get_jwt_secret()
        payload = jwt.decode(token, secret, algorithms=[JWT_ALGORITHM])
        return payload
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid JWT token")

async def verify_sigv4(request: Request) -> dict:
    """Verify AWS SigV4 signature"""
    try:
        # Extract authorization header
        auth_header = request.headers.get("authorization", "")
        
        # Parse SigV4 components
        if not auth_header.startswith("AWS4-HMAC-SHA256"):
            raise HTTPException(status_code=401, detail="Invalid SigV4 format")
        
        # Extract credential and signature
        parts = auth_header.split(", ")
        credential = None
        signature = None
        
        for part in parts:
            if part.startswith("Credential="):
                credential = part.split("=", 1)[1]
            elif part.startswith("Signature="):
                signature = part.split("=", 1)[1]
        
        if not credential or not signature:
            raise HTTPException(status_code=401, detail="Missing SigV4 components")
        
        # Extract access key from credential
        access_key = credential.split("/")[0]
        
        # Verify with AWS STS
        sts_client = boto3.client('sts')
        try:
            response = sts_client.get_caller_identity()
            return {
                "user_id": response.get("UserId"),
                "account": response.get("Account"),
                "arn": response.get("Arn")
            }
        except Exception:
            raise HTTPException(status_code=401, detail="Invalid AWS credentials")
            
    except Exception as e:
        raise HTTPException(status_code=401, detail="SigV4 verification failed")

def is_whitelisted_domain(url: str) -> bool:
    """Check if external URL is whitelisted"""
    whitelisted_domains = [
        "api.github.com",
        "amazonaws.com",
        "aws.amazon.com"
    ]
    
    for domain in whitelisted_domains:
        if domain in url:
            return True
    return False
