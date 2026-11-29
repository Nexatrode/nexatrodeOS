#!/usr/bin/env python3
"""Replace only an explicitly selected upstream definition."""
from adapt import function

def patch(text,signature,body):
    original=function(text,signature)
    # Preserve the full declaration when a caller selects by a signature prefix.
    declaration=original[:original.index('{')].rstrip()
    return text.replace(original,declaration+'\n{\n'+body+'\n}')
