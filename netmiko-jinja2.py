import os
from jinja2 import Environment, FileSystemLoader
from netmiko import ConnectHandler

# 1. Setup Jinja2 Environment (ใช้ Absolute path ป้องกันปัญหา TemplateNotFound)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_DIR = os.path.join(BASE_DIR, "templates")

file_loader = FileSystemLoader(TEMPLATE_DIR)
env = Environment(loader=file_loader)

# 2. Define Device Information & Data Variables
devices = {
    "S1": {
        "conn": {
            "device_type": "cisco_ios",
            "host": "172.31.38.3",
            "username": "admin",
            "password": "cisco",
        },
        "template": "s1_templates.j2",
        "data": {
            "vlan_id": 101,
            "vlan_name": "CONTROL_DATA_PLANE",
            "access_interfaces": ["GigabitEthernet0/1", "GigabitEthernet1/1"],
            "allowed_mgmt_subnets": ["10.0.0.0 0.255.255.255", "192.168.306.0 0.0.0.255"],
        },
    },
    "R1": {
        "conn": {
            "device_type": "cisco_ios",
            "host": "172.31.38.4",
            "username": "admin",
            "password": "cisco",
        },
        "template": "r1_templates.j2",
        "data": {
            "vrf_name": "control-data",
            "allowed_mgmt_subnets": ["10.0.0.0 0.255.255.255", "192.168.306.0 0.0.0.255"],
        },
    },
    "R2": {
        "conn": {
            "device_type": "cisco_ios",
            "host": "172.31.38.5",
            "username": "admin",
            "password": "cisco",
        },
        "template": "r2_templates.j2",
        "data": {
            "vrf_name": "control-data",
            "inside_int1": "GigabitEthernet0/1",
            "inside_int2": "GigabitEthernet0/2",
            "outside_int": "GigabitEthernet0/3",
            "nat_subnets": ["100.64.0.0 0.0.255.255", "192.168.0.0 0.0.255.255"],
            "mgmt_subnet": "172.31.38.0 0.0.0.255",
            "allowed_mgmt_subnets": ["10.0.0.0 0.255.255.255", "192.168.306.0 0.0.0.255"],
        },
    },
}


def main():
    for dev_name, dev_info in devices.items():
        print(f"\n[+] Rendering configuration for {dev_name}...")

        # Render Configuration using Jinja2
        template = env.get_template(dev_info["template"])
        config_rendered = template.render(dev_info["data"])

        # Convert rendered string into list of command lines
        config_commands = [
            line.strip()
            for line in config_rendered.splitlines()
            if line.strip() and not line.strip().startswith("!")
        ]

        print(f"[+] Connecting and deploying config to {dev_name} ({dev_info['conn']['host']})...")
        try:
            with ConnectHandler(**dev_info["conn"]) as net_connect:
                output = net_connect.send_config_set(config_commands)
                print(output)

                # Clear old NAT translations on R2 after updating config
                if dev_name == "R2":
                    net_connect.send_command("clear ip nat translation *")

                net_connect.save_config()
                print(f"[✔] Config successfully applied to {dev_name}!")
        except Exception as e:
            print(f"[✘] Error connecting to {dev_name}: {e}")


if __name__ == "__main__":
    main()