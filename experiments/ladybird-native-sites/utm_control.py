#!/usr/bin/env python3
"""Small retryable wrapper around UTM's host control command."""
import subprocess

CTL='/Applications/UTM.app/Contents/MacOS/utmctl'

def ctl(*args):
    command=[CTL,*args]
    try:return subprocess.run(command,capture_output=True,text=True,timeout=12)
    except subprocess.TimeoutExpired as error:
        def decoded(value):return value.decode(errors='replace') if isinstance(value,bytes) else value or ''
        return subprocess.CompletedProcess(command,124,decoded(error.stdout),
            'UTM control request timed out after 12 seconds: '+decoded(error.stderr))
