# AI Agent Dashboard

Modern, Claude-inspired dashboard for monitoring and collaborating with autonomous AI agents. Built with React, TailwindCSS, and Framer Motion.

## 🎨 Features

- **Sleek Dark/Light Theme** - Claude-inspired design with smooth transitions
- **Real-time Agent Monitoring** - Live status, CPU, and memory tracking
- **Interactive Chat Feed** - WebSocket-powered agent communication
- **Pipeline Visualization** - Visual workflow with active stage highlighting  
- **Approval System** - Human-in-the-loop decision making
- **AWS Bedrock Integration** - Claude Sonnet 4 for reasoning and summaries

## 🚀 Quick Start

```bash
# Install dependencies
npm install

# Copy environment template
cp .env.example .env

# Start development server
npm run dev
```

## 🔧 Configuration

### Environment Variables

```bash
# WebSocket URL for agent communication
REACT_APP_WS_URL=wss://your-websocket-endpoint/ws

# AWS Bedrock configuration
REACT_APP_AWS_REGION=us-west-2
REACT_APP_BEDROCK_MODEL_ID=anthropic.claude-3-sonnet-20240229-v1:0

# Environment setting
REACT_APP_ENV=development
```

### WebSocket Message Format

```javascript
// Agent status update
{
  "type": "agent_status",
  "agent_id": "planner",
  "status": "running",
  "cpu": 45,
  "memory": 32
}

// Agent log message
{
  "type": "agent_log", 
  "agent_name": "Planner Agent",
  "message": "Analyzing deployment requirements",
  "timestamp": 1699123456789
}

// Pipeline stage update
{
  "type": "pipeline_update",
  "stage": "analyze"
}
```

## 🎯 Components

### AgentCard
- Real-time status indicators with neon glow effects
- CPU/Memory usage bars with gradient animations
- Action buttons for opening and approval requests

### RealtimeFeed  
- ChatGPT-style message feed with auto-scroll
- Human operator input for sending commands
- Smooth message animations with Framer Motion

### PipelineGraph
- Visual workflow: Ingest → Analyze → Decide → Act
- Active stage highlighting with pulsing animations
- Gradient progress indicators

### ApprovalModal
- Human-in-the-loop approval system
- Risk assessment display
- Approve/Reject actions with logging

### SettingsPanel
- Slide-over configuration panel
- WebSocket URL and API key management
- Environment selection (Dev/Stage/Prod)
- Local storage persistence

## 🔗 Backend Integration

### AWS Bedrock Example

```javascript
import { BedrockClient } from './utils/bedrock';

const bedrock = new BedrockClient('us-west-2');

// Summarize agent events
const summary = await bedrock.summarizeAgentEvents(events);

// Generate insights
const insights = await bedrock.generateInsights(agentData);
```

### WebSocket Integration

```javascript
import { WebSocketManager } from './utils/websocket';

const wsManager = new WebSocketManager(
  'wss://your-endpoint/ws',
  handleMessage,
  handleError
);

wsManager.connect();
```

## 🎨 Theme System

The dashboard uses Tailwind's class-based dark mode:

```css
/* Dark theme (default) */
.dark {
  --bg-color: #0F172A;
  --surface-color: #1E293B;
  --border-color: #334155;
}

/* Light theme */
.light {
  --bg-color: #F9FAFB;
  --surface-color: #FFFFFF;
  --border-color: #E5E7EB;
}
```

## 🚀 Deployment

```bash
# Build for production
npm run build

# Preview production build
npm run preview
```

## 🔧 Architecture

```
src/
├── components/          # Reusable UI components
│   ├── AgentCard.jsx   # Agent status cards
│   ├── RealtimeFeed.jsx # Chat-style message feed
│   ├── PipelineGraph.jsx # Workflow visualization
│   ├── ApprovalModal.jsx # Human approval system
│   ├── SettingsPanel.jsx # Configuration panel
│   └── ThemeToggle.jsx  # Dark/light mode toggle
├── pages/
│   └── Dashboard.jsx    # Main dashboard page
├── utils/
│   ├── websocket.js     # WebSocket management
│   └── bedrock.js       # AWS Bedrock integration
└── index.css           # Tailwind + custom styles
```

## 🎯 Key Features

- **Responsive Design** - Works on desktop, tablet, and mobile
- **Accessibility** - WCAG compliant with proper focus management
- **Performance** - Optimized animations and efficient re-renders
- **Extensible** - Easy to add new agents and integrations
- **Real-time** - WebSocket-powered live updates
- **AI-Powered** - Bedrock integration for intelligent summaries
