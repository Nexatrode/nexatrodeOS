//! Pure projection of the existing exact ELF postpublication work window.
use super::*;
impl RuntimeDomain {
 pub(super) fn show_elf_completion_work(&self,d:&Display,owner:&ModemOwner){
  self.show_elf_normal_announcement(d,owner);d.replace_line(1,"ELF COMPLETION WORK");
  let age=|t|self.time_from_us(Some(self.runtime_started),t);let span=|t|self.time_from_us(Some(0),t);
  let tx=owner.elf_transmit_work();let rx=owner.elf_receive_work();
  let time=|a:Option<[u64;4]>,b:Option<[u64;4]>,i:usize|span(a.zip(b).and_then(|(a,b)|(a[i]!=u64::MAX&&b[i]!=u64::MAX).then(||b[i].checked_sub(a[i])).flatten()));
  let calls=|a:Option<[u32;4]>,b:Option<[u32;4]>,i:usize|a.zip(b).and_then(|(a,b)|(a[i]!=u32::MAX&&b[i]!=u32::MAX).then(||b[i].checked_sub(a[i])).flatten()).unwrap_or(u32::MAX);
  d.header_label(5,"POST ELF TX ORD US CMD P LEN QT M0 M1 OP");
  d.wire_row(5,2,&[tx.map_or(u32::MAX,|t|t.count),tx.map_or(u32::MAX,|t|t.omitted),tx.map_or(u32::MAX,|t|t.unparsed),tx.map_or(u32::MAX,|t|t.unknown_samples),tx.map_or(u32::MAX,|t|u32::from(t.overflow)),tx.and_then(|t|t.bytes).map_or(u32::MAX,|v|v as u32),tx.and_then(|t|t.bytes).map_or(u32::MAX,|v|(v>>32)as u32)].map(|v|(v,8)));
  for i in 0..8 {
   let r=tx.and_then(|t|t.records[i]);let h=r.and_then(|r|r.header);let q=h.and_then(|h|h.qrtr);
   let meta=h.and_then(|h|if q.is_some_and(|q|q[0]==6){h.del_client}else{q.map(|q|[q[1],q[2]])});
   let (kind,op)=h.map_or((u32::MAX,u32::MAX),|h|match(h.qmi,h.tftp){(Some(q),None)=>(1,(u32::from(q.1)<<16)|u32::from(q.2)),(None,Some(t))=>(2,t[0]),(None,None)=>(0,u32::MAX),_=>(3,u32::MAX)});
   let v=[r.map_or(u32::MAX,|r|r.ordinal),age(h.and_then(|h|h.at)),h.map_or(u32::MAX,|h|(u32::from(h.channel)<<16)|u32::from(h.command)),h.map_or(u32::MAX,|h|h.parameter),r.map_or(u32::MAX,|r|r.size),q.map_or(u32::MAX,|q|q[0]),meta.map_or(u32::MAX,|m|m[0]),meta.map_or(u32::MAX,|m|m[1]),op];
   d.wire_row(6+i/2,i%2*2,&v.map(|v|(v,8)));
   let mut cost=[u32::MAX;9];for j in 0..4{cost[j]=time(rx.and_then(|w|w.arm_io),r.and_then(|r|r.io),j);cost[4+j]=calls(tx.and_then(|w|w.arm_calls),r.and_then(|r|r.calls),j);}cost[8]=kind;
   d.wire_row(6+i/2,i%2*2+1,&cost.map(|v|(v,8)));
  }
  let last=rx.and_then(|w|w.records.iter().flatten().last());
  d.header_label(15,"RX WORK US ST CUR READ CTRL / CALLS");
  d.wire_row(15,2,&core::array::from_fn::<_,4,_>(|i|(time(rx.and_then(|w|w.arm_io),last.and_then(|r|r.io),i),8)));
  d.wire_row(15,3,&core::array::from_fn::<_,4,_>(|i|(calls(tx.and_then(|w|w.arm_calls),tx.and_then(|w|w.last_rx_calls),i),8)));
  let costs=owner.elf_checked_costs();d.header_label(26,"POST ELF IO US0-7 / CALLS0-7");
  d.wire_row(26,2,&core::array::from_fn::<_,8,_>(|i|(span(costs.and_then(|c|c.time_delta(i))),8)));
  d.wire_row(26,3,&core::array::from_fn::<_,8,_>(|i|(costs.and_then(|c|c.call_delta(i)).unwrap_or(u32::MAX),8)));
 }
}
