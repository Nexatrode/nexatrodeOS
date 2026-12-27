"""Safety policy for hidden disposable desktop input tests."""

def hidden_mode_allowed(manifest, *, boot_only, ladybird_storage_e2e,
                        ladybird_smoke_only=False):
    if boot_only or ladybird_storage_e2e:
        return True
    if ladybird_smoke_only:
        return (manifest.get('ladybird') is True and
                manifest.get('saved_data_used') is False)
    return (manifest.get('ladybird') is True and
            manifest.get('saved_data_used') is False)


def disposable_storage_reuse_allowed(session, manifest):
    """Allow a new storage E2E only on an explicitly disposable, unpassed VM.

    The runner recreates that VM's blank test disk before boot. A passed
    storage session is never eligible because its key was enrolled already.
    """
    return (
        session.get('saved_data_used') is False
        and session.get('test_passed') is False
        and manifest.get('saved_data_used') is False
        and manifest.get('ladybird') is True
        and manifest.get('ladybird_storage') is True
        and manifest.get('wrapped_session') is True
    )
