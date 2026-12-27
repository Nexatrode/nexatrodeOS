# SPDX-License-Identifier: BSD-2-Clause
"""Keep the fragment test pages inside the native control admission bound."""
from fixtures import BUTTONS, PAGE, SCRIPT

LIMIT = 16
assert PAGE.count(b"<button") + PAGE.count(b"<input") <= LIMIT
assert b'id="hash-hidden"' not in PAGE
assert b'id="hash-mutate"' not in PAGE and "getElementById('hash-mutate')" not in SCRIPT
assert b'id="hash-capacity"' not in PAGE and "getElementById('hash-capacity')" not in SCRIPT
assert b'id="history-back"' not in PAGE and b'id="history-forward"' not in PAGE
assert BUTTONS.count("<button") == 12
print("PASS fragment fixtures stay within the 16-control native profile bound")
