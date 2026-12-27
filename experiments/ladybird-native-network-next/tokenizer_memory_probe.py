#!/usr/bin/env python3
"""Measure upstream tokenizer position history on deterministic host inputs.

This instruments a copied tokenizer only; it never changes the guest binary or
its source tree. Use the results to guide a separately tested port change.
"""
import hashlib, json, os, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
STAGE = ROOT / 'build/ladybird-native-network-next/tokenizer-memory-probe'
SOURCE = ROOT / 'build/ladybird-native-selection/port/Libraries/LibWeb/HTML/Parser/Rust/src'
GENERATED = ROOT / 'build/ladybird-native-selection/rust-target/aarch64-nexatrode/release/build/libweb_html_tokenizer/6530e4a027a34b8e/out'

def main():
    STAGE.mkdir(parents=True, exist_ok=True)
    for name in ('entities.rs', 'token.rs', 'interned_names.rs'):
        (STAGE / name).write_bytes((SOURCE / name).read_bytes())
    from tokenizer_comment_profile import apply
    original = (SOURCE / 'tokenizer.rs').read_text()
    source = original
    needle = '            let last = *self.source_positions.last().unwrap();\n            self.source_positions.push(last);'
    assert source.count(needle) == 1
    source = source.replace(needle, needle + '\n            HISTORY_PEAK.fetch_max(self.source_positions.len(), std::sync::atomic::Ordering::Relaxed);')
    source += '\npub static HISTORY_PEAK: std::sync::atomic::AtomicUsize = std::sync::atomic::AtomicUsize::new(0);\n'
    (STAGE / 'baseline.rs').write_text(source)
    (STAGE / 'main.rs').write_text(r'''mod entities; mod interned_names; mod token; mod tokenizer;
use std::hash::{Hash, Hasher};
use std::sync::atomic::Ordering;
fn probe(name: &str, input: String) {
 tokenizer::HISTORY_PEAK.store(0, Ordering::Relaxed);
 let mut t = tokenizer::HtmlTokenizer::new(input.chars().map(|c| c as u32).collect());
 let mut count = 0usize;
 let mut hash = std::collections::hash_map::DefaultHasher::new();
 while let Some(token) = t.next_token(false, false) {
  let eof = matches!(token.token_type, token::TokenType::EndOfFile);
  format!("{:?}", token).hash(&mut hash); count += 1;
  if eof { break; }
 }
 println!("{}|bytes={}|tokens={}|history_peak={}|position_bytes={}|hash={:016x}",
  name,input.len(),count,tokenizer::HISTORY_PEAK.load(Ordering::Relaxed),
  tokenizer::HISTORY_PEAK.load(Ordering::Relaxed)*std::mem::size_of::<token::Position>(),hash.finish());
}
fn main() {
 probe("ascii-comment-1m", format!("<!--{}--><p>x</p>", "x".repeat(1048576)));
 probe("line-comment-256k", format!("<!--{}--><p>x</p>", "x\n".repeat(131072)));
 probe("bogus-comment-256k", format!("<?{}><p>x</p>", "x".repeat(262144)));
 probe("attribute-256k", format!("<p title='{}'>x</p>", "x".repeat(262144)));
 probe("entity", "<p>&notit; &CounterClockwiseContourIntegral; &amp; &bad;</p>".into());
 probe("attribute-1m", format!("<p title='{}'>x</p>", "x".repeat(1048576)));
 probe("double-attribute-nonascii", format!("<p title=\"{}\">x</p>", "é&notit;\r\n".repeat(2000)));
 probe("unquoted-attribute", format!("<p title={}>x</p>", "x".repeat(262144)));
 let chars = ["x", "-", "!", "<", ">", "\r", "\n", "\0", "é", "&"];
 let mut seed = 0x91712419u64;
 for i in 0..400 {
  let mut s = if i % 2 == 0 { "<!--".to_string() } else { "<?".to_string() };
  for _ in 0..(20 + i % 100) { seed=seed.wrapping_mul(6364136223846793005).wrapping_add(1); s.push_str(chars[(seed >> 32) as usize % chars.len()]); }
  s.push_str("--><p title='x'>a&amp;b</p>");
  probe(&format!("corpus-{i}"), s);
  let quote = match i % 3 { 0 => "'", 1 => "\"", _ => "" };
  let mut a = format!("<p data-value={quote}");
  for _ in 0..(20 + i % 100) { seed=seed.wrapping_mul(6364136223846793005).wrapping_add(1); a.push_str(chars[(seed >> 32) as usize % chars.len()]); }
  a.push_str(quote); a.push_str(" data-next='&notit; &amp;'>done</p>");
  probe(&format!("attribute-corpus-{i}"), a);
 }
}
''')
    env = dict(os.environ, OUT_DIR=str(GENERATED))
    candidate = apply(original).replace(needle, needle + '\n            HISTORY_PEAK.fetch_max(self.source_positions.len(), std::sync::atomic::Ordering::Relaxed);')
    candidate += '\npub static HISTORY_PEAK: std::sync::atomic::AtomicUsize = std::sync::atomic::AtomicUsize::new(0);\n'
    results = {}
    for name, contents in [('baseline', source), ('candidate', candidate)]:
        (STAGE/'tokenizer.rs').write_text(contents)
        subprocess.run(['rustc', '--edition=2024', '-O', '-Awarnings', str(STAGE/'main.rs'), '-o', str(STAGE/name)], env=env, check=True)
        results[name] = subprocess.run([str(STAGE/name)], text=True, capture_output=True, check=True).stdout.splitlines()
    assert len(results['baseline']) == len(results['candidate']) == 808
    for a, b in zip(results['baseline'], results['candidate']):
        def semantic(line):
            fields=line.split('|')
            return (fields[0], fields[1], fields[2], fields[-1])
        assert semantic(a) == semantic(b), (a, b)
    (STAGE/'result.txt').write_text('\n'.join(results['baseline'][:8]+results['candidate'][:8])+'\n')
    meta = {'scope':'host differential instrumentation only; not a guest fix', 'source_sha256':hashlib.sha256((SOURCE/'tokenizer.rs').read_bytes()).hexdigest(), 'cases':len(results['baseline']), 'token_stream_hashes_equal':True, 'baseline':results['baseline'][:8], 'candidate':results['candidate'][:8]}
    (STAGE/'result.json').write_text(json.dumps(meta, indent=2)+'\n')
    print(json.dumps(meta, indent=2))
if __name__ == '__main__': main()
