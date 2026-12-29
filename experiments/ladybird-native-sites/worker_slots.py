"""Compose a bounded pool of dedicated Ladybird worker protection domains."""

import xml.etree.ElementTree as ET

WORKER_DOMAINS = ("browser_worker", "browser_worker_2")

_WORKER_MEMORY = (
    ("worker_heap", 0x4000000, 0x40000000, "rw", "native_heap"),
    ("worker_gc_pool", 0x4000000, 0x48000000, "rw", "native_gc_pool"),
    ("worker_vm_stack", 0x800000, 0x4C000000, "rw", "native_vm_stack"),
    ("worker_agent_page", 0x200000, 0x60000000, "rw", "browser_worker_agent_page"),
    ("worker_https_request", 0x1000, 0x75000000, "rw", "https_request"),
    ("worker_https_response", 0x205000, 0x76000000, "r", "https_response"),
    ("worker_https_upload", 0x4000, 0x77000000, "rw", "https_upload"),
)
_BROKER_MEMORY = (
    ("worker_https_request", 0x6A100000, 0x1000, "r", "worker_https_request"),
    ("worker_https_response", 0x6B000000, 0x400000, "rw", "worker_https_response"),
    ("worker_https_upload", 0x6C000000, 0x4000, "r", "worker_https_upload"),
    ("worker_tcp_io", 0x70001000, 0x1000, "rw", "worker_tcp_page"),
)


def worker_region(name, slot):
    return name if slot == 0 else name + "_2"


def attach_worker_pool(system, browser_name, mailbox_address, priority, *,
                       worker_image="browser-worker.elf", worker_domains=WORKER_DOMAINS):
    domains = {pd.get("name"): pd for pd in system.iter("protection_domain")}
    for slot, name in enumerate(worker_domains):
        if name in domains:
            raise ValueError(f"worker domain {name} is already attached")
        worker = ET.SubElement(system, "protection_domain", name=name, priority=str(priority),
                               budget="4500", period="10000", stack_size="0x100000")
        ET.SubElement(worker, "program_image", path=str(worker_image))
        for memory, size, va, perms, symbol in _WORKER_MEMORY:
            mr = worker_region(memory, slot)
            page_size = 0x200000 if size % 0x200000 == 0 else 0x1000
            ET.SubElement(system, "memory_region", name=mr, size=hex(size), page_size=hex(page_size))
            _map(worker, mr, va, perms, symbol)
            if symbol == "native_gc_pool":
                worker.find(f"map[@mr='{mr}']").set("setvar_size", "native_gc_pool_size")
        tcp = worker_region("worker_tcp_io", slot)
        ET.SubElement(system, "memory_region", name=tcp, size="0x1000", page_size="0x1000")
        _map(domains[browser_name], worker_region("worker_agent_page", slot),
             mailbox_address + slot * 0x200000, "rw", worker_region("browser_worker_agent_page", slot))
        for memory, va, stride, perms, symbol in _BROKER_MEMORY:
            _map(domains["browser_https"], worker_region(memory, slot), va + slot * stride,
                 perms, worker_region(symbol, slot))
        _map(domains["dhcp_client"], tcp, 0x49003000 + slot * 0x1000,
             "rw", worker_region("browser_worker_tcp_page", slot))

        _channel(system, browser_name, 8 + slot * 2, name, 0)
        _channel(system, browser_name, 9 + slot * 2, name, 1)
        _channel(system, name, 6, "browser_https", 6 + slot * 2)
        _channel(system, name, 7, "timer_driver", 15 + slot, protected=True)
        _channel(system, "browser_https", 7 + slot * 2, "dhcp_client", 9 + slot * 2,
                 protected=True, reply_notification=False)


def _map(domain, region, address, permissions, symbol):
    ET.SubElement(domain, "map", mr=region, vaddr=hex(address),
                  perms=permissions, setvar_vaddr=symbol)


