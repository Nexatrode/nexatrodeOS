"""Idempotently adapt legacy resource MIME checks to upstream MIME records."""


def patch_or_accept_upstream_mime(source: str, legacy: str, replacement: str, evidence: str) -> str:
    count = source.count(legacy)
    if count == 1:
        return source.replace(legacy, replacement)
    assert count == 0 and evidence in source, "unrecognized MIME source; refusing an unverified resource profile"
    return source
