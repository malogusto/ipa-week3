import os
from netmiko import ConnectHandler

key_path = os.path.expanduser("C:/Users/LAB308_XX/Desktop/ipa-week3-key/ssh-open")
ssh_args = {"disabled_algorithms": dict(pubkeys=["rsa-sha2-256", "rsa-sha2-512"])}

# Exported as DEVICES in UPPERCASE for Pytest compatibility
DEVICES = {
    "R1": {
        "device_type": "cisco_ios",
        "host": "172.31.38.4",
        "username": "admin",
        "use_keys": True,
        "key_file": key_path,
        **ssh_args,
    },
    "R2": {
        "device_type": "cisco_ios",
        "host": "172.31.38.5",
        "username": "admin",
        "use_keys": True,
        "key_file": key_path,
        **ssh_args,
    },
    "S1": {
        "device_type": "cisco_ios",
        "host": "172.31.38.3",
        "username": "admin",
        "use_keys": True,
        "key_file": key_path,
        **ssh_args,
    },
}

topology_descriptions = {
    "R1": {
        "GigabitEthernet0/1": "Connect to PC",
        "GigabitEthernet0/2": "Connect to G0/1 of R2",
    },
    "R2": {
        "GigabitEthernet0/1": "Connect to G0/2 of R1",
        "GigabitEthernet0/2": "Connect to G0/1 of S1",
        "GigabitEthernet0/3": "Connect to WAN",
    },
    "S1": {
        "GigabitEthernet0/1": "Connect to G0/2 of R2",
        "GigabitEthernet1/1": "Connect to PC",
    },
}


def build_short_intf(intf_name):
    if not intf_name:
        return ""
    return (
        intf_name.replace("GigabitEthernet", "G")
        .replace("FastEthernet", "Fa")
        .replace("Ethernet", "Eth")
    )


def normalize_intf(intf_name):
    if not intf_name:
        return ""
    return (
        intf_name.lower()
        .replace("gigabitethernet", "g")
        .replace("fastethernet", "fa")
        .replace("ethernet", "eth")
        .replace("gi", "g")
    )


def configure_interface_descriptions():
    for dev_name, dev_params in DEVICES.items():
        print(f"--- Configuring Descriptions on {dev_name} ---")
        try:
            net_connect = ConnectHandler(**dev_params)

            # Enable CDP on device
            net_connect.send_config_set(["cdp run"])

            # Gather neighbor info using TextFSM
            cdp_neighbors = net_connect.send_command(
                "show cdp neighbors", use_textfsm=True
            )

            config_commands = []
            configured_ports = set()

            if isinstance(cdp_neighbors, list) and len(cdp_neighbors) > 0:
                for neighbor in cdp_neighbors:
                    local_intf = neighbor.get("local_interface")
                    raw_remote_dev = (
                        neighbor.get("neighbor")
                        or neighbor.get("destination_host")
                        or neighbor.get("device_id")
                        or ""
                    )
                    raw_remote_intf = (
                        neighbor.get("neighbor_interface")
                        or neighbor.get("remote_port")
                        or ""
                    )

                    if local_intf and raw_remote_dev:
                        remote_dev = raw_remote_dev.split(".")[0]
                        remote_intf = build_short_intf(raw_remote_intf)

                        desc = f"Connect to {remote_intf} of {remote_dev}"
                        config_commands.extend(
                            [
                                f"interface {local_intf}",
                                f" description {desc}",
                                "exit",
                            ]
                        )
                        configured_ports.add(normalize_intf(local_intf))

            # Fallback to topology mapping for unconfigured ports (like PCs or WAN)
            if dev_name in topology_descriptions:
                for intf, desc in topology_descriptions[dev_name].items():
                    if normalize_intf(intf) not in configured_ports:
                        config_commands.extend(
                            [f"interface {intf}", f" description {desc}", "exit"]
                        )

            # Send configurations
            if config_commands:
                output = net_connect.send_config_set(config_commands)
                print(f"[{dev_name}] Configured Successfully!\n{output}\n")
            else:
                print(f"[{dev_name}] No configuration needed.\n")

            net_connect.disconnect()

        except Exception as e:
            print(f"[{dev_name}] Failed: {e}\n")


def verify_interface_descriptions():
    """New feature: re-reads descriptions from each device via TextFSM and
    compares them against topology_descriptions, returning a dict of
    mismatches per device so drift can be caught after configuration."""
    mismatches = {}

    for dev_name, dev_params in DEVICES.items():
        expected = topology_descriptions.get(dev_name, {})
        if not expected:
            continue

        dev_mismatches = {}
        try:
            net_connect = ConnectHandler(**dev_params)
            intf_data = net_connect.send_command("show interfaces", use_textfsm=True)
            net_connect.disconnect()

            actual_desc = {}
            if isinstance(intf_data, list):
                for intf in intf_data:
                    raw_name = intf.get("interface", "")
                    actual_desc[raw_name] = intf.get("description", "")

            for intf, expected_desc in expected.items():
                actual = actual_desc.get(intf, "")
                if expected_desc not in actual:
                    dev_mismatches[intf] = {"expected": expected_desc, "actual": actual}

        except Exception as e:
            dev_mismatches["error"] = str(e)

        if dev_mismatches:
            mismatches[dev_name] = dev_mismatches

    if mismatches:
        print("Description mismatches found:")
        for dev_name, issues in mismatches.items():
            print(f"  {dev_name}: {issues}")
    else:
        print("All interface descriptions verified successfully.")

    return mismatches


if __name__ == "__main__":
    configure_interface_descriptions()
    verify_interface_descriptions()