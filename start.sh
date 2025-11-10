#!/bin/bash

echo "Starting AutoDeploy AI..."

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "Docker is not running. Please start Docker first."
    exit 1
fi

# Build and start services
docker-compose up --build -d

echo "Services starting..."
echo "Backend: http://localhost:8000"
echo "Frontend: http://localhost:3000"
echo "Redis: localhost:6379"

# Wait for services to be ready
sleep 5

echo "AutoDeploy AI is ready!"
echo "Open http://localhost:3000 to access the dashboard"
