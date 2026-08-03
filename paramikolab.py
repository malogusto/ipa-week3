import paramiko
import os

# List of target IP addresses for R0-R2 and S0-S1 / S1-S2
TARGET_DEVICES = [
    "172.31.38.1",  # Replace with your device IPs
    "172.31.38.2",
    "172.31.38.3",
    "172.31.38.4",
    "172.31.38.5",
]

USERNAME = "admin"
KEY_FILE = os.path.expanduser("C:/Users/LAB308_XX/Desktop/ipa-week3-key/ssh-open")

# Load private key
pkey = paramiko.RSAKey.from_private_key_file(KEY_FILE)

def connect_to_device(ip):
    print(f"\n[+] Connecting to {ip}...")
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    
    try:
        # Connect using SSH Public Key authentication (no password passed)
        client.connect(
            hostname=ip,
            username=USERNAME,
            pkey=pkey,
            look_for_keys=False,
            allow_agent=False,
            timeout=10
        )
        
        # Example command execution
        stdin, stdout, stderr = client.exec_command("show version")
        output = stdout.read().decode('utf-8')
        print(f"Successfully connected to {ip}!")
        print(output.splitlines()[0] if output else "No output returned.")
        
    except Exception as e:
        print(f"[-] Failed to connect to {ip}: {e}")
    finally:
        client.close()

if __name__ == "__main__":
    for device in TARGET_DEVICES:
        connect_to_device(device)