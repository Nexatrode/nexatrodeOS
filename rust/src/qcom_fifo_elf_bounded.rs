use super::*;
impl<I:Io> Adapter<I>{
 pub fn enable_elf_bounded_reserve(&mut self){self.session.enable_elf_bounded_reserve();}
 pub fn elf_bounded_reserve_status(&self)->[u32;4]{self.session.elf_bounded_reserve_status()}
}
