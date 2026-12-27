#!/usr/bin/env python3
"""Classify the observable result of a disposable live-site probe."""
import re

def assert_guest_healthy(chunk):
    fatal = ('LADYBIRD|FAIL|', 'MON|ERROR', 'VMFault', 'LIBWEB|DENY|',
             'WINDOW|STALE-CALLBACK|FAIL', 'SCRIPT|OLD-DOCUMENT-EVAL')
    failures=[marker for marker in fatal if marker in chunk]
    assert not failures, f'guest fault markers {failures!r}: {chunk[-3500:]}'

def assert_example_page_exception(chunk):
    if 'SCRIPT|UNHANDLED-EXCEPTION' not in chunk:
        return
    pages=re.findall(r'NHTTPS\|PAGE\|url=([^|\r\n]+)',chunk)
    diagnostics=re.findall(r'SCRIPT\|DIAGNOSTIC\|([^\r\n]+)',chunk)
    allowed={
        'Cannot access property "children" on undefined object "B"',
        "undefined is not a function (evaluated from 'B.querySelectorAll')",
    }
    assert pages and pages[-1]=='https://example.org/' and diagnostics and diagnostics[-1] in allowed, \
        f'unexpected page script exception: {chunk[-2500:]}'

def classify(chunk):
    errors=re.findall(r'(?:NHTTPS\|ERROR|HTTPS\|ERROR|NHTTPS\|HTTP-ERROR|NHTTPS\|REDIRECT-DENIED|SITE\|PAGE-ERROR|SCRIPT\|DIAGNOSTIC|IMAGE\|ERROR|IMAGE\|LIMIT)[^\r\n]*',chunk)
    page=chunk.find('NHTTPS|PAGE|url=')
    committed=page>=0
    settled=committed and 'SITE|IDLE|pending=0' in chunk[page:]
    failed='SITE|PAGE-ERROR' in chunk or 'NHTTPS|NAVIGATION-FAILED' in chunk or 'IMAGE|ERROR' in chunk or 'IMAGE|LIMIT' in chunk
    return dict(page_committed=committed,page_settled=settled,loaded=committed and settled and not failed,errors=errors[-8:])
