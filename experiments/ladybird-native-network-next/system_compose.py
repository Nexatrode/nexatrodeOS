#!/usr/bin/env python3
"""Build the native browser Microkit composition from checked-in contracts."""
import importlib.util
import sys
import copy
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HTTPS = ROOT / "experiments/ladybird-native-https"
RTC_MAPPING = {
    "mr": "rtc",
    "vaddr": "0x73000000",
    "perms": "r",
    "cached": "false",
    "setvar_vaddr": "native_rtc",
}
STORAGE_DONOR = ROOT / "experiments/hvf-smp/accelerated.system"
BROWSER_TRANSFER_MAPPING = {
    "mr": "browser_transfer",
    "vaddr": "0x74000000",
    "perms": "rw",
    "cached": "true",
    "setvar_vaddr": "browser_transfer",
}
VAULT_TRANSFER_MAPPING = {
    "mr": "browser_transfer",
    "vaddr": "0x4f000000",
    "perms": "rw",
    "cached": "true",
    "setvar_vaddr": "browser_transfer",
}
VAULT_MAPS = {
    "vault_private": ("0x42000000", "rw", "vault_private_start"),
    "notes_transfer": ("0x45000000", "rw", "notes_transfer"),
    "contacts_transfer": ("0x46000000", "rw", "contacts_transfer"),
    "calendar_transfer": ("0x47000000", "rw", "calendar_transfer"),
    "messages_vault_transfer": ("0x48000000", "rw", "messages_transfer"),
    "blk_client_vault_storage_info": ("0x48001000", "r", None),
    "blk_client_vault_request": ("0x48002000", "rw", None),
    "blk_client_vault_response": ("0x48003000", "rw", None),
    "blk_client_vault_data": ("0x48004000", "rw", None),
    "wallet_transfer": ("0x4e000000", "rw", "wallet_transfer"),
    "wallet_identity_transfer": ("0x4e001000", "rw", "wallet_identity_transfer"),
}


def _load_contract():
    """Load the HTTPS contract with its own network composer, not this folder's."""
    network_path = HTTPS / "network.py"
    network_spec = importlib.util.spec_from_file_location(
        "ladybird_https_network", network_path
    )
    assert network_spec is not None and network_spec.loader is not None
    network = importlib.util.module_from_spec(network_spec)
    network_spec.loader.exec_module(network)
    network.validate_donor()

    previous_network = sys.modules.get("network")
    sys.modules["network"] = network
    try:
        contract_spec = importlib.util.spec_from_file_location(
            "ladybird_https_contract", HTTPS / "contract.py"
        )
        assert contract_spec is not None and contract_spec.loader is not None
        contract = importlib.util.module_from_spec(contract_spec)
        contract_spec.loader.exec_module(contract)
        return contract
    finally:
        if previous_network is None:
            sys.modules.pop("network", None)
        else:
            sys.modules["network"] = previous_network


def browser_system() -> str:
    """Return the source-composed browser system, including its read-only RTC."""
    contract = _load_contract()
    root = ET.fromstring(contract.SYSTEM)
    web = root.find("protection_domain[@name='ladybird_web']")
    assert web is not None, "native HTTPS contract must include Ladybird"
    assert root.find("memory_region[@name='rtc']") is not None
    assert not root.findall("protection_domain[@name='rust_vault_disk']")
    assert not root.findall("protection_domain[@name='vault']")
    assert not web.findall("map[@mr='rtc']"), "RTC authority must be added once"
    ET.SubElement(web, "map", **RTC_MAPPING)
    return ET.tostring(root, encoding="unicode")


