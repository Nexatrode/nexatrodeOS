#!/usr/bin/env python3
"""Generate a candidate bounded comment and attribute position history in a copied Rust port.

This is restricted to ordinary comment and attribute-value states. It is
experimental and does not bound tag names or other tokenizer states.
"""
import argparse, hashlib
from pathlib import Path
EXPECTED = 'aed5f2460dc08051274b6929c389aad8ef34809bb0c5a50aabe87abb48d23908'
NEEDLE = '            let last = *self.source_positions.last().unwrap();\n            self.source_positions.push(last);'
ADDITION = '''
            if matches!(self.state, State::Comment | State::BogusComment | State::AttributeValueDoubleQuoted | State::AttributeValueSingleQuoted | State::AttributeValueUnquoted) && self.source_positions.len() > 8 {
                let remove = self.source_positions.len() - 8;
                self.source_positions.drain(..remove);
            }'''
def apply(source: str) -> str:
    assert hashlib.sha256(source.encode()).hexdigest() == EXPECTED, 'unexpected tokenizer revision'
    assert source.count(NEEDLE) == 1
    return source.replace(NEEDLE, NEEDLE + ADDITION)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('copied_port', type=Path)
    args = parser.parse_args()
    p = args.copied_port / 'Libraries/LibWeb/HTML/Parser/Rust/src/tokenizer.rs'
    p.write_text(apply(p.read_text()))
if __name__ == '__main__': main()
