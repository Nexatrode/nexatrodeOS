//! Policy outcome and existing exact ELF admission/receipt observations.
use super::*;
impl RuntimeDomain{
 pub(super) fn show_elf_full_rx(&self,d:&Display,owner:&ModemOwner){
  self.show_elf_wlan_boundary(d,owner);d.replace_line(1,"ELF FULL RX TURN");
  let t=self.router.elf_full_rx_trace();d.header_label(4,"RX TURN FLAGS RX TX ACK RETRY");
  d.header_row(4,true,&[(t.flags,8),(t.received,8),(t.published,8),(t.acknowledged,8),(t.retry,8)]);
 }
}