def _channel(system, source, local_id, target, remote_id, *, protected=False, reply_notification=True):
    channel = ET.SubElement(system, "channel")
    local = ET.SubElement(channel, "end", pd=source, id=str(local_id),
                          notify="false" if protected else "true")
    if protected:
        local.set("pp", "true")
    ET.SubElement(channel, "end", pd=target, id=str(remote_id),
                  notify="true" if reply_notification else "false")


def validate_worker_pool(system, browser_name, *, supervisor=None):
    domains = {pd.get("name"): pd for pd in system.iter("protection_domain")}
    sizes = {mr.get("name"): int(mr.get("size"), 0) for mr in system.findall("memory_region")}
    mappings = {name: {mapping.get("mr"): mapping.get("perms") for mapping in pd.findall("map")}
                for name, pd in domains.items()}
    endpoints = {}
    for channel in system.findall("channel"):
        ends = channel.findall("end")
        if any(end.get("pd") in WORKER_DOMAINS for end in ends):
            if len(ends) != 2:
                raise ValueError("worker channel must have two endpoints")
        if len(ends) != 2:
            continue
        for local, peer in (ends, reversed(ends)):
            if local.get("id") is None or peer.get("id") is None:
                continue
            key = local.get("pd"), int(local.get("id"))
            endpoints.setdefault(key, []).append((local, peer))

    def check_channel(source, local_id, target, peer_id, *, pp=False, notify=True):
        matches = endpoints.get((source, local_id), ())
        if len(matches) != 1:
            raise ValueError(f"missing or duplicate worker channel {source}:{local_id}")
        local, peer = matches[0]
        if (peer.get("pd"), peer.get("id"), local.get("pp", "false"),
            local.get("notify"), peer.get("pp", "false"), peer.get("notify")) != (
                target, str(peer_id), "true" if pp else "false",
                "false" if pp else "true", "false", "true" if notify else "false"):
            raise ValueError(f"invalid worker channel {source}:{local_id}")

    def check_region(region, expected):
        actual = {name: regions[region] for name, regions in mappings.items() if region in regions}
        if supervisor and supervisor in actual:
            if actual.pop(supervisor) != "rw":
                raise ValueError(f"worker supervisor cannot scrub {region}")
        if actual != expected:
            raise ValueError(f"unexpected mappings for worker region {region}: {actual}")

    for slot, name in enumerate(WORKER_DOMAINS):
        if name not in domains or domains[name].find("program_image[@path='browser-worker.elf']") is None:
            raise ValueError(f"missing dedicated worker image for {name}")
        if supervisor and domains[supervisor].find(f"protection_domain[@name='{name}']") is None:
            raise ValueError(f"worker {name} is outside the lock supervisor")
        expected_worker = {worker_region(mr, slot): perms for mr, _, _, perms, _ in _WORKER_MEMORY}
        if mappings[name] != expected_worker:
            raise ValueError("worker must have only its private runtime and bounded broker pages")
        for memory, size, _, perms, _ in _WORKER_MEMORY:
            region = worker_region(memory, slot)
            if sizes.get(region) != size:
                raise ValueError(f"worker region {region} has an invalid size")
            if memory == "worker_gc_pool" and domains[name].find(f"map[@mr='{region}']").get("setvar_size") != "native_gc_pool_size":
                raise ValueError(f"worker {name} has no mapped GC pool size")
            owners = {name: perms}
            if memory == "worker_agent_page":
                owners[browser_name] = "rw"
            if memory.startswith("worker_https"):
                owners["browser_https"] = "rw" if perms == "r" else "r"
            check_region(region, owners)
        check_region(worker_region("worker_tcp_io", slot), {"browser_https": "rw", "dhcp_client": "rw"})
        check_channel(browser_name, 8 + slot * 2, name, 0)
        check_channel(browser_name, 9 + slot * 2, name, 1)
        check_channel(name, 6, "browser_https", 6 + slot * 2)
        check_channel(name, 7, "timer_driver", 15 + slot, pp=True)
        check_channel("browser_https", 7 + slot * 2, "dhcp_client", 9 + slot * 2, pp=True, notify=False)
        if {channel for pd, channel in endpoints if pd == name} != {0, 1, 6, 7}:
            raise ValueError(f"unexpected endpoints for worker {name}")
