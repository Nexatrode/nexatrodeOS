#!/usr/bin/env python3
"""Extract pinned C++ definitions, including constructors with braced arguments."""
import re

def masked(text):
    out=list(text);i=0
    def blank(a,b):
        for j in range(a,b):
            if out[j]!='\n':out[j]=' '
    while i<len(text):
        start=i
        if text.startswith('//',i):
            end=text.find('\n',i);i=len(text) if end<0 else end;blank(start,i)
        elif text.startswith('/*',i):
            end=text.find('*/',i+2);assert end>=0;i=end+2;blank(start,i)
        elif text.startswith('R"',i):
            a=text.find('(',i+2);assert a>=0;delimiter=text[i+2:a];b=text.find(')'+delimiter+'"',a+1);assert b>=0;i=b+len(delimiter)+2;blank(start,i)
        elif text[i] in ('"',"'") and not(text[i]=="'" and i>0 and text[i-1].isdigit() and i+1<len(text) and text[i+1].isalnum()):
            quote=text[i];i+=1
            while i<len(text):
                if text[i]=='\\':i+=2
                elif text[i]==quote:i+=1;break
                else:i+=1
            blank(start,min(i,len(text)))
        else:i+=1
    return ''.join(out)

def function(text,signature):
    mask=masked(text);start=text.index(signature)
    while True:
        m=re.search(r'^\{',mask[start:],re.M);assert m,signature
        opening=start+m.start()
        if ';' not in mask[start:opening]:break
        start=text.index(signature,start+len(signature))
    depth=1;end=opening+1
    while depth:
        if mask[end]=='{':depth+=1
        if mask[end]=='}':depth-=1
        end+=1
    return text[start:end]
