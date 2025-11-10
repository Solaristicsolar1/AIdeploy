import asyncio
import websockets
import json
from typing import Set, Dict, Any
from datetime import datetime

class WebSocketServer:
    def __init__(self, host: str = "localhost", port: int = 8765):
        self.host = host
        self.port = port
        self.clients: Set[websockets.WebSocketServerProtocol] = set()
        self.scenario_manager = None
        
    async def register_client(self, websocket):
        """Register a new WebSocket client"""
        self.clients.add(websocket)
        print(f"📱 Client connected. Total clients: {len(self.clients)}")
        
        # Send initial status
        await self.send_to_client(websocket, {
            'type': 'connection_established',
            'timestamp': datetime.utcnow().isoformat(),
            'message': 'Connected to AutoDeploy AI'
        })
    
    async def unregister_client(self, websocket):
        """Unregister a WebSocket client"""
        self.clients.discard(websocket)
        print(f"📱 Client disconnected. Total clients: {len(self.clients)}")
    
    async def send_to_client(self, websocket, message: Dict[str, Any]):
        """Send message to a specific client"""
        try:
            await websocket.send(json.dumps(message))
        except websockets.exceptions.ConnectionClosed:
            await self.unregister_client(websocket)
    
    async def broadcast_to_all(self, message: Dict[str, Any]):
        """Broadcast message to all connected clients"""
        if not self.clients:
            return
        
        message_json = json.dumps(message)
        disconnected_clients = set()
        
        for client in self.clients:
            try:
                await client.send(message_json)
            except websockets.exceptions.ConnectionClosed:
                disconnected_clients.add(client)
        
        # Remove disconnected clients
        for client in disconnected_clients:
            await self.unregister_client(client)
    
    async def handle_client_message(self, websocket, message: str):
        """Handle incoming message from client"""
        try:
            data = json.loads(message)
            message_type = data.get('type')
            
            if message_type == 'human_message':
                await self.handle_human_message(data)
            elif message_type == 'approval_response':
                await self.handle_approval_response(data)
            elif message_type == 'abort_scenario':
                await self.handle_abort_request(data)
            else:
                print(f"Unknown message type: {message_type}")
                
        except json.JSONDecodeError:
            await self.send_to_client(websocket, {
                'type': 'error',
                'message': 'Invalid JSON format'
            })
    
    async def handle_human_message(self, data: Dict[str, Any]):
        """Handle human operator messages"""
        message = {
            'type': 'agent_log',
            'agent_name': 'Human Operator',
            'message': data.get('content', ''),
            'timestamp': datetime.utcnow().isoformat()
        }
        
        await self.broadcast_to_all(message)
    
    async def handle_approval_response(self, data: Dict[str, Any]):
        """Handle human approval responses"""
        response = {
            'type': 'approval_response',
            'scenario_id': data.get('scenario_id'),
            'approved': data.get('approved', False),
            'reason': data.get('reason', ''),
            'timestamp': datetime.utcnow().isoformat()
        }
        
        await self.broadcast_to_all(response)
        
        # Notify scenario manager if available
        if self.scenario_manager:
            await self.scenario_manager.handle_approval_response(response)
    
    async def handle_abort_request(self, data: Dict[str, Any]):
        """Handle scenario abort requests"""
        abort_message = {
            'type': 'scenario_abort_requested',
            'scenario_id': data.get('scenario_id'),
            'reason': data.get('reason', 'User requested abort'),
            'timestamp': datetime.utcnow().isoformat()
        }
        
        await self.broadcast_to_all(abort_message)
    
    async def client_handler(self, websocket, path):
        """Handle individual client connections"""
        await self.register_client(websocket)
        
        try:
            async for message in websocket:
                await self.handle_client_message(websocket, message)
        except websockets.exceptions.ConnectionClosed:
            pass
        finally:
            await self.unregister_client(websocket)
    
    async def start_server(self):
        """Start the WebSocket server"""
        print(f"🚀 Starting WebSocket server on {self.host}:{self.port}")
        
        server = await websockets.serve(
            self.client_handler,
            self.host,
            self.port
        )
        
        print(f"✅ WebSocket server running on ws://{self.host}:{self.port}")
        return server
    
    def set_scenario_manager(self, scenario_manager):
        """Set the scenario manager for handling approvals"""
        self.scenario_manager = scenario_manager

# Integration with PR Merge Scenario
class ScenarioWebSocketIntegration:
    def __init__(self, websocket_server: WebSocketServer):
        self.ws_server = websocket_server
        self.ws_server.set_scenario_manager(self)
        self.pending_approvals = {}
    
    async def broadcast_scenario_event(self, event: Dict[str, Any]):
        """Broadcast scenario events to dashboard"""
        await self.ws_server.broadcast_to_all(event)
    
    async def request_approval(self, approval_data: Dict[str, Any]) -> Dict[str, Any]:
        """Request human approval and wait for response"""
        approval_id = approval_data.get('scenario_id')
        self.pending_approvals[approval_id] = {
            'data': approval_data,
            'response': None,
            'event': asyncio.Event()
        }
        
        # Broadcast approval request
        await self.broadcast_scenario_event({
            'type': 'approval_required',
            **approval_data
        })
        
        # Wait for response (with timeout)
        try:
            await asyncio.wait_for(
                self.pending_approvals[approval_id]['event'].wait(),
                timeout=300  # 5 minute timeout
            )
            
            response = self.pending_approvals[approval_id]['response']
            del self.pending_approvals[approval_id]
            
            return response or {'approved': False, 'reason': 'Timeout'}
            
        except asyncio.TimeoutError:
            del self.pending_approvals[approval_id]
            return {'approved': False, 'reason': 'Approval timeout'}
    
    async def handle_approval_response(self, response: Dict[str, Any]):
        """Handle approval response from dashboard"""
        scenario_id = response.get('scenario_id')
        
        if scenario_id in self.pending_approvals:
            self.pending_approvals[scenario_id]['response'] = response
            self.pending_approvals[scenario_id]['event'].set()

# Example usage
async def main():
    # Start WebSocket server
    ws_server = WebSocketServer()
    server = await ws_server.start_server()
    
    # Create scenario integration
    scenario_integration = ScenarioWebSocketIntegration(ws_server)
    
    # Simulate scenario events
    await asyncio.sleep(2)
    
    await scenario_integration.broadcast_scenario_event({
        'type': 'scenario_started',
        'scenario_id': 'demo-scenario-001',
        'message': 'PR merge scenario initiated',
        'timestamp': datetime.utcnow().isoformat()
    })
    
    await asyncio.sleep(1)
    
    await scenario_integration.broadcast_scenario_event({
        'type': 'step_started',
        'step': 1,
        'agent': 'planner',
        'action': 'Analyzing repository changes',
        'timestamp': datetime.utcnow().isoformat()
    })
    
    # Keep server running
    await server.wait_closed()

if __name__ == "__main__":
    asyncio.run(main())
