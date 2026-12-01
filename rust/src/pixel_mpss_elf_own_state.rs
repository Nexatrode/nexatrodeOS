//! Exact first rejected-own-return predicates with same-boot admission context.
use super::*;
impl RuntimeDomain{
 pub(super)fn show_elf_own_state(&self,d:&Display,owner:&ModemOwner){
  self.show_elf_own_return(d,owner);d.replace_line(1,"ELF OWN RETURN STATE");
  let t=owner.elf_between_trace();let retained=t.map_or(0,|t|t.writers.iter().filter(|r|r.pass!=0).count());
  d.header_label(4,"WR N OMIT RX N OMIT LAST_PASS");
  d.header_row(4,true,&[t.map_or(u32::MAX,|t|t.writer_count),t.map_or(u32::MAX,|t|t.writer_omitted.saturating_add(retained.saturating_sub(8)as u32)),t.map_or(u32::MAX,|t|t.rx_count),t.map_or(u32::MAX,|t|t.rx_omitted),t.map_or(u32::MAX,|t|t.last_pass)].map(|v|(v,8)));
  for row in 6..=9{d.replace_line(row,"");}
  for i in 0..8{let index=if retained<=8||i<4{i}else{retained-4+i-4};let r=t.and_then(|t|t.writers.get(index)).filter(|r|r.pass!=0);
   let v=r.map_or([u32::MAX;9],|r|[r.pass,self.time_from_us(Some(self.runtime_started),(r.start!=u64::MAX).then_some(r.start)),self.time_from_us(Some(self.runtime_started),(r.end!=u64::MAX).then_some(r.end)),u32::from(r.command),u32::from(r.kind),u32::from(r.flags),u32::from(r.transaction),r.parameter,u32::from(r.result)]);d.wire_row(6+i/4,i%4,&v.map(|v|(v,8)));
  }
  let w=owner.elf_window_trace();d.header_label(8,"ADMIT SQ US WHY N GATE TX0 TX1 PROD OMIT");
  let first=w.and_then(|w|w.ledger.iter().flatten().next());let last=w.and_then(|w|w.ledger.iter().flatten().last());
  let hidden=w.map_or(u32::MAX,|w|w.ledger.iter().flatten().count().saturating_sub(2)as u32);
  for(i,a)in[first,last].into_iter().enumerate(){
   let fields=a.map_or([u32::MAX;7],|a|[a.sequence,self.time_from_us(Some(self.runtime_started),a.at),u32::from(a.reason),u32::from(a.count),u32::from(a.gates),a.entries[0].filter(|e|matches!(e.kind,3..=5)).map_or(u32::MAX,|e|u32::from(e.transaction)),a.entries[1].filter(|e|matches!(e.kind,3..=5)).map_or(u32::MAX,|e|u32::from(e.transaction))]);
   let mut v=[u32::MAX;9];v[..7].copy_from_slice(&fields);v[7]=w.map_or(u32::MAX,|w|w.ledger_omitted);v[8]=w.map_or(u32::MAX,|w|w.ledger_omitted.saturating_add(hidden));d.wire_row(8,2+i,&v.map(|v|(v,8)));
  }
  let s=owner.elf_own_state();d.header_label(9,"OWN ID SLOT ST PASS MISS FREE LEN SENT");
  d.wire_row(9,2,&s.map_or([u32::MAX;8],|s|[s.intent,s.slot,s.state,s.passed,(!s.passed)&0x3fff,s.free,s.len,s.sent]).map(|v|(v,8)));
 }
}
