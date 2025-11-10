import { motion } from 'framer-motion';
import { Bot, Cpu, MemoryStick, Play, CheckCircle } from 'lucide-react';

export default function AgentCard({ agent, onOpen, onApproval }) {
  const statusColors = {
    idle: 'text-gray-400',
    running: 'text-green-400 agent-active',
    alert: 'text-red-400 animate-pulse'
  };

  const statusBg = {
    idle: 'bg-gray-500/20',
    running: 'bg-green-500/20 neon-glow',
    alert: 'bg-red-500/20'
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      whileHover={{ y: -5 }}
      className={`p-6 rounded-xl bg-light-surface dark:bg-dark-surface border border-light-border dark:border-dark-border ${statusBg[agent.status]} transition-all duration-300`}
    >
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center space-x-3">
          <Bot className={`w-6 h-6 ${statusColors[agent.status]}`} />
          <h3 className="font-semibold text-lg">{agent.name}</h3>
        </div>
        <div className={`px-2 py-1 rounded-full text-xs font-medium ${statusColors[agent.status]} ${statusBg[agent.status]}`}>
          {agent.status}
        </div>
      </div>

      <div className="space-y-3 mb-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <Cpu className="w-4 h-4 text-blue-400" />
            <span className="text-sm">CPU</span>
          </div>
          <span className="text-sm font-mono">{agent.cpu}%</span>
        </div>
        
        <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-2">
          <div 
            className="bg-gradient-to-r from-blue-500 to-purple-500 h-2 rounded-full transition-all duration-300"
            style={{ width: `${agent.cpu}%` }}
          />
        </div>

        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <MemoryStick className="w-4 h-4 text-purple-400" />
            <span className="text-sm">Memory</span>
          </div>
          <span className="text-sm font-mono">{agent.memory}%</span>
        </div>
        
        <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-2">
          <div 
            className="bg-gradient-to-r from-purple-500 to-pink-500 h-2 rounded-full transition-all duration-300"
            style={{ width: `${agent.memory}%` }}
          />
        </div>
      </div>

      <div className="flex space-x-2">
        <motion.button
          onClick={() => onOpen(agent)}
          whileHover={{ scale: 1.02 }}
          whileTap={{ scale: 0.98 }}
          className="flex-1 flex items-center justify-center space-x-2 px-4 py-2 bg-blue-500 hover:bg-blue-600 text-white rounded-lg transition-colors neon-glow"
        >
          <Play className="w-4 h-4" />
          <span>Open</span>
        </motion.button>
        
        <motion.button
          onClick={() => onApproval(agent)}
          whileHover={{ scale: 1.02 }}
          whileTap={{ scale: 0.98 }}
          className="flex-1 flex items-center justify-center space-x-2 px-4 py-2 bg-green-500 hover:bg-green-600 text-white rounded-lg transition-colors neon-glow"
        >
          <CheckCircle className="w-4 h-4" />
          <span>Approve</span>
        </motion.button>
      </div>
    </motion.div>
  );
}
