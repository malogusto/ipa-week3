from netmiko import ConnectHandler

# Define credentials and device information
# Adjust IP addresses according to your management network topology
devices = {
    "S1": {
        "device_type": "cisco_ios",
        "host": "172.31.38.3",  # Management IP of S1
        "username": "admin",
        "password": "cisco",  # Or SSH key parameters if configured
    },
    "R1": {
        "device_type": "cisco_ios",
        "host": "172.31.38.4",   # Management IP of R1
        "username": "admin",
        "password": "cisco",
    },
    "R2": {
        "device_type": "cisco_ios",
        "host": "172.31.38.5",   # Management IP of R2
        "username": "admin",
        "password": "cisco",
    },
}

# --- Configuration Command Lists ---

# 1. S1: VLAN 101 Configuration
s1_commands = [
    "vlan 101",
    "name CONTROL_DATA_PLANE",
    "exit",
]

# 2. R1: OSPF & Management ACL
r1_commands = [
    # OSPF Configuration (Control/Data plane & Loopbacks in Area 0)
    "router ospf 1",
    "network 0.0.0.0 255.255.255.255 area 0",
    "exit",
    # Access Control: Allow SSH/Telnet only from Mgmt Plane & Lab306
    "ip access-list standard MGMT_ACCESS",
    "permit 10.0.0.0 0.255.255.255",     # Example Management Plane subnet
    "permit 192.168.306.0 0.0.0.255",   # Example Lab306 network
    "deny any log",
    "exit",
    "line vty 0 15",
    "access-class MGMT_ACCESS in",
    "transport input ssh telnet",
    "exit",
]

# 3. R2: OSPF, Default Route Origination, PAT, & Management ACL
r2_commands = [
    # OSPF Configuration
    "router ospf 1",
    "network 0.0.0.0 255.255.255.255 area 0",
    # Exclude interface G0/3 from OSPF Area 0
    "no network 10.0.3.0 0.0.0.255 area 0",  # Replace with G0/3 network IP
    # Advertise default route to OSPF
    "default-information originate",
    "exit",
    # NAT / PAT Configuration toward NAT Cloud (G0/3 assumed outside)
    "interface GigabitEthernet0/3",
    "ip nat outside",
    "exit",
    "interface GigabitEthernet0/0",  # Control/Data plane interface
    "ip nat inside",
    "exit",
    # PAT Access List
    "ip access-list standard PAT_ACL",
    "permit 100.64.0.0 0.0.255.255", # Subnet of internal hosts/guests
    "exit",
    "ip nat inside source list PAT_ACL interface GigabitEthernet0/3 overload",
    # Access Control: Allow SSH/Telnet only from Mgmt Plane & Lab306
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

# Apply S1 Management ACL restriction
s1_acl_commands = [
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
    # Push S1 Configs
    print("[+] Configuring S1...")
    with ConnectHandler(**devices["S1"]) as net_connect:
        net_connect.send_config_set(s1_commands + s1_acl_commands)
        net_connect.save_config()

    # Push R1 Configs
    print("[+] Configuring R1...")
    with ConnectHandler(**devices["R1"]) as net_connect:
        net_connect.send_config_set(r1_commands)
        net_connect.save_config()

    # Push R2 Configs
    print("[+] Configuring R2...")
    with ConnectHandler(**devices["R2"]) as net_connect:
        net_connect.send_config_set(r2_commands)
        net_connect.save_config()

    print("[✔] All device configurations successfully applied!")


if __name__ == "__main__":
    apply_configs()