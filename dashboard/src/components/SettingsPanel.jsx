import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { X, Save, Settings } from 'lucide-react';

export default function SettingsPanel({ isOpen, onClose }) {
  const [settings, setSettings] = useState({
    wsUrl: '',
    apiKey: '',
    environment: 'dev'
  });

  useEffect(() => {
    // Load settings from localStorage
    const saved = localStorage.getItem('dashboard-settings');
    if (saved) {
      setSettings(JSON.parse(saved));
    } else {
      // Set defaults from environment variables
      setSettings({
        wsUrl: process.env.REACT_APP_WS_URL || 'wss://agent-stream.example/ws',
        apiKey: process.env.REACT_APP_BEDROCK_MODEL_ID || '',
        environment: process.env.REACT_APP_ENV || 'dev'
      });
    }
  }, []);

  const handleSave = () => {
    localStorage.setItem('dashboard-settings', JSON.stringify(settings));
    onClose();
  };

  const handleChange = (field, value) => {
    setSettings(prev => ({ ...prev, [field]: value }));
  };

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 bg-black/50 backdrop-blur-sm z-40"
            onClick={onClose}
          />
          
          <motion.div
            initial={{ x: '100%' }}
            animate={{ x: 0 }}
            exit={{ x: '100%' }}
            transition={{ type: 'spring', damping: 25, stiffness: 200 }}
            className="fixed right-0 top-0 h-full w-96 bg-light-surface dark:bg-dark-surface border-l border-light-border dark:border-dark-border shadow-2xl z-50"
          >
            <div className="p-6 border-b border-light-border dark:border-dark-border">
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-3">
                  <Settings className="w-6 h-6 text-blue-500" />
                  <h2 className="text-xl font-semibold">Settings</h2>
                </div>
                <button
                  onClick={onClose}
                  className="p-1 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg transition-colors"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>
            </div>

            <div className="p-6 space-y-6">
              <div>
                <label className="block text-sm font-medium mb-2">
                  WebSocket URL
                </label>
                <input
                  type="text"
                  value={settings.wsUrl}
                  onChange={(e) => handleChange('wsUrl', e.target.value)}
                  placeholder="wss://agent-stream.example/ws"
                  className="w-full px-3 py-2 bg-gray-100 dark:bg-gray-800 border border-gray-300 dark:border-gray-600 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
                />
              </div>

              <div>
                <label className="block text-sm font-medium mb-2">
                  Bedrock Model API Key
                </label>
                <input
                  type="password"
                  value={settings.apiKey}
                  onChange={(e) => handleChange('apiKey', e.target.value)}
                  placeholder="Enter your API key"
                  className="w-full px-3 py-2 bg-gray-100 dark:bg-gray-800 border border-gray-300 dark:border-gray-600 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
                />
              </div>

              <div>
                <label className="block text-sm font-medium mb-2">
                  Environment
                </label>
                <select
                  value={settings.environment}
                  onChange={(e) => handleChange('environment', e.target.value)}
                  className="w-full px-3 py-2 bg-gray-100 dark:bg-gray-800 border border-gray-300 dark:border-gray-600 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
                >
                  <option value="dev">Development</option>
                  <option value="stage">Staging</option>
                  <option value="prod">Production</option>
                </select>
              </div>

              <div className="pt-4 border-t border-light-border dark:border-dark-border">
                <motion.button
                  onClick={handleSave}
                  whileHover={{ scale: 1.02 }}
                  whileTap={{ scale: 0.98 }}
                  className="w-full flex items-center justify-center space-x-2 px-4 py-3 bg-blue-500 hover:bg-blue-600 text-white rounded-lg transition-colors neon-glow"
                >
                  <Save className="w-4 h-4" />
                  <span>Save Settings</span>
                </motion.button>
              </div>

              <div className="text-xs text-gray-500 space-y-1">
                <p>• Settings are stored locally in your browser</p>
                <p>• WebSocket connection will reconnect automatically</p>
                <p>• API key is used for Bedrock Claude Sonnet 4</p>
              </div>
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}
