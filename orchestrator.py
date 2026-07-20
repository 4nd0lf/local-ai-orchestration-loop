import requests
import json
import re
import paramiko

# ==========================================
#        CLUSTER NETWORK TOPOLOGY
# ==========================================
CODER_NODE_IP = "10.0.0.177"  # Your physical Windows network IP
CODER_NODE_URL = f"http://{CODER_NODE_IP}:11434"
CODER_MODEL = "qwen2.5-coder:7b"

PI_TESTER_IP = "10.0.0.157"   # Your Raspberry Pi 500 network IP
PI_USER = "anrincon"          # Your verified Raspberry Pi username

def send_to_coder(prompt_spec: str) -> str:
    """
    Dispatches a structured feature requirement over the network 
    to the hardware-accelerated Coder Node inside WSL2.
    """
    print(f"🤖 [Supervisor] Dispatching task to Coder Node ({CODER_MODEL})...")
    
    endpoint = f"{CODER_NODE_URL}/api/generate"
    payload = {
        "model": CODER_MODEL,
        "prompt": prompt_spec,
        "stream": False,
        "options": {
            "temperature": 0.2,       # Low temperature for highly deterministic code syntax
            "num_ctx": 8192           # Expanding context window for larger code blocks
        }
    }
    
    try:
        # 2-minute timeout to allow full model execution over the network
        response = requests.post(endpoint, json=payload, timeout=120)
        
        if response.status_code == 200:
            return response.json().get("response", "")
        else:
            print(f"❌ Error from Coder Node: HTTP {response.status_code}")
            return ""
            
    except requests.exceptions.Timeout:
        print("❌ Error: Connection timed out while waiting for code generation.")
        return ""
    except Exception as e:
        print(f"❌ Failed to communicate with Coder Node: {e}")
        return ""

def extract_code_block(raw_llm_output: str, language_hint: str = "") -> str:
    """
    Parses out clean code segments from markdown text, removing conversational 
    fluff so it can be cleanly written directly to files later.
    """
    # Regex to find text tucked inside ```lang ... ``` blocks
    pattern = rf"```{language_hint}\s*(.*?)\s*```"
    match = re.search(pattern, raw_llm_output, re.DOTALL | re.IGNORECASE)
    
    if match:
        return match.group(1).strip()
    return raw_llm_output.strip()

def deploy_and_test_on_pi(code_content: str, filename: str = "test_invoice.ts"):
    """
    Opens a secure passwordless SSH connection to the Raspberry Pi 500, 
    writes the payload to disk, and runs the TypeScript compiler check.
    """
    print(f"\n📡 [Orchestrator] Connecting to Raspberry Pi 500 Tester ({PI_TESTER_IP})...")
    
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    
    try:
        # Seamless authentication utilizing your deployed SSH identity key pair
        ssh.connect(PI_TESTER_IP, username=PI_USER, look_for_keys=True, timeout=10)
        
        # Ensure target directory structure exists on the Pi
        remote_dir = "~/cluster_workspace"
        ssh.exec_command(f"mkdir -p {remote_dir}")
        
        # Escape single quotes for a secure bash payload delivery
        escaped_code = code_content.replace("'", "'\\''")
        remote_path = f"{remote_dir}/{filename}"
        
        print(f"📂 [Orchestrator] Staging code block directly into: {remote_path}")
        ssh.exec_command(f"echo '{escaped_code}' > {remote_path}")
        
        print("⚡ [Orchestrator] Triggering syntax validation loop on remote runtime...")
        
        # Runs a type and syntax check without emitting compilation bloat to the file system
        stdin, stdout, stderr = ssh.exec_command(f"cd ~/cluster_workspace && ./node_modules/.bin/tsc --noEmit {remote_path} --ignoreConfig")
        
        error_output = stderr.read().decode().strip()
        standard_output = stdout.read().decode().strip()
        
        print("\n--- RESULTS FROM RASPBERRY PI 500 TESTER ---")
        if error_output:
            print(f"❌ Runtime Validation Failed:\n{error_output}")
        else:
            print("✅ Syntax validation passed! Zero errors compilation.")
            if standard_output:
                print(standard_output)
        print("---------------------------------------------")
        
    except Exception as e:
        print(f"❌ Failed execution loop on Tester Node: {e}")
    finally:
        ssh.close()

if __name__ == "__main__":
    print("=============================================")
    print("🚀 DISTRIBUTED AI ORCHESTRATION PIPELINE ACTIVE")
    print("=============================================\n")
    
    # Define a pristine feature specification
    target_prompt = (
        "Write a robust TypeScript interface for a Freelance Invoice object. "
        "It must include: id (string), clientName (string), lineItems (array of objects with "
        "description, quantity, and rate), taxRate (number), and a status tracking string literal "
        "containing either 'Draft', 'Sent', or 'Paid'. "
        "Provide ONLY the clean TypeScript code inside a standard markdown code block."
    )
    
    # 1. Generate code from the remote Windows worker
    raw_output = send_to_coder(target_prompt)
    
    if raw_output:
        # 2. Extract and sanitize the code block
        clean_code = extract_code_block(raw_output, language_hint="typescript")
        
        print("\n📥 [Orchestrator] Successfully retrieved code block.")
        
        # 3. Ship and validate live on the Raspberry Pi sandbox environment
        deploy_and_test_on_pi(clean_code)