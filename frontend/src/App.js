import React, { useState, useEffect } from 'react';
import './App.css';

function App() {
  const [agents, setAgents] = useState([]);
  const [messages, setMessages] = useState([]);
  const [ws, setWs] = useState(null);
  const [taskId, setTaskId] = useState('');

  useEffect(() => {
    const websocket = new WebSocket('ws://localhost:8000/ws');
    
    websocket.onmessage = (event) => {
      const data = JSON.parse(event.data);
      
      if (data.type === 'agent_created') {
        setAgents(prev => [...prev, data.agent]);
        setMessages(prev => [...prev, {
          id: Date.now(),
          type: 'system',
          content: `Agent ${data.agent.type} created for task ${data.agent.task_id}`,
          timestamp: new Date().toISOString()
        }]);
      }
    };
    
    setWs(websocket);
    return () => websocket.close();
  }, []);

  const createTask = () => {
    if (ws && taskId) {
      ws.send(JSON.stringify({
        type: 'create_task',
        task_id: taskId
      }));
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-blue-900 to-violet-900 text-white">
      <div className="container mx-auto p-6">
        <h1 className="text-4xl font-bold mb-8 bg-gradient-to-r from-blue-400 to-violet-400 bg-clip-text text-transparent">
          AutoDeploy AI
        </h1>
        
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Control Panel */}
          <div className="bg-gray-800/50 backdrop-blur rounded-lg p-6 border border-gray-700">
            <h2 className="text-xl font-semibold mb-4">Control Panel</h2>
            <div className="space-y-4">
              <input
                type="text"
                placeholder="Task ID"
                value={taskId}
                onChange={(e) => setTaskId(e.target.value)}
                className="w-full p-2 bg-gray-700 rounded border border-gray-600 text-white"
              />
              <button
                onClick={createTask}
                className="w-full bg-gradient-to-r from-blue-500 to-violet-500 hover:from-blue-600 hover:to-violet-600 p-2 rounded font-medium"
              >
                Create Task
              </button>
            </div>
          </div>

          {/* Agent Status */}
          <div className="bg-gray-800/50 backdrop-blur rounded-lg p-6 border border-gray-700">
            <h2 className="text-xl font-semibold mb-4">Active Agents</h2>
            <div className="space-y-2">
              {agents.map(agent => (
                <div key={agent.id} className="flex items-center justify-between p-2 bg-gray-700/50 rounded">
                  <span className="capitalize">{agent.type}</span>
                  <span className="text-green-400 text-sm">{agent.status}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Chat Feed */}
          <div className="bg-gray-800/50 backdrop-blur rounded-lg p-6 border border-gray-700">
            <h2 className="text-xl font-semibold mb-4">Activity Feed</h2>
            <div className="space-y-2 max-h-96 overflow-y-auto">
              {messages.map(msg => (
                <div key={msg.id} className="p-2 bg-gray-700/30 rounded text-sm">
                  <div className="text-gray-400 text-xs">
                    {new Date(msg.timestamp).toLocaleTimeString()}
                  </div>
                  <div>{msg.content}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;
