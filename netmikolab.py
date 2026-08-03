from netmiko import ConnectHandler

devices = {
    "S1": {
        "device_type": "cisco_ios",
        "host": "172.31.38.3",
        "username": "admin",
        "password": "cisco",
    },
    "R1": {
        "device_type": "cisco_ios",
        "host": "172.31.38.4",
        "username": "admin",
        "password": "cisco",
    },
    "R2": {
        "device_type": "cisco_ios",
        "host": "172.31.38.5",
        "username": "admin",
        "password": "cisco",
    },
}

# --- 1. S1: แยก VLAN 101 และจัดพอร์ตให้อยู่คนละ L2 Domain กับ Management (VLAN 99) ---
s1_commands = [
    "vlan 101",
    "name CONTROL_DATA_PLANE",
    "exit",
    # ย้าย Gi0/1 (ไป R2 Gi0/2) เข้า VLAN 101
    "interface GigabitEthernet0/1",
    "switchport mode access",
    "switchport access vlan 101",
    "no shutdown",
    "exit",
    # ย้าย Gi1/1 (ไป ubuntu-server-2) เข้า VLAN 101
    "interface GigabitEthernet1/1",
    "switchport mode access",
    "switchport access vlan 101",
    "no shutdown",
    "exit",
    # Restricted Management VTY Access
    "ip access-list standard MGMT_ACCESS",
    "permit 10.0.0.0 0.255.255.255",
    "permit 192.168.306.0 0.0.0.255",
    "deny any log",
    "exit",
    "line vty 0 15",
    "access-class MGMT_ACCESS in",
    "transport input ssh telnet",
    "exit",
]

# --- 2. R1: OSPF & Management ACL ---
r1_commands = [
    "router ospf 1 vrf control-data",
    "network 0.0.0.0 255.255.255.255 area 0",
    "exit",
    "ip access-list standard MGMT_ACCESS",
    "permit 10.0.0.0 0.255.255.255",
    "permit 192.168.306.0 0.0.0.255",
    "deny any log",
    "exit",
    "line vty 0 15",
    "access-class MGMT_ACCESS in",
    "transport input ssh telnet",
    "exit",
]

# --- 3. R2: NAT, OSPF, Control/Data Route & บล็อก Ping ไปยัง Management ---
r2_commands = [
    # Interface Interfaces ภายใน VRF control-data
    "interface GigabitEthernet0/1",
    "ip nat inside",
    "exit",
    "interface GigabitEthernet0/2",
    "ip nat inside",
    "exit",
    # Interface ขาออกไปยัง NAT Cloud
    "interface GigabitEthernet0/3",
    "vrf forwarding control-data",
    "ip address dhcp",
    "ip nat outside",
    "no shutdown",
    "exit",
    # OSPF ใน VRF control-data
    "router ospf 1 vrf control-data",
    "network 0.0.0.0 255.255.255.255 area 0",
    "default-information originate",
    "exit",
    # Static Default Route ชี้ออก Gi0/3
    "ip route vrf control-data 0.0.0.0 0.0.0.0 GigabitEthernet0/3",
    # NAT Access List
    "ip access-list standard PAT_ACL",
    "permit 100.64.0.0 0.0.255.255",
    "permit 192.168.0.0 0.0.255.255",
    "exit",
    "ip nat inside source list PAT_ACL interface GigabitEthernet0/3 vrf control-data overload",

    "ip access-list extended BLOCK_MGMT_PLANE",
    "deny ip any 172.31.38.0 0.0.0.255",
    "permit ip any any",
    "exit",
    # นำ ACL ไปติดขาเข้าของ Interface Control/Data
    "interface GigabitEthernet0/1",
    "ip access-group BLOCK_MGMT_PLANE in",
    "exit",
    "interface GigabitEthernet0/2",
    "ip access-group BLOCK_MGMT_PLANE in",
    "exit",
    # Management Line Control
    "ip access-list standard MGMT_ACCESS",
    "permit 10.0.0.0 0.255.255.255",
    "permit 192.168.306.0 0.0.0.255",
    "deny any log",
    "exit",
    "line vty 0 15",
    "access-class MGMT_ACCESS in",
    "transport input ssh telnet",
    "exit",
]


def apply_configs():
    print("[+] Applying S1 Configuration...")
    try:
        with ConnectHandler(**devices["S1"]) as net_connect:
            net_connect.send_config_set(s1_commands)
            net_connect.save_config()
            print("[✔] S1 Done!")
    except Exception as e:
        print(f"[✘] S1 Error: {e}")

    print("[+] Applying R1 Configuration...")
    try:
        with ConnectHandler(**devices["R1"]) as net_connect:
            net_connect.send_config_set(r1_commands)
            net_connect.save_config()
            print("[✔] R1 Done!")
    except Exception as e:
        print(f"[✘] R1 Error: {e}")

    print("[+] Applying R2 Configuration...")
    try:
        with ConnectHandler(**devices["R2"]) as net_connect:
            net_connect.send_config_set(r2_commands)
            net_connect.send_command("clear ip nat translation *")
            net_connect.save_config()
            print("[✔] R2 Done!")
    except Exception as e:
        print(f"[✘] R2 Error: {e}")


if __name__ == "__main__":
    apply_configs()