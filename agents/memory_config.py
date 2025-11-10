import os

# DynamoDB Configuration
DYNAMODB_TABLE_NAME = os.getenv("DYNAMODB_TABLE_NAME", "agent-states")
DYNAMODB_REGION = os.getenv("AWS_DEFAULT_REGION", "us-east-1")

# S3 Configuration  
S3_BUCKET_NAME = os.getenv("S3_BUCKET_NAME", "agent-logs-bucket")
S3_REGION = os.getenv("AWS_DEFAULT_REGION", "us-east-1")

# Redis Configuration
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", None)

# Memory Management Settings
LARGE_DATA_THRESHOLD = int(os.getenv("LARGE_DATA_THRESHOLD", "10000"))  # 10KB
STATE_TTL_DAYS = int(os.getenv("STATE_TTL_DAYS", "30"))
REDIS_CACHE_TTL = int(os.getenv("REDIS_CACHE_TTL", "3600"))  # 1 hour
MAX_ACTION_HISTORY = int(os.getenv("MAX_ACTION_HISTORY", "100"))

# Auto-save triggers
AUTO_SAVE_KEYS = [
    "current_task",
    "last_result", 
    "error_state",
    "deployment_status",
    "pipeline_execution"
]
