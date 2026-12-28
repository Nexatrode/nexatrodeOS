"""Attach Ladybird's one-slot dedicated-worker runtime to a phone profile."""
import xml.etree.ElementTree as ET


def attach(system, mapping, region, channel):
    browser = system.find("protection_domain[@name='native_browser']")
    broker = system.find("protection_domain[@name='browser_https']")
    if browser is None or broker is None:
        raise ValueError("Ladybird workers require the native browser and HTTPS broker")
    if system.find("protection_domain[@name='browser_worker']") is not None:
        raise ValueError("Ladybird worker service is already attached")

    for name, size in (
        ("worker_agent_page", 0x200000),
        ("worker_heap", 0x4000000),
        ("worker_gc_pool", 0x4000000),
        ("worker_vm_stack", 0x800000),
        ("worker_https_request", 0x1000),
        ("worker_https_response", 0x205000),
        ("worker_https_upload", 0x4000),
        ("worker_tcp_io", 0x1000),
    ):
        region(name, size, page_size="0x200000" if size % 0x200000 == 0 else "0x1000")

    # The storage transfer page occupies 0x76000000 in the same browser.
    mapping(browser, "worker_agent_page", 0x78000000, "rw", "browser_worker_agent_page")
    worker = ET.SubElement(system, "protection_domain", name="browser_worker",
                           priority="99", budget="4500", period="10000",
                           stack_size="0x100000")
    ET.SubElement(worker, "program_image", path="browser-worker.elf")
    for name, address, perms, symbol in (
        ("worker_heap", 0x40000000, "rw", "native_heap"),
        ("worker_gc_pool", 0x48000000, "rw", "native_gc_pool"),
        ("worker_vm_stack", 0x4c000000, "rw", "native_vm_stack"),
        ("worker_agent_page", 0x60000000, "rw", "browser_worker_agent_page"),
        ("worker_https_request", 0x75000000, "rw", "https_request"),
        ("worker_https_response", 0x76000000, "r", "https_response"),
        ("worker_https_upload", 0x77000000, "rw", "https_upload"),
    ):
        mapping(worker, name, address, perms, symbol)
    for name, address, perms, symbol in (
        ("worker_https_request", 0x6a100000, "r", "worker_https_request"),
        ("worker_https_response", 0x6b000000, "rw", "worker_https_response"),
        ("worker_https_upload", 0x6c000000, "r", "worker_https_upload"),
        ("worker_tcp_io", 0x70001000, "rw", "worker_tcp_page"),
    ):
        mapping(broker, name, address, perms, symbol)

    channel("native_browser", 8, "browser_worker", 0, False, notify=True)
    channel("native_browser", 9, "browser_worker", 1, False, notify=True)
    channel("browser_worker", 6, "browser_https", 6, False, notify=True)
    timer_channel = ET.SubElement(system, "channel")
    ET.SubElement(timer_channel, "end", pd="browser_worker", id="7", pp="true", notify="false")
    ET.SubElement(timer_channel, "end", pd="timer_driver", id="15", notify="true")
    dhcp = system.find("protection_domain[@name='dhcp_client']")
    mapping(dhcp, "worker_tcp_io", 0x49003000, "rw", "browser_worker_tcp_page")
    channel("browser_https", 7, "dhcp_client", 9, True)


def validate(system):
    domains = {item.get("name"): item for item in system.iter("protection_domain")}
    browser = domains["native_browser"]
    broker = domains["browser_https"]
    worker = domains["browser_worker"]

    maps = lambda domain: {item.get("mr"): item for item in domain.findall("map")}
    if "worker_agent_page" not in maps(browser):
        raise ValueError("worker mailbox is not mapped into the mobile browser")
    worker_maps = maps(worker)
    expected_worker = {
        "worker_heap": "rw", "worker_gc_pool": "rw", "worker_vm_stack": "rw",
        "worker_agent_page": "rw", "worker_https_request": "rw",
        "worker_https_response": "r", "worker_https_upload": "rw",
    }
    if {name: item.get("perms") for name, item in worker_maps.items()} != expected_worker:
        raise ValueError("mobile worker must have only its private runtime and bounded broker pages")
    broker_maps = maps(broker)
    for name, perms in (("worker_https_request", "r"),
                        ("worker_https_response", "rw"),
                        ("worker_https_upload", "r")):
        if name not in broker_maps or broker_maps[name].get("perms") != perms:
            raise ValueError("worker HTTPS broker page has an invalid permission")

    transport_owners = {name for name, domain in domains.items()
                        if "worker_tcp_io" in maps(domain)}
    if not {"browser_https", "dhcp_client"} <= transport_owners or transport_owners - {
        "browser_https", "dhcp_client", "maps_lock_manager"
    }:
        raise ValueError("worker TCP page must be private to the broker and DHCP service")
    endpoint_ids = {("browser_https", "7"), ("dhcp_client", "9")}
    transport = [link for link in system.findall("channel")
                 if {(end.get("pd"), end.get("id")) for end in link} == endpoint_ids]
    if len(transport) != 1 or not any(end.get("pd") == "browser_https" and end.get("pp") == "true"
                                      for end in transport[0]):
        raise ValueError("worker broker must call the dedicated DHCP endpoint")

    private_names = {"vault", "wallet_app", "simplex_agent", "messages_app",
                     "offline_map", "map_store", "files_picker"}
    worker_regions = set(worker_maps)
    if set(maps(browser)) & worker_regions != {"worker_agent_page"}:
        raise ValueError("worker mailbox must be the only worker region mapped into the browser")
    for name in private_names & set(domains):
        if worker_regions & set(maps(domains[name])):
            raise ValueError("browser worker shares a private app or vault memory region")

    expected_channels = (
        ({("native_browser", "8"), ("browser_worker", "0")}),
        ({("native_browser", "9"), ("browser_worker", "1")}),
        ({("browser_worker", "6"), ("browser_https", "6")}),
    )
    for expected in expected_channels:
        matches = [item for item in system.findall("channel")
                   if {(end.get("pd"), end.get("id")) for end in item.findall("end")} == expected]
        if len(matches) != 1 or any(end.get("notify") != "true" for end in matches[0].findall("end")):
            raise ValueError("worker request and completion lanes must be one-to-one notifications")

    timer_endpoints = {
        ("browser_worker", "7", "true", "false"),
        ("timer_driver", "15", "false", "true"),
    }
    timer_links = [link for link in system.findall("channel")
                   if {(end.get("pd"), end.get("id")) for end in link}
                   == {(name, endpoint) for name, endpoint, _, _ in timer_endpoints}]
    if len(timer_links) != 1 or {(end.get("pd"), end.get("id"), end.get("pp", "false"), end.get("notify"))
                                 for end in timer_links[0]} != timer_endpoints:
        raise ValueError("worker timer needs a protected request and one-way wakeup")

