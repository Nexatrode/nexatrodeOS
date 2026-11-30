# SPDX-License-Identifier: BSD-2-Clause
"""A serial prefix or unfinished numeric field is not evidence of a completed frame."""
import re

def frame_pattern(scroll=None):
 number=r'-?\d+(?:\.\d+)?' if scroll is None else re.escape(format(float(scroll),'.0f'))
 return r'PAINT\|FRAME\|[^\r\n]*\|scroll=(?P<scroll>'+number+r')\r?\n'
