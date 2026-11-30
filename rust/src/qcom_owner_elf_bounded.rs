use super::*;
impl<I:Io> Owner<I>{
 pub fn enable_elf_bounded_reserve(&mut self){self.adapter.enable_elf_bounded_reserve();}
 pub fn elf_bounded_reserve_status(&self)->[u32;4]{self.adapter.elf_bounded_reserve_status()}
}
