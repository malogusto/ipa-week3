import os
from netmiko import ConnectHandler

# กำหนดตัวแปรสภาพแวดล้อมให้ Netmiko ค้นหา ntc-templates เจออย่างถูกต้อง
os.environ["NET_TEXTFSM"] = os.path.join(os.path.dirname(__file__), "ntc-templates/templates")

DEVICES = {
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


def build_descriptions_for_device(dev_name, net_connect):
    """ดึงข้อมูล CDP และคืนค่า Dict คู่พอร์ตกับ Description ตามเงื่อนไขโจทย์"""
    descriptions = {}

    # 1. อ่านข้อมูล CDP Neighbor ผ่าน TextFSM
    try:
        cdp_neighbors = net_connect.send_command("show cdp neighbor", use_textfsm=True)
    except Exception:
        cdp_neighbors = []

    # แปลงข้อมูลจาก CDP
    if isinstance(cdp_neighbors, list):
        for neighbor in cdp_neighbors:
            local_intf = neighbor.get("local_interface", "")
            remote_dev = neighbor.get("neighbor", "").split(".")[0]  # ดึงเฉพาะชื่อ Host Host
            remote_intf = neighbor.get("neighbor_interface", "")

            # แปลงชื่อ Interface ให้เป็นตัวย่อแบบสั้น เช่น GigabitEthernet0/2 -> G0/2
            short_remote_intf = remote_intf.replace("GigabitEthernet", "G").replace("FastEthernet", "F")
            descriptions[local_intf] = f"Connect to {short_remote_intf} of {remote_dev}"

    # 2. Apply Custom Exception Rules ตามโจทย์
    if dev_name == "S1":
        # พอร์ต Gi1/1 ต่อกับ PC/Server
        descriptions["GigabitEthernet1/1"] = "Connect to PC"
    elif dev_name == "R2":
        # พอร์ต Gi0/3 เป็น WAN/DHCP Client
        descriptions["GigabitEthernet0/3"] = "Connect to WAN"

    return descriptions


def configure_interface_descriptions():
    """ฟังก์ชันสั่ง คอนฟิก Description ไปยังอุปกรณ์ทุกตัว"""
    results = {}
    for dev_name, conn in DEVICES.items():
        try:
            with ConnectHandler(**conn) as net_connect:
                desc_map = build_descriptions_for_device(dev_name, net_connect)
                
                config_cmds = []
                for intf, desc in desc_map.items():
                    config_cmds.extend([
                        f"interface {intf}",
                        f"description {desc}",
                        "exit"
                    ])

                if config_cmds:
                    net_connect.send_config_set(config_cmds)
                    net_connect.save_config()

                # เก็บข้อมูลคำอธิบายพอร์ตปัจจุบันเพื่อใช้อ้างอิงสอบทาน
                results[dev_name] = desc_map
        except Exception as e:
            print(f"Error configuring {dev_name}: {e}")
            
    return results


if __name__ == "__main__":
    print("[+] Applying Interface Descriptions using TextFSM & CDP...")
    res = configure_interface_descriptions()
    print("[✔] Done! Configured descriptions:")
    print(res)