def browser_storage_system() -> str:
    """Compose Ladybird with a browser-only vault and QEMU block backend.

    The resulting system expects current `rust_vault_disk.elf`, `blk_driver.elf`,
    and `blk_virt.elf` images in the Microkit search path. Its storage geometry
    comes from the repository's existing sDDF vault composition; it does not
    reuse an installation image, disk, or private vault key.
    """
    root = ET.fromstring(browser_system())
    donor = ET.parse(STORAGE_DONOR).getroot()
    selected = {"vault", "blk_driver", "blk_virt"}
    existing_domains = {pd.get("name") for pd in root.findall("protection_domain")}
    if existing_domains & selected:
        raise ValueError("browser storage domains already exist in the network system")

    donor_domains = {
        pd.get("name"): pd for pd in donor.findall("protection_domain")
        if pd.get("name") in selected
    }
    if donor_domains.keys() != selected:
        raise ValueError("sDDF storage donor is missing a required protection domain")

    region_names = set()
    for name, pd in donor_domains.items():
        if name == "vault":
            wanted = set(VAULT_MAPS)
        else:
            wanted = {mapping.get("mr") for mapping in pd.findall("map")}
        region_names.update(wanted)

    # QEMU's first two virtio-mmio slots (0xa000000 and 0xa000200) share a
    # 4 KiB page. Microkit maps device frames at page granularity, so declare
    # that frame once and let the trusted block driver share the network
    # driver's existing page capability. Browser and vault app domains never
    # receive this MMIO mapping. A production layout should place devices on
    # distinct page-aligned slots where the platform supports it.
    existing_by_range = {
        (int(region.get("phys_addr"), 0), int(region.get("size"), 0)): region.get("name")
        for region in root.findall("memory_region")
        if region.get("phys_addr")
    }
    aliases = {}
    donor_all_regions = {
        region.get("name"): region for region in donor.findall("memory_region")
    }
    for region_name in tuple(region_names):
        region = donor_all_regions.get(region_name)
        if region is None or not region.get("phys_addr"):
            continue
        key = (int(region.get("phys_addr"), 0), int(region.get("size"), 0))
        if key in existing_by_range:
            aliases[region_name] = existing_by_range[key]
            region_names.remove(region_name)
    donor_regions = {
        region.get("name"): region for region in donor.findall("memory_region")
        if region.get("name") in region_names
    }
    if donor_regions.keys() != region_names:
        raise ValueError("sDDF storage donor is missing a mapped memory region")
    existing_regions = {region.get("name") for region in root.findall("memory_region")}
    if existing_regions & region_names or "browser_transfer" in existing_regions:
        raise ValueError("browser storage memory-region names collide with the browser system")
    for region in donor.findall("memory_region"):
        if region.get("name") in region_names:
            root.append(copy.deepcopy(region))

    ET.SubElement(root, "memory_region", {
        "name": "browser_transfer", "size": "0x1000", "page_size": "0x1000",
    })
    for name in ("vault", "blk_driver", "blk_virt"):
        pd = copy.deepcopy(donor_domains[name])
        for mapping in pd.findall("map"):
            if mapping.get("mr") in aliases:
                mapping.set("mr", aliases[mapping.get("mr")])
        if name == "vault":
            for mapping in list(pd.findall("map")):
                pd.remove(mapping)
            for region_name, (vaddr, perms, symbol) in VAULT_MAPS.items():
                attributes = {"mr": region_name, "vaddr": vaddr, "perms": perms}
                if region_name not in {
                    "blk_client_vault_storage_info", "blk_client_vault_request",
                    "blk_client_vault_response", "blk_client_vault_data",
                }:
                    attributes["cached"] = "true"
                if symbol:
                    attributes["setvar_vaddr"] = symbol
                ET.SubElement(pd, "map", attributes)
            ET.SubElement(pd, "map", **VAULT_TRANSFER_MAPPING)
        root.append(pd)

    for channel in donor.findall("channel"):
        ends = channel.findall("end")
        if ends and all(endpoint.get("pd") in selected for endpoint in ends):
            root.append(copy.deepcopy(channel))

    web = root.find("protection_domain[@name='ladybird_web']")
    vault = root.find("protection_domain[@name='vault']")
    assert web is not None and vault is not None
    if any(mapping.get("mr") == "browser_transfer" for mapping in web.findall("map")):
        raise ValueError("Ladybird already has a browser storage transfer mapping")
    ET.SubElement(web, "map", **BROWSER_TRANSFER_MAPPING)
    ET.SubElement(root, "channel")
    channel = root.findall("channel")[-1]
    ET.SubElement(channel, "end", {"pd": "vault", "id": "11", "notify": "false"})
    ET.SubElement(channel, "end", {
        "pd": "ladybird_web", "id": "4", "pp": "true", "notify": "false",
    })

    assert len(root.findall("protection_domain[@name='vault']")) == 1
    assert len(root.findall("protection_domain[@name='blk_driver']")) == 1
    assert len(root.findall("protection_domain[@name='blk_virt']")) == 1
    assert root.find("memory_region[@name='browser_transfer']") is not None
    assert len([end for end in root.findall("channel/end")
                if end.get("pd") == "vault" and end.get("id") == "11"]) == 1
    return ET.tostring(root, encoding="unicode")
