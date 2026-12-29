"""Attach and validate the phone profile's dedicated Ladybird worker pool."""

from worker_slots import attach_worker_pool, validate_worker_pool


def attach(system):
    attach_worker_pool(system, "native_browser", 0x78000000, 99)


def validate(system):
    supervisor = ("maps_lock_manager" if system.find(
        "protection_domain[@name='maps_lock_manager']") is not None else None)
    validate_worker_pool(system, "native_browser", supervisor=supervisor)
