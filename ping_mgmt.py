import os
from netmiko import ConnectHandler

key_path = os.path.expanduser("~/.ssh/id_rsa")
ssh_args = {"disabled_algorithms": dict(pubkeys=["rsa-sha2-256", "rsa-sha2-512"])}

MGMT_IPS = {
    "R0": "172.31.19.1",
    "S0": "172.31.19.2",
    "S1": "172.31.19.3",
    "R1": "172.31.19.4",
    "R2": "172.31.19.5",
}

devices = {
    "R0": {"device_type": "cisco_ios", "host": MGMT_IPS["R0"], "username": "admin", "use_keys": True, "key_file": key_path, **ssh_args},
    "S0": {"device_type": "cisco_ios", "host": MGMT_IPS["S0"], "username": "admin", "use_keys": True, "key_file": key_path, **ssh_args},
    "S1": {"device_type": "cisco_ios", "host": MGMT_IPS["S1"], "username": "admin", "use_keys": True, "key_file": key_path, **ssh_args},
    "R1": {"device_type": "cisco_ios", "host": MGMT_IPS["R1"], "username": "admin", "use_keys": True, "key_file": key_path, **ssh_args},
    "R2": {"device_type": "cisco_ios", "host": MGMT_IPS["R2"], "username": "admin", "use_keys": True, "key_file": key_path, **ssh_args},
}

def test_ping_all():
    print("=== START MANAGEMENT PLANE PING TEST ===")
    results = {}
    
    for src_name, dev_params in devices.items():
        print(f"\n--- Testing Ping from {src_name} ({dev_params['host']}) ---")
        try:
            net_connect = ConnectHandler(**dev_params)
            results[src_name] = {}
            
            for target_name, target_ip in MGMT_IPS.items():
                output = net_connect.send_command(f"ping {target_ip}", expect_string=r"#")
                
                # ตรวจสอบ Success Rate จาก Output ของ Cisco IOS
                success = "Success rate is" in output and " 0 percent" not in output
                results[src_name][target_name] = success
                
                status_str = "SUCCESS" if success else "FAILED"
                print(f"  Ping -> {target_name} ({target_ip}): {status_str}")
                
            net_connect.disconnect()
        except Exception as e:
            print(f"  [{src_name}] SSH Connection Failed: {e}")
            
    return results

if __name__ == "__main__":
    test_ping_all()