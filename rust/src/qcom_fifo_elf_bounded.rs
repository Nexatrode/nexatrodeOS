use super::*;
impl<I:Io> Adapter<I>{
 pub fn enable_elf_bounded_reserve(&mut self){self.session.enable_elf_bounded_reserve();}
 pub(crate) fn elf_bounded_request(&self,h:&RequestHandle)->bool{self.session.elf_bounded_request(h)}
 pub fn elf_bounded_trace_matches(&self)->bool{self.session.elf_bounded_trace_matches()}
 pub fn elf_bounded_reserve_status(&self)->[u32;4]{self.session.elf_bounded_reserve_status()}
}
