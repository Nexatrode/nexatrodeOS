#!/usr/bin/env python3
"""Embed the fixed LibJS regression scripts, without a guest filesystem."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
    cases=json.loads((HERE/'vm_cases.json').read_text());assert len({c['name'] for c in cases})==len(cases)
    lines=['#pragma once','static constexpr struct NativeCase {char const* name;char const* source;char const* after_jobs;} native_cases[]={']
    lines += ['{'+json.dumps(c['name'])+','+json.dumps(c['script'],ensure_ascii=False)+','+(json.dumps(c['after_jobs'],ensure_ascii=False) if 'after_jobs' in c else 'nullptr')+'},' for c in cases]
    lines+=['};']
    p=HERE.parents[1]/'build/ladybird-native-vm/generated/LibJS/NativeCases.h';p.parent.mkdir(parents=True,exist_ok=True);p.write_text('\n'.join(lines)+'\n')
if __name__=='__main__':main()
