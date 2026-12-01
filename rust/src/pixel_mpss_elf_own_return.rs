//! Pure overlay of exact ELF own-return selection and the complete prior journals.
use super::*;
impl RuntimeDomain{
 pub(super)fn show_elf_own_return(&self,d:&Display,owner:&ModemOwner){
  self.show_elf_between(d,owner);d.replace_line(1,"ELF OWN RETURN TURN");
  let t=owner.elf_own_return_trace();
  d.header_label(25,"OWN ENABLE BOUND ID TRY COMMIT RESULT");
  d.header_row(25,true,&[u32::from(owner.elf_own_return_enabled()),u32::from(t.is_some()),t.map_or(u32::MAX,|t|t.intent),t.map_or(u32::MAX,|t|t.attempts),t.map_or(u32::MAX,|t|t.committed),t.map_or(u32::MAX,|t|t.result)].map(|v|(v,8)));
  d.header_label(26,"OWN GATES 0 1 2 3 4 5 6 7");d.wire_row(26,2,&t.map_or([u32::MAX;8],|t|t.gates).map(|v|(v,8)));
 }
}
