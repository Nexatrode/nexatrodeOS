"""Attach the isolated Ladybird origin-storage service to a phone system."""
import xml.etree.ElementTree as ET


def attach(system, mapping, region, channel):
    browser = system.find("protection_domain[@name='native_browser']")
    vault = system.find("protection_domain[@name='vault']")
    if browser is None or vault is None:
        raise ValueError("mobile Ladybird storage requires browser and vault domains")
    if system.find("memory_region[@name='browser_transfer']") is not None:
        raise ValueError("browser storage transfer region already exists")
    if browser.find("map[@mr='browser_transfer']") is not None or vault.find("map[@mr='browser_transfer']") is not None:
        raise ValueError("browser storage transfer mapping already exists")
    # Vault channel 11 wakes SimpleX after unlock and channel 15 serves
    # files_picker; browser storage has its own dedicated endpoint at 16.
    if any(end.get("pd") == "vault" and end.get("id") == "16" for end in system.findall("channel/end")):
        raise ValueError("vault browser-storage endpoint is already in use")
    if any(end.get("pd") == "native_browser" and end.get("id") == "6" for end in system.findall("channel/end")):
        raise ValueError("mobile browser storage endpoint is already in use")

    region("browser_transfer", 4096, page_size="0x1000")
    mapping(browser, "browser_transfer", 0x76000000, "rw", "browser_transfer")
    mapping(vault, "browser_transfer", 0x4f100000, "rw", "browser_transfer")
    # Native browser channels 4 and 5 are paired with the HTTPS worker on
    # mobile (RTC clock and entropy). Use 6 for storage; desktop uses 4.
    channel("native_browser", 6, "vault", 16, True)
    validate(system)


def validate(system):
    domains = {item.get("name"): item for item in system.iter("protection_domain")}
    browser = domains.get("native_browser")
    vault = domains.get("vault")
    assert browser is not None and vault is not None
    assert browser.find("map[@mr='browser_transfer'][@perms='rw']") is not None
    assert vault.find("map[@mr='browser_transfer'][@perms='rw']") is not None
    channel = next((item for item in system.findall("channel")
                    if {(end.get("pd"), end.get("id")) for end in item.findall("end")} ==
                    {("native_browser", "6"), ("vault", "16")}), None)
    assert channel is not None
    assert channel.find("end[@pd='native_browser'][@pp='true']") is not None

    browser_maps = {item.get("mr") for item in browser.findall("map")}
    for name in ("wallet_app", "simplex_agent", "messages_app", "offline_map", "map_store", "files_picker"):
        app = domains.get(name)
        if app is not None:
            app_maps = {item.get("mr") for item in app.findall("map")}
            assert "browser_transfer" not in app_maps
            assert not browser_maps & app_maps, name

    for domain in (browser, vault):
        ranges = sorted((int(item.get("vaddr").replace("_", ""), 0),
                         int(system.find(f"memory_region[@name='{item.get('mr')}']").get("size").replace("_", ""), 0),
                         item.get("mr")) for item in domain.findall("map"))
        for (address, size, name), (next_address, _, next_name) in zip(ranges, ranges[1:]):
            assert address + size <= next_address, (domain.get("name"), name, next_name)

