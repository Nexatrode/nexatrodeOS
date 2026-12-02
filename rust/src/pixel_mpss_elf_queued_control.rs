//! Existing exact ELF gates beside complete bounded writer and consumed RX journals.
use super::*;
impl RuntimeDomain {
 pub(super) fn show_elf_queued_control(&self,d:&Display,owner:&ModemOwner){
  self.show_elf_between(d,owner);d.replace_line(1,"ELF QUEUED CONTROL");
  let age=|t|self.time_from_us(Some(self.runtime_started),t);
  let window=owner.elf_window_trace();let publication=window.and_then(|w|w.writer.publication);
  let journal=owner.elf_between_trace();
  d.header_label(4,"WR N OMIT RX N OMIT LAST_PASS MASK");
  d.header_row(4,true,&[journal.map_or(u32::MAX,|t|t.writer_count),journal.map_or(u32::MAX,|t|t.writer_omitted),journal.map_or(u32::MAX,|t|t.rx_count),journal.map_or(u32::MAX,|t|t.rx_omitted),journal.map_or(u32::MAX,|t|t.last_pass),publication.map_or(u32::MAX,|p|p.mask)].map(|v|(v,8)));
  d.header_label(15,"ELF PRIO0-7 / GRANT0-5");
  d.wire_row(15,2,&publication.map_or([u32::MAX;8],|p|p.turn_gates).map(|v|(v,8)));
  let grants=publication.map_or([u32::MAX;12],|p|p.grant_gates);
  d.wire_row(15,3,&grants[..6].try_into().map(|v:[u32;6]|v.map(|v|(v,8))).unwrap());
  d.header_label(25,"ELF GRANT6-B / OWN STATUS");
  d.wire_row(25,2,&grants[6..].try_into().map(|v:[u32;6]|v.map(|v|(v,8))).unwrap());
  let own=owner.elf_own_return_trace();
  d.wire_row(25,3,&[u32::from(owner.elf_own_return_enabled()),u32::from(own.is_some()),own.map_or(u32::MAX,|t|t.intent),own.map_or(u32::MAX,|t|t.attempts),own.map_or(u32::MAX,|t|t.committed),own.map_or(u32::MAX,|t|t.result)].map(|v|(v,8)));
  d.header_label(26,"OWN STATE / LAST ADMISSION");
  d.wire_row(26,2,&owner.elf_own_state().map_or([u32::MAX;8],|s|[s.intent,s.slot,s.state,s.passed,(!s.passed)&0x3fff,s.free,s.len,s.sent]).map(|v|(v,8)));
  let last=window.and_then(|w|w.ledger.iter().flatten().last());
  let omitted=window.map_or(u32::MAX,|w|w.ledger_omitted.saturating_add(w.ledger.iter().flatten().count().saturating_sub(1)as u32));
  let mut values=[u32::MAX;9];
  if let Some(a)=last{values[..7].copy_from_slice(&[a.sequence,age(a.at),u32::from(a.reason),u32::from(a.count),u32::from(a.gates),a.entries[0].filter(|e|matches!(e.kind,3..=5)).map_or(u32::MAX,|e|u32::from(e.transaction)),a.entries[1].filter(|e|matches!(e.kind,3..=5)).map_or(u32::MAX,|e|u32::from(e.transaction))]);}
  values[7]=window.map_or(u32::MAX,|w|w.ledger_omitted);values[8]=omitted;
  d.wire_row(26,3,&values.map(|v|(v,8)));
 }
}
