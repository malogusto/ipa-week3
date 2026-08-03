import pytest
from netmiko import ConnectHandler
from textfsmlab import DEVICES, configure_interface_descriptions


@pytest.fixture(scope="module", autouse=True)
def setup_config():
    """Automatically configures interface descriptions on devices prior to running tests."""
    configure_interface_descriptions()


def normalize_intf(name: str) -> str:
    """Normalizes interface names to standard full length format (e.g. Gi0/1 -> GigabitEthernet0/1)."""
    if not name:
        return ""
    name = name.strip()

    # Expand common short representations safely
    if name.startswith("Gi") and not name.startswith("GigabitEthernet"):
        return name.replace("Gi", "GigabitEthernet", 1)
    elif name.startswith("Fa") and not name.startswith("FastEthernet"):
        return name.replace("Fa", "FastEthernet", 1)
    elif name.startswith("Eth") and not name.startswith("Ethernet"):
        return name.replace("Eth", "Ethernet", 1)
    elif name.startswith("G") and not name.startswith("GigabitEthernet"):
        return name.replace("G", "GigabitEthernet", 1)

    return name


def get_actual_descriptions(conn_info):
    """Fetches interface descriptions using TextFSM."""
    with ConnectHandler(**conn_info) as net_connect:
        intf_data = net_connect.send_command("show interfaces", use_textfsm=True)

        desc_dict = {}
        if isinstance(intf_data, list):
            for intf in intf_data:
                raw_name = intf.get("interface", "")
                norm_name = normalize_intf(raw_name)
                desc = intf.get("description", "")

                if raw_name:
                    desc_dict[raw_name] = desc
                    desc_dict[norm_name] = desc  # Index under full name too
        return desc_dict


def test_r1_descriptions():
    """Verify descriptions on R1"""
    actual = get_actual_descriptions(DEVICES["R1"])
    assert "Connect to PC" in actual.get("GigabitEthernet0/1", "")
    assert "Connect to G0/1 of R2" in actual.get("GigabitEthernet0/2", "")


def test_r2_descriptions():
    """Verify descriptions on R2"""
    actual = get_actual_descriptions(DEVICES["R2"])
    assert "Connect to G0/2 of R1" in actual.get("GigabitEthernet0/1", "")
    assert "Connect to G0/1 of S1" in actual.get("GigabitEthernet0/2", "")
    assert "Connect to WAN" in actual.get("GigabitEthernet0/3", "")


def test_s1_descriptions():
    """Verify descriptions on S1"""
    actual = get_actual_descriptions(DEVICES["S1"])
    assert "Connect to G0/2 of R2" in actual.get("GigabitEthernet0/1", "")
    assert "Connect to PC" in actual.get("GigabitEthernet1/1", "")