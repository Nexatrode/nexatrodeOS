# SPDX-License-Identifier: BSD-2-Clause
"""Controlled guest checks for upstream Location properties and navigation."""
import re,time

def run(d,result):
 def check(name,start=0):return d.wait(r'NHTTPS\|CHECK\|'+re.escape(name)+r'\|ok=1',start)
 def page(start,path):return d.wait(r'NHTTPS\|PAGE\|url=https://10\.0\.2\.2:[0-9]+/'+re.escape(path),start)
 start=d.load('/location-api.html?start')
 check('location-components',start);check('location-denied',start);check('location-bounds',start)
 d.fsnapshot('location-api');result['fragments'].update({'location-components':True,'location-denied':True,'location-bounds':True})
 start=d.fclick('location-assign',start);page(start,'location-target.html?via=assign');check('location-assign',start);d.settled(start);result['fragments']['location-assign']=True
 start=d.fclick('location-href',start);page(start,'location-target.html?via=href');check('location-href',start);d.settled(start);result['fragments']['location-href']=True
 start=d.fclick('location-replace',start);page(start,'location-target.html?via=replace');check('location-replace',start);d.settled(start);result['fragments']['location-replace']=True
 before=d.requests('/location-target.html')
 start=d.fclick('location-reload',start);check('location-reload-request',start);page(start,'location-target.html?via=replace');result['fragments']['location-reload']=True
 deadline=time.monotonic()+5
 while d.requests('/location-target.html')<=before and time.monotonic()<deadline:time.sleep(.03)
 assert d.requests('/location-target.html')==before+1,(before,d.requests('/location-target.html'))
 d.settled(start);d.fsnapshot('location-reload')
 # Replace must overwrite the href-setter entry. One Back reaches assign,
 # and a second reaches the original Location API page.
 cursor=len(d.output());d.keys(['alt','left']);page(cursor,'location-target.html?via=assign');check('location-assign',cursor);d.settled(cursor)
 cursor=len(d.output());d.keys(['alt','left']);page(cursor,'location-api.html?start');check('location-components',cursor);d.settled(cursor)
 assert not re.search(r'NHTTPS\|CHECK\|location-[^\r\n]*\|ok=0',d.output()),d.output()[-3000:]
 result['checks'].append('Real upstream Location component getters reflect the active HTTPS URL; unsupported, malformed, oversized, and denied destinations fail atomically')
 result['checks'].append('Location.assign, href, replace and reload use the bounded native HTTPS loader; replace history and Back behavior are verified')
