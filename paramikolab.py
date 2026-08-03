import os
import time
import paramiko

# รายชื่อ IP ปลายทาง
TARGET_DEVICES = [
    "172.31.38.1",
    "172.31.38.2",
    "172.31.38.3",
    "172.31.38.4",
    "172.31.38.5",
]

USERNAME = "admin"
KEY_FILE = os.path.expanduser(
    "C:/Users/LAB308_XX/Desktop/ipa-week3-key/ssh-open"
)

# โหลด Private Key
try:
    pkey = paramiko.RSAKey.from_private_key_file(KEY_FILE)
except Exception as e:
    print(f"[-] Error loading SSH Key: {e}")
    exit(1)


def connect_to_device(ip):
    print(f"\n[+] Connecting to {ip}...")
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

    try:
        # 1. ปิด Algorithm rsa-sha2-256 / 512 หาก Cisco รุ่นเก่าไม่รองรับ
        transport = paramiko.Transport((ip, 22))
        
        # ปรับ Security Options (ถ้าจำเป็น)
        # transport.get_security_options().pubkeys = ("ssh-rsa",)
        
        client.connect(
            hostname=ip,
            username=USERNAME,
            pkey=pkey,
            look_for_keys=False,
            allow_agent=False,
            timeout=10,
            disabled_algorithms=dict(
                pubkeys=["rsa-sha2-256", "rsa-sha2-512"]
            ),
        )

        print(f"✅ Successfully connected to {ip}!")

        # 2. ใช้ invoke_shell แทน exec_command (Cisco IOS ทำงานได้สมบูรณ์กว่าบน Shell)
        channel = client.invoke_shell()
        time.sleep(1)

        # ส่งคำสั่ง
        channel.send("terminal length 0\n")  # ปิดการรอกด Spacebar
        channel.send("show version | include Software\n")
        time.sleep(2)

        # รับค่า Output
        output = channel.recv(65535).decode("utf-8")

        # แสดงผลลัพธ์เฉพาะบรรทัดที่ต้องการ
        for line in output.splitlines():
            if "Software" in line or "Cisco" in line:
                print(f"    {line.strip()}")

    except Exception as e:
        print(f"[-] Failed to connect to {ip}: {e}")
    finally:
        client.close()


if __name__ == "__main__":
    print("🚀 Starting Paramiko Connectivity Check...")
    for device in TARGET_DEVICES:
        connect_to_device(device)