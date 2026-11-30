//! Reserve status alongside the unchanged exact close/receipt evidence.
use super::*;
/* ELF_WRITER_RECEIPT_BEGIN */
#[cfg(feature="sunfish-elf-writer-receipt")]
#[path="pixel_mpss_elf_writer_receipt.rs"]
mod writer_receipt;
/* ELF_WRITER_RECEIPT_END */
impl RuntimeDomain{
 pub(super) fn show_elf_bounded_reserve(&self,d:&Display,owner:&ModemOwner){
/* ELF_WRITER_RECEIPT_BEGIN */
  #[cfg(feature="sunfish-elf-writer-receipt")]
  {self.show_elf_writer_receipt(d,owner);return;}
/* ELF_WRITER_RECEIPT_END */
  self.show_efs_close_fifo(d,owner);d.replace_line(1,"ELF BOUNDED RESERVE");
  let s=owner.elf_bounded_reserve_status();let writer=owner.elf_window_trace().map_or(0,|w|u32::from(w.writer.finished)|(u32::from(w.writer.active)<<1)|(u32::from(w.writer.regressed)<<2));d.header_label(10,"RES EN SPENT USED SLOT WIN POOL WRITER MATCH");
  d.header_row(10,true,&[(s[0],1),(s[1],1),(s[2],1),(s[3],2),(owner.elf_window_trace().map_or(0,|w|u32::from(w.finished)),1),(owner.elf_tx_slots().map_or(0,|c|u32::from(c.finished)),1),(writer,8),(u32::from(owner.elf_bounded_trace_matches()),1)]);
 }
}
