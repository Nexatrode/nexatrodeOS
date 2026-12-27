# SPDX-License-Identifier: BSD-2-Clause
import shutil
from pathlib import Path
def prepare(stage,root,here):
 port=stage/'port'
 if not port.exists():shutil.copytree(root/'build/ladybird-native-layout/port',port)
 p=port/'Libraries/LibWeb/HTML/Parser/Rust/src/parser.rs'
 original=(root/'build/ladybird-native-layout/port/Libraries/LibWeb/HTML/Parser/Rust/src/parser.rs').read_text()
 s=original.replace('    fn run(&mut self, stop_at_insertion_point: bool) {','    fn run(&mut self, stop_at_insertion_point: bool) -> bool {')
 hook='''            // Native profile admission happens before processing this token.
            // No exception or nonlocal jump crosses the Rust/C++ boundary.
            let tag=token.tag_name();
            // Autonomous custom-element names use upstream HTMLUnknownElement
            // creation and CustomElementRegistry upgrade callbacks. MathML is
            // still outside this native parser profile.
            let unsupported=if tag=="math"{1}else{0};
            let attrs=match &token.payload {TokenPayload::Tag {attributes,..}=>attributes.len(),_=>0};
            if !unsafe {ladybird_html_parser_admit_token(self.host,self.stack_of_open_elements.len(),self.list_of_active_formatting_elements.len(),unsupported,attrs)} {
                self.flush_character_insertions();
                return false;
            }
'''
 s=s.replace('            if self.next_line_feed_can_be_ignored {',hook+'            if self.next_line_feed_can_be_ignored {',1)
 s=s.replace('        self.flush_character_insertions();\n    }\n\n    fn process_using_the_rules_for','        self.flush_character_insertions();\n        true\n    }\n\n    fn process_using_the_rules_for',1)
 s=s.replace('    tree_builder.run(stop_at_insertion_point);','    if !tree_builder.run(stop_at_insertion_point) {return RustFfiHtmlParserRunResult::Unsupported;}')
 s+='\nunsafe extern "C" {fn ladybird_html_parser_admit_token(host:*mut c_void,depth:usize,formatting:usize,unsupported:u32,attrs:usize)->bool;}\n'
 assert s!=original and '-> bool {\n        loop' in s
 p.write_text(s)
 shutil.copyfile(root/'build/ladybird-native-layout/aarch64-nexatrode.json',stage/'aarch64-nexatrode.json')
