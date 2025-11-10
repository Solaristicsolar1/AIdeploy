import ssl
import asyncio
import websockets
import aiohttp
import json
from typing import Dict, Any, Optional
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64
import os

class SecureCommunication:
    def __init__(self):
        self.ssl_context = self._create_ssl_context()
        self.encryption_key = self._get_encryption_key()
        self.cipher = Fernet(self.encryption_key)
        
    def _create_ssl_context(self) -> ssl.SSLContext:
        """Create SSL context with TLS 1.3 and strong ciphers"""
        
        context = ssl.create_default_context(ssl.Purpose.SERVER_AUTH)
        
        # Force TLS 1.3
        context.minimum_version = ssl.TLSVersion.TLSv1_3
        context.maximum_version = ssl.TLSVersion.TLSv1_3
        
        # Set strong cipher suites
        context.set_ciphers('TLS_AES_256_GCM_SHA384:TLS_CHACHA20_POLY1305_SHA256:TLS_AES_128_GCM_SHA256')
        
        # Verify certificates
        context.check_hostname = True
        context.verify_mode = ssl.CERT_REQUIRED
        
        # Load certificates if available
        cert_file = os.getenv('SSL_CERT_FILE')
        key_file = os.getenv('SSL_KEY_FILE')
        
        if cert_file and key_file and os.path.exists(cert_file) and os.path.exists(key_file):
            context.load_cert_chain(cert_file, key_file)
        
        return context
    
    def _get_encryption_key(self) -> bytes:
        """Get or generate encryption key for message encryption"""
        
        # Try to get key from environment or AWS Secrets Manager
        key_b64 = os.getenv('ENCRYPTION_KEY')
        
        if key_b64:
            return base64.urlsafe_b64decode(key_b64)
        
        # Generate new key
        password = os.getenv('ENCRYPTION_PASSWORD', 'default-password').encode()
        salt = os.getenv('ENCRYPTION_SALT', 'default-salt').encode()
        
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        
        return base64.urlsafe_b64encode(kdf.derive(password))
    
    def encrypt_message(self, message: Dict[str, Any]) -> str:
        """Encrypt message for secure transmission"""
        
        message_json = json.dumps(message)
        encrypted_data = self.cipher.encrypt(message_json.encode())
        return base64.urlsafe_b64encode(encrypted_data).decode()
    
    def decrypt_message(self, encrypted_message: str) -> Dict[str, Any]:
        """Decrypt received message"""
        
        try:
            encrypted_data = base64.urlsafe_b64decode(encrypted_message.encode())
            decrypted_data = self.cipher.decrypt(encrypted_data)
            return json.loads(decrypted_data.decode())
        except Exception as e:
            raise ValueError(f"Failed to decrypt message: {e}")
    
    async def secure_websocket_server(self, host: str = "0.0.0.0", port: int = 8765):
        """Create secure WebSocket server with TLS 1.3"""
        
        async def handle_client(websocket, path):
            """Handle secure WebSocket client connections"""
            
            try:
                # Verify client certificate if required
                peer_cert = websocket.transport.get_extra_info('peercert')
                if peer_cert:
                    print(f"Client certificate: {peer_cert['subject']}")
                
                async for message in websocket:
                    try:
                        # Decrypt incoming message
                        decrypted_message = self.decrypt_message(message)
                        
                        # Process message
                        response = await self._process_secure_message(decrypted_message)
                        
                        # Encrypt and send response
                        encrypted_response = self.encrypt_message(response)
                        await websocket.send(encrypted_response)
                        
                    except ValueError as e:
                        # Send error response
                        error_response = {
                            'error': 'decryption_failed',
                            'message': str(e)
                        }
                        encrypted_error = self.encrypt_message(error_response)
                        await websocket.send(encrypted_error)
                        
            except websockets.exceptions.ConnectionClosed:
                print("Client disconnected")
            except Exception as e:
                print(f"WebSocket error: {e}")
        
        # Start secure WebSocket server
        server = await websockets.serve(
            handle_client,
            host,
            port,
            ssl=self.ssl_context
        )
        
        print(f"Secure WebSocket server started on wss://{host}:{port}")
        return server
    
    async def secure_http_client(self, url: str, data: Dict[str, Any], 
                               headers: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        """Make secure HTTPS request with TLS 1.3"""
        
        if headers is None:
            headers = {}
        
        # Add security headers
        headers.update({
            'Content-Type': 'application/json',
            'User-Agent': 'AutoDeploy-AI/1.0',
            'X-Content-Type-Options': 'nosniff',
            'X-Frame-Options': 'DENY',
            'X-XSS-Protection': '1; mode=block'
        })
        
        # Create secure connector
        connector = aiohttp.TCPConnector(
            ssl=self.ssl_context,
            limit=10,
            limit_per_host=5,
            ttl_dns_cache=300,
            use_dns_cache=True
        )
        
        try:
            async with aiohttp.ClientSession(
                connector=connector,
                timeout=aiohttp.ClientTimeout(total=30)
            ) as session:
                
                # Encrypt request data
                encrypted_data = self.encrypt_message(data)
                
                async with session.post(
                    url,
                    data=encrypted_data,
                    headers=headers
                ) as response:
                    
                    if response.status == 200:
                        response_text = await response.text()
                        return self.decrypt_message(response_text)
                    else:
                        raise aiohttp.ClientResponseError(
                            request_info=response.request_info,
                            history=response.history,
                            status=response.status
                        )
                        
        except Exception as e:
            raise ConnectionError(f"Secure HTTP request failed: {e}")
    
    async def _process_secure_message(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """Process decrypted message"""
        
        message_type = message.get('type')
        
        if message_type == 'ping':
            return {'type': 'pong', 'timestamp': message.get('timestamp')}
        elif message_type == 'agent_action':
            return await self._handle_agent_action(message)
        elif message_type == 'approval_request':
            return await self._handle_approval_request(message)
        else:
            return {
                'type': 'error',
                'message': f'Unknown message type: {message_type}'
            }
    
    async def _handle_agent_action(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """Handle encrypted agent action message"""
        
        return {
            'type': 'agent_action_response',
            'status': 'received',
            'agent_id': message.get('agent_id'),
            'action_id': message.get('action_id')
        }
    
    async def _handle_approval_request(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """Handle encrypted approval request"""
        
        return {
            'type': 'approval_response',
            'status': 'pending',
            'approval_id': message.get('approval_id')
        }

class SecureAgentCommunication:
    """Secure communication wrapper for agents"""
    
    def __init__(self):
        self.secure_comm = SecureCommunication()
        
    async def send_secure_message(self, target_url: str, message: Dict[str, Any]) -> Dict[str, Any]:
        """Send encrypted message to another agent or service"""
        
        # Add authentication token
        message['auth_token'] = os.getenv('AGENT_AUTH_TOKEN')
        message['timestamp'] = asyncio.get_event_loop().time()
        
        return await self.secure_comm.secure_http_client(target_url, message)
    
    async def broadcast_secure_event(self, event: Dict[str, Any], targets: list):
        """Broadcast encrypted event to multiple targets"""
        
        results = []
        
        for target_url in targets:
            try:
                result = await self.send_secure_message(target_url, event)
                results.append({
                    'target': target_url,
                    'status': 'success',
                    'response': result
                })
            except Exception as e:
                results.append({
                    'target': target_url,
                    'status': 'failed',
                    'error': str(e)
                })
        
        return results

# Certificate generation utility
def generate_self_signed_cert(hostname: str = "localhost"):
    """Generate self-signed certificate for development"""
    
    from cryptography import x509
    from cryptography.x509.oid import NameOID
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    import datetime
    
    # Generate private key
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048
    )
    
    # Create certificate
    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, "US"),
        x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "CA"),
        x509.NameAttribute(NameOID.LOCALITY_NAME, "San Francisco"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "AutoDeploy AI"),
        x509.NameAttribute(NameOID.COMMON_NAME, hostname),
    ])
    
    cert = x509.CertificateBuilder().subject_name(
        subject
    ).issuer_name(
        issuer
    ).public_key(
        private_key.public_key()
    ).serial_number(
        x509.random_serial_number()
    ).not_valid_before(
        datetime.datetime.utcnow()
    ).not_valid_after(
        datetime.datetime.utcnow() + datetime.timedelta(days=365)
    ).add_extension(
        x509.SubjectAlternativeName([
            x509.DNSName(hostname),
            x509.DNSName("localhost"),
            x509.IPAddress("127.0.0.1"),
        ]),
        critical=False,
    ).sign(private_key, hashes.SHA256())
    
    # Write certificate and key files
    with open("server.crt", "wb") as f:
        f.write(cert.public_bytes(serialization.Encoding.PEM))
    
    with open("server.key", "wb") as f:
        f.write(private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption()
        ))
    
    print(f"Generated self-signed certificate for {hostname}")
    print("Files created: server.crt, server.key")

if __name__ == "__main__":
    # Generate certificate for development
    generate_self_signed_cert()
