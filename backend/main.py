from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
import asyncio
import json
from datetime import datetime
from typing import Dict, List
import redis
import os

app = FastAPI(title="AutoDeploy AI")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Redis for state management
redis_client = redis.Redis(host=os.getenv('REDIS_HOST', 'localhost'), port=6379, decode_responses=True)

class AgentManager:
    def __init__(self):
        self.agents = {}
        self.active_tasks = {}
        
    async def create_agent(self, agent_type: str, task_id: str):
        agent = {
            'id': f"{agent_type}_{task_id}",
            'type': agent_type,
            'status': 'active',
            'created_at': datetime.utcnow().isoformat(),
            'task_id': task_id
        }
        self.agents[agent['id']] = agent
        redis_client.hset(f"agent:{agent['id']}", mapping=agent)
        return agent

agent_manager = AgentManager()

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            
            if message['type'] == 'create_task':
                task_id = message['task_id']
                agents = ['planner', 'developer', 'devops', 'validator']
                
                for agent_type in agents:
                    agent = await agent_manager.create_agent(agent_type, task_id)
                    await websocket.send_text(json.dumps({
                        'type': 'agent_created',
                        'agent': agent
                    }))
                    
    except Exception as e:
        print(f"WebSocket error: {e}")

@app.get("/")
async def root():
    return {"message": "AutoDeploy AI Backend", "status": "running"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
