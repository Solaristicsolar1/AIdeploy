import { motion } from 'framer-motion';
import { ArrowRight, Database, Brain, Zap, CheckCircle } from 'lucide-react';

export default function PipelineGraph({ activeStage = 'ingest' }) {
  const stages = [
    { id: 'ingest', name: 'Ingest', icon: Database, color: 'blue' },
    { id: 'analyze', name: 'Analyze', icon: Brain, color: 'purple' },
    { id: 'decide', name: 'Decide', icon: Zap, color: 'yellow' },
    { id: 'act', name: 'Act', icon: CheckCircle, color: 'green' }
  ];

  const getStageStatus = (stageId) => {
    const currentIndex = stages.findIndex(s => s.id === activeStage);
    const stageIndex = stages.findIndex(s => s.id === stageId);
    
    if (stageIndex < currentIndex) return 'completed';
    if (stageIndex === currentIndex) return 'active';
    return 'pending';
  };

  const getStageColors = (stage, status) => {
    const colors = {
      blue: { bg: 'bg-blue-500', text: 'text-blue-400', glow: 'shadow-blue-500/50' },
      purple: { bg: 'bg-purple-500', text: 'text-purple-400', glow: 'shadow-purple-500/50' },
      yellow: { bg: 'bg-yellow-500', text: 'text-yellow-400', glow: 'shadow-yellow-500/50' },
      green: { bg: 'bg-green-500', text: 'text-green-400', glow: 'shadow-green-500/50' }
    };

    const baseColors = colors[stage.color];
    
    switch (status) {
      case 'completed':
        return `${baseColors.bg} text-white shadow-lg ${baseColors.glow}`;
      case 'active':
        return `${baseColors.bg} text-white shadow-xl ${baseColors.glow} animate-glow`;
      default:
        return `bg-gray-300 dark:bg-gray-700 text-gray-500 dark:text-gray-400`;
    }
  };

  return (
    <div className="p-6 bg-light-surface dark:bg-dark-surface rounded-xl border border-light-border dark:border-dark-border">
      <h2 className="text-lg font-semibold mb-6">Agent Pipeline</h2>
      
      <div className="flex items-center justify-between">
        {stages.map((stage, index) => {
          const status = getStageStatus(stage.id);
          const Icon = stage.icon;
          
          return (
            <div key={stage.id} className="flex items-center">
              <motion.div
                initial={{ scale: 0.8, opacity: 0 }}
                animate={{ scale: 1, opacity: 1 }}
                transition={{ delay: index * 0.1 }}
                className="flex flex-col items-center"
              >
                <motion.div
                  className={`w-16 h-16 rounded-full flex items-center justify-center transition-all duration-300 ${getStageColors(stage, status)}`}
                  animate={status === 'active' ? { scale: [1, 1.05, 1] } : {}}
                  transition={{ duration: 2, repeat: Infinity }}
                >
                  <Icon className="w-8 h-8" />
                </motion.div>
                
                <span className="mt-2 text-sm font-medium">{stage.name}</span>
                
                {status === 'active' && (
                  <motion.div
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    className="mt-1 text-xs text-blue-400"
                  >
                    Processing...
                  </motion.div>
                )}
              </motion.div>
              
              {index < stages.length - 1 && (
                <motion.div
                  initial={{ scaleX: 0 }}
                  animate={{ scaleX: 1 }}
                  transition={{ delay: index * 0.1 + 0.2 }}
                  className="flex-1 mx-4"
                >
                  <div className="relative">
                    <ArrowRight className="w-6 h-6 text-gray-400 mx-auto" />
                    {getStageStatus(stages[index + 1].id) !== 'pending' && (
                      <motion.div
                        initial={{ width: 0 }}
                        animate={{ width: '100%' }}
                        transition={{ duration: 0.5, delay: index * 0.2 }}
                        className="absolute top-1/2 left-0 h-0.5 bg-gradient-to-r from-blue-500 to-purple-500 transform -translate-y-1/2"
                      />
                    )}
                  </div>
                </motion.div>
              )}
            </div>
          );
        })}
      </div>
      
      <div className="mt-6 p-4 bg-gray-50 dark:bg-gray-800 rounded-lg">
        <div className="text-sm text-gray-600 dark:text-gray-400">
          Current Stage: <span className="font-semibold text-blue-500">{stages.find(s => s.id === activeStage)?.name}</span>
        </div>
      </div>
    </div>
  );
}
