//! Existing queued control journals plus the bounded normal-return outcome.
use super::*;
impl RuntimeDomain {
 pub(super)fn show_elf_normal_announcement(&self,d:&Display,owner:&ModemOwner){
  self.show_elf_queued_control(d,owner);d.replace_line(1,"ELF NORMAL AD RETURN");
  d.header_label(25,"ELF GRANT6 TO B NORMAL RXDONE");
  let grants=owner.elf_window_trace().and_then(|w|w.writer.publication).map_or([u32::MAX;12],|p|p.grant_gates);
  d.wire_row(25,2,&grants[6..].try_into().map(|v:[u32;6]|v.map(|v|(v,8))).unwrap());
  let t=owner.elf_normal_announcement_trace();
  d.wire_row(25,3,&[u32::from(owner.elf_normal_announcement_enabled()),t.map_or(u32::MAX,|t|t.control),t.map_or(u32::MAX,|t|t.elf),t.map_or(0,|t|t.attempts),t.map_or(0,|t|t.committed),t.map_or(0,|t|t.result),t.map_or(u32::MAX,|t|u32::from(t.own_done))].map(|v|(v,8)));
 }
}
