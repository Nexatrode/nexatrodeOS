# SPDX-License-Identifier: BSD-2-Clause
"""Hand-counted source positions exercised through real native ErrorEvents."""
LINE_PAGE = b'''<!doctype html>
<html>
<head><title>Native parser source positions</title></head>
<body>
<h1>Upstream parser controller</h1>
<p id="status">Checking source positions</p>
<script>
globalThis.parserErrors=[];
window.addEventListener('error',function(e){e.preventDefault();parserErrors.push([e.message,e.lineno,e.filename]);__httpsCheck('parser-line-observed',true,e.message+':'+e.lineno)});
</script>
<p>Runtime error follows on line 14.</p>
<script>
// Preserve this newline and the next source line.
throw new Error('native parser line');
</script>
<p>Parsing must continue after the error.</p>
<script>
__httpsCheck('parser-line-runtime',parserErrors.length===1&&parserErrors[0][0]==='native parser line'&&parserErrors[0][1]===14);
__httpsCheck('parser-line-url',parserErrors.length===1&&parserErrors[0][2].endsWith('/parser-lines.html'));
document.getElementById('status').textContent='Native parser source positions checked';
__httpsCheck('parser-line-done',true);
</script>
</body>
</html>
'''
NOSCRIPT_PAGE = b'''<!doctype html><html><head><title>Native scripting mode</title></head><body>
<h1>Native browser scripting mode</h1><p id="status">Checking inert fallback content</p>
<noscript style="display:none"><p id="fallback-node">This must remain raw text.</p><script>__httpsCheck('parser-noscript-executed',false)</script></noscript>
<script>
__httpsCheck('parser-noscript-dom',document.getElementById('fallback-node')===null);
document.getElementById('status').textContent='Active browser uses normal parser scripting mode';
__httpsCheck('parser-noscript-done',true);
</script></body></html>'''

def extend(content, port=443):
    content['/parser-lines.html'] = ('text/html', LINE_PAGE)
    content['/parser-noscript.html'] = ('text/html', NOSCRIPT_PAGE)
    content['/parser-customized.html'] = ('text/html', b'<!doctype html><html><body><div is="x-widget">Unsupported customized element</div><script>__fixtureStale()</script></body></html>')
    return content

def add(content):
    import importlib.util
    from pathlib import Path
    path=Path(__file__).resolve().parent.parent/'ladybird-native-inline-scripts/fixtures.py'
    spec=importlib.util.spec_from_file_location('parser_inline_fixtures',path)
    parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
    return extend(parent.add(content))
