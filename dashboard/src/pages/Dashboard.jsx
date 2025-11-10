import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Settings } from 'lucide-react';

import AgentCard from '../components/AgentCard';
import RealtimeFeed from '../components/RealtimeFeed';
import PipelineGraph from '../components/PipelineGraph';
import ApprovalModal from '../components/ApprovalModal';
import SettingsPanel from '../components/SettingsPanel';
import ThemeToggle from '../components/ThemeToggle';

export default function Dashboard() {
  const [agents, setAgents] = useState([
    { id: 'planner', name: 'Planner Agent', status: 'running', cpu: 45, memory: 32 },
    { id: 'builder', name: 'Builder Agent', status: 'idle', cpu: 12, memory: 18 },
    { id: 'executor', name: 'Executor Agent', status: 'alert', cpu: 78, memory: 65 },
    { id: 'guardian', name: 'Guardian Agent', status: 'running', cpu: 23, memory: 41 }
  ]);

  const [messages, setMessages] = useState([
    {
      type: 'agent',
      agent: 'Planner Agent',
      content: 'Analyzing deployment requirements for FastAPI application',
      timestamp: Date.now() - 300000
    },
    {
      type: 'agent',
      agent: 'Guardian Agent',
      content: 'Security validation completed - no violations found',
      timestamp: Date.now() - 120000
    }
  ]);

  const [activeStage, setActiveStage] = useState('analyze');
  const [approvalModal, setApprovalModal] = useState({ isOpen: false, request: null });
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [ws, setWs] = useState(null);

  // WebSocket connection
  useEffect(() => {
    const settings = JSON.parse(localStorage.getItem('dashboard-settings') || '{}');
    const wsUrl = settings.wsUrl || process.env.REACT_APP_WS_URL;
    
    if (wsUrl) {
      const websocket = new WebSocket(wsUrl);
      
      websocket.onmessage = (evt) => {
        try {
          const msg = JSON.parse(evt.data);
          updateAgent(msg);
          addToFeed(msg);
        } catch (error) {
          console.error('WebSocket message error:', error);
        }
      };

      websocket.onerror = (error) => {
        console.error('WebSocket error:', error);
      };

      setWs(websocket);

      return () => {
        websocket.close();
      };
    }
  }, []);

  const updateAgent = (msg) => {
    if (msg.type === 'agent_status') {
      setAgents(prev => prev.map(agent => 
        agent.id === msg.agent_id 
          ? { ...agent, status: msg.status, cpu: msg.cpu, memory: msg.memory }
          : agent
      ));
    }
    
    if (msg.type === 'pipeline_stage') {
      setActiveStage(msg.stage);
    }
  };

  const addToFeed = (msg) => {
    if (msg.type === 'agent_log') {
      setMessages(prev => [...prev, {
        type: 'agent',
        agent: msg.agent_name,
        content: msg.message,
        timestamp: Date.now()
      }]);
    }
  };

  const handleSendMessage = (content) => {
    const message = {
      type: 'human',
      content,
      timestamp: Date.now()
    };
    
    setMessages(prev => [...prev, message]);
    
    // Send to WebSocket if connected
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({
        type: 'human_message',
        content
      }));
    }
  };

  const handleAgentOpen = (agent) => {
    console.log('Opening agent:', agent.name);
  };

  const handleApprovalRequest = (agent) => {
    setApprovalModal({
      isOpen: true,
      request: {
        agent: agent.name,
        action: 'Deploy to Production',
        description: 'Agent is requesting permission to deploy the current build to production environment. This action will update the live system.',
        risks: [
          'Potential service downtime during deployment',
          'Risk of introducing bugs to production',
          'Database migration may be required'
        ]
      }
    });
  };

  const handleApprove = (request) => {
    addToFeed({
      type: 'agent_log',
      agent_name: 'System',
      message: `✅ Approved: ${request.action} for ${request.agent}`
    });
  };

  const handleReject = (request) => {
    addToFeed({
      type: 'agent_log',
      agent_name: 'System',
      message: `❌ Rejected: ${request.action} for ${request.agent}`
    });
  };

  return (
    <div className="min-h-screen bg-light-bg dark:bg-dark-bg transition-colors duration-300">
      <div className="container mx-auto px-4 py-6">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="flex items-center justify-between mb-8"
        >
          <div>
            <h1 className="text-3xl font-bold bg-gradient-to-r from-blue-500 to-purple-500 bg-clip-text text-transparent">
              AI Agent Dashboard
            </h1>
            <p className="text-gray-600 dark:text-gray-400 mt-1">
              Monitor and collaborate with autonomous agents
            </p>
          </div>
          
          <div className="flex items-center space-x-4">
            <ThemeToggle />
            <motion.button
              onClick={() => setSettingsOpen(true)}
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.95 }}
              className="p-2 rounded-full bg-light-surface dark:bg-dark-surface border border-light-border dark:border-dark-border neon-glow"
            >
              <Settings className="w-5 h-5" />
            </motion.button>
          </div>
        </motion.div>

        {/* Pipeline Visualization */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="mb-8"
        >
          <PipelineGraph activeStage={activeStage} />
        </motion.div>

        {/* Main Content Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Agent Cards */}
          <motion.div
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.2 }}
            className="lg:col-span-2"
          >
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {agents.map((agent, index) => (
                <motion.div
                  key={agent.id}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.3 + index * 0.1 }}
                >
                  <AgentCard
                    agent={agent}
                    onOpen={handleAgentOpen}
                    onApproval={handleApprovalRequest}
                  />
                </motion.div>
              ))}
            </div>
          </motion.div>

          {/* Chat Feed */}
          <motion.div
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.4 }}
            className="h-96 lg:h-auto"
          >
            <RealtimeFeed
              messages={messages}
              onSendMessage={handleSendMessage}
            />
          </motion.div>
        </div>
      </div>

      {/* Modals */}
      <ApprovalModal
        isOpen={approvalModal.isOpen}
        onClose={() => setApprovalModal({ isOpen: false, request: null })}
        request={approvalModal.request}
        onApprove={handleApprove}
        onReject={handleReject}
      />

      <SettingsPanel
        isOpen={settingsOpen}
        onClose={() => setSettingsOpen(false)}
      />
    </div>
  );
}
