🚀 Local Multi-Node AI Orchestration Loop
A lightweight, local multi-agent hybrid cluster architecture that dispatches deterministic code generation tasks across a local area network (LAN) and automatically runs sandboxed syntax validation checks on edge hardware.

This project coordinates three distinct computing nodes to create a local, automated generation-to-validation loop:

Supervisor Node (macOS): Coordinates the execution, sanitizes the raw LLM outputs, and pipes payloads across the network.

Coder Node (Windows / WSL2): Hosts a hardware-accelerated local model via Ollama to generate code blocks at low temperatures.

Tester Node (Raspberry Pi 500): Provides a sandboxed Linux/ARM environment running a native TypeScript/Node runtime to execute strict compilation and type-checking tests.

📐 Cluster Topology & Architecture
   ┌────────────────────────┐
   │  Mac Pro (Supervisor)  │
   └───────────┬────────────┘
               │
      (HTTP /api/generate)
               │
               ▼
   ┌────────────────────────┐         (Secure SSH Tunnel)         ┌────────────────────────┐
   │  Windows WSL2 (Coder)  ├────────────────────────────────────>│  Raspberry Pi 500 (Tester)
   │   [Qwen2.5-Coder:7b]   │        [Passwordless Key Auth]      │    [TypeScript/Node]   │
   └────────────────────────┘                                     └────────────────────────┘
The Request: The Supervisor dispatches a precise technical prompt over the network to the Coder Node.

The Generation: The Coder Node utilizes the GPU to rapidly compile a highly deterministic code payload (temperature: 0.2).

The Extraction: The Supervisor receives the raw response, strips away conversational markdown fluff using structured regex blocks, and isolates the raw payload.

The Validation: The Supervisor opens a passwordless SSH channel using local public/private key pairs (paramiko), stages the file directly into the Pi's workspace, and runs an in-memory compilation check (tsc --noEmit) using the Pi's local project binaries to ensure zero warnings or syntax errors.

🛠️ Staging the Nodes
1. Tester Node Setup (Raspberry Pi 500)
Ensure Node.js and the official TypeScript package are initialized in a dedicated workspace directory:

Bash
# Install the JavaScript runtime
sudo apt update && sudo apt install -y nodejs npm

# Create the cluster sandbox
mkdir -p ~/cluster_workspace && cd ~/cluster_workspace
npm init -y
npm install --save-dev typescript

# Initialize your compiler rules
npx tsc --init
Ensure the background SSH daemon is awake:

Bash
sudo systemctl status ssh
# If down, toggle it on via: sudo raspi-config
2. Passwordless Bridge Authentication (Supervisor ➡️ Tester)
To allow the automated Python orchestration layer to log in and out of the Pi securely without storing plain-text passwords in your codebase:

Bash
# 1. Generate an identity key pair on your local Supervisor machine (if you don't have one)
ssh-keygen -t rsa -b 4096

# 2. Plant the public key directly onto the Pi (replace with your Pi's username and IP)
ssh-copy-id your_pi_username@10.0.0.X
3. Coder Node Setup (Windows / WSL2)
Ensure Ollama is running and accessible across your local network interface:

Bash
ollama run qwen2.5-coder:7b
💻 Core Orchestrator Configuration
Update the network topology block inside orchestrator.py to match your local IP distribution:

Python
# Cluster Network Topology
CODER_NODE_IP = "10.0.0.177"   # Your physical Windows machine network IP
CODER_NODE_URL = f"http://{CODER_NODE_IP}:11434"
CODER_MODEL = "qwen2.5-coder:7b"

PI_TESTER_IP = "10.0.0.157"    # Your Raspberry Pi 500 network IP
PI_USER = "your_pi_username"   # The output of 'whoami' on your Pi
Run the pipeline:

Bash
python3 orchestrator.py
📊 Sample Execution Log
When successfully executed, your terminal output will reflect the full cross-network lifecycle:

Plaintext
=============================================
🚀 DISTRIBUTED AI ORCHESTRATION PIPELINE ACTIVE
=============================================

🤖 [Supervisor] Dispatching task to Coder Node (qwen2.5-coder:7b)...
📥 [Orchestrator] Successfully retrieved code block.

📡 [Orchestrator] Connecting to Raspberry Pi 500 Tester (10.0.0.157)...
📂 [Orchestrator] Staging code block directly into: ~/cluster_workspace/test_invoice.ts
⚡ [Orchestrator] Triggering syntax validation loop on remote runtime...

--- RESULTS FROM RASPBERRY PI 500 TESTER ---
✅ Syntax validation passed! Zero errors compilation.
---------------------------------------------