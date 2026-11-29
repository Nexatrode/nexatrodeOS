//! Existing boundary evidence plus the one-shot receive handoff outcome.
use super::*;
impl RuntimeDomain{
 pub(super) fn show_elf_early_service(&self,d:&Display,owner:&ModemOwner){
  self.show_elf_full_rx(d,owner);d.replace_line(1,"ELF EARLY SERVICE");
  let t=owner.elf_receive_handoff_trace();d.header_label(5,"EARLY FLAGS RX TX ADMIT TRIES");
  d.header_row(5,true,&[(t[0],8),(t[1],8),(t[2],8),(owner.elf_window_trace().map_or(0,|w|w.attempts),8)]);
 }
}
