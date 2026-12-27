#!/usr/bin/env python3
# Derives the web-font fixture from OFL Roboto Regular. Lowercase code points
# map to the capital glyphs so a rendered web font is distinguishable in
# scanout from the embedded Roboto fallback. Requires fontTools and brotli.
import sys
from pathlib import Path
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
source = HERE / 'Roboto-Regular.woff2'
target = HERE / 'NexaRemoteRobotoCaps.woff2'
font = TTFont(source)
for table in font['cmap'].tables:
    if table.isUnicode():
        for lower in range(ord('a'), ord('z') + 1):
            upper = lower - 32
            if upper in table.cmap:
                table.cmap[lower] = table.cmap[upper]
for record in font['name'].names:
    if record.nameID in (1, 3, 4, 6, 16):
        text = 'NexaRemoteRobotoCaps' if record.nameID in (1, 4, 16) else 'NexaRemoteRobotoCaps-Regular'
        record.string = text
font.flavor = 'woff2'
font.save(target)
sys.stdout.write(f'{target} {target.stat().st_size}\n')
