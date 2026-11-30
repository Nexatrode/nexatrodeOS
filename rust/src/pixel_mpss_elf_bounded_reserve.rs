//! Reserve status alongside the unchanged exact close/receipt evidence.
use super::*;
impl RuntimeDomain{
 pub(super) fn show_elf_bounded_reserve(&self,d:&Display,owner:&ModemOwner){
  self.show_efs_close_fifo(d,owner);d.replace_line(1,"ELF BOUNDED RESERVE");
  let s=owner.elf_bounded_reserve_status();d.header_label(10,"RESERVE ENABLE SPENT USED SLOT WIN_FIN POOL_FIN");
  d.header_row(10,true,&[(s[0],8),(s[1],8),(s[2],8),(s[3],8),(owner.elf_window_trace().map_or(0,|w|u32::from(w.finished)),8),(owner.elf_tx_slots().map_or(0,|c|u32::from(c.finished)),8)]);
 }
}
