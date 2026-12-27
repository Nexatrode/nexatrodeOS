#!/usr/bin/env python3
"""Verify the native broker cancellation hook is wired through Ladybird Fetch."""
from pathlib import Path

import fetch_cancel_adapter as adapter

ROOT = Path(__file__).resolve().parents[2]
UPSTREAM = ROOT / "build/ladybird-native-network-next/source/Libraries/LibWeb"


def test_load_request_carries_native_cancel_handle():
    source = (UPSTREAM / "Loader/LoadRequest.h").read_text()
    adapted = adapter.adapt_load_request(source)
    assert "NativeFetch::CancelHandle take_native_cancel_handle()" in adapted
    assert "NativeFetch::CancelHandle m_native_cancel_handle" in adapted


def test_fetch_controller_cancels_native_request_on_stop_and_abort():
    header = (UPSTREAM / "Fetch/Infrastructure/FetchController.h").read_text()
    source = (UPSTREAM / "Fetch/Infrastructure/FetchController.cpp").read_text()
    adapted_header = adapter.adapt_controller_header(header)
    adapted_source = adapter.adapt_controller_source(source)
    assert "NativeFetch::CancelHandle m_native_cancel_handle" in adapted_header
    assert adapted_source.count("m_native_cancel_handle.cancel();") == 2


def test_fetching_transfers_handle_and_clears_on_completion():
    source = (UPSTREAM / "Fetch/Fetching/Fetching.cpp").read_text()
    adapted = adapter.adapt_fetching(source)
    assert "set_native_cancel_handle(load_request.take_native_cancel_handle())" in adapted
    assert "controller->clear_native_cancel_handle();" in adapted


def test_resource_loader_stores_broker_ticket():
    source = (ROOT / "build/ladybird-native-network-next/ResourceLoader.cpp").read_text()
    adapted = adapter.adapt_resource_loader(source)
    assert "request.set_native_cancel_handle" in adapted
    assert "NativeFetch::CancelHandle(ticket)" in adapted


def test_cancel_handle_is_ticket_backed():
    helper = (ROOT / "experiments/ladybird-native-network-next/native_cancel_handle.h").read_text()
    assert "unsigned m_ticket { 0 }" in helper
    assert "#include <functional>" not in helper
    assert "NativeHTTPS::cancel(ticket)" in helper


if __name__ == "__main__":
    for test in (
        test_load_request_carries_native_cancel_handle,
        test_fetch_controller_cancels_native_request_on_stop_and_abort,
        test_fetching_transfers_handle_and_clears_on_completion,
        test_resource_loader_stores_broker_ticket,
        test_cancel_handle_is_ticket_backed,
    ):
        test()
    print("PASS native Fetch cancellation adapter")
