#!/usr/bin/env python3
"""Extract known pinned upstream function definitions for explicit adaptations."""
def function(text,signature):
    start=text.index(signature)
    # Skip forward declarations rather than treating the next definition's body
    # as part of a declaration. Our signatures have no braced default arguments.
    while True:
        opening=text.index('{',start)
        semicolon=text.find(';',start,opening)
        if semicolon<0:break
        start=text.index(signature,start+len(signature))
    depth=1;end=opening+1
    while depth:
        if text[end]=='{':depth+=1
        if text[end]=='}':depth-=1
        end+=1
    return text[start:end]
