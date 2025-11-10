#!/usr/bin/env python3

import subprocess
import sys
import os
import time

def run_backend():
    os.chdir('/home/samuel/AIdeploy/backend')
    
    # Install dependencies with --break-system-packages
    subprocess.run([sys.executable, '-m', 'pip', 'install', '--break-system-packages', '-r', 'requirements.txt'])
    
    # Start backend
    subprocess.Popen([sys.executable, 'main.py'])
    print("✓ Backend started at http://localhost:8000")

def run_frontend():
    os.chdir('/home/samuel/AIdeploy/frontend')
    
    # Install npm dependencies
    subprocess.run(['npm', 'install'])
    
    # Start frontend
    subprocess.Popen(['npm', 'start'])
    print("✓ Frontend started at http://localhost:3000")

if __name__ == "__main__":
    print("Starting AutoDeploy AI...")
    
    run_backend()
    time.sleep(2)
    
    run_frontend()
    time.sleep(3)
    
    print("\nAutoDeploy AI is running!")
    print("Backend: http://localhost:8000")
    print("Frontend: http://localhost:3000")
    print("\nPress Ctrl+C to stop")
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nShutting down...")
        sys.exit(0)
