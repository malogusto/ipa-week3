import re
from netmiko import ConnectHandler

# ข้อมูลการเชื่อมต่อ R1 และ R2 ผ่าน Management IP
routers = {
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


def get_router_info(router_name, connection_info):
    print("=" * 50)
    print(f" Connecting to {router_name} ({connection_info['host']})...")
    print("=" * 50)

    try:
        with ConnectHandler(**connection_info) as net_connect:
            # 1. ดึงข้อมูล Uptime จากคำสั่ง 'show version'
            version_output = net_connect.send_command("show version")

            # ใช้ Regex ค้นหาบรรทัดที่บอก Uptime (เช่น "router uptime is 2 hours, 15 minutes")
            uptime_match = re.search(r"uptime is (.+)", version_output)
            if uptime_match:
                uptime = uptime_match.group(1).strip()
            else:
                uptime = "Unknown"

            print(f"⏱️ Uptime: {uptime}\n")

            # 2. ดึงข้อมูล Interfaces จากคำสั่ง 'show ip interface brief'
            ip_int_output = net_connect.send_command("show ip interface brief")

            # Regex ค้นหา Interface ที่สถานะเป็น 'up' ทั้ง Status และ Protocol
            # ตัวอย่างบรรทัด: GigabitEthernet0/0   172.31.38.4     YES NVRAM  up                    up
            active_interfaces = re.findall(
                r"^(\S+)\s+(\S+)\s+YES\s+\S+\s+up\s+up",
                ip_int_output,
                re.MULTILINE,
            )

            print("🟢 Active Interfaces (Up / Up):")
            if active_interfaces:
                print(f"{'Interface':<25} {'IP Address':<15}")
                print("-" * 40)
                for intf, ip in active_interfaces:
                    print(f"{intf:<25} {ip:<15}")
            else:
                print(" No active interfaces found.")

    except Exception as e:
        print(f"❌ Connection failed to {router_name}: {e}")

    print("\n")


def main():
    for name, conn in routers.items():
        get_router_info(name, conn)


if __name__ == "__main__":
    main()