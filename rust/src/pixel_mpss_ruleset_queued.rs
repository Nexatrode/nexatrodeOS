//! Keep all admission/selection phases and add the exact one-shot group result.
use super::*;
impl RuntimeDomain{
 pub(super) fn show_ruleset_queued(&self,d:&Display,owner:&ModemOwner){
  self.show_ruleset_schedule(d,owner);d.replace_line(1,"RULESET QUEUED WRITER");
  let row=|n,label,v:&[u32]|{d.header_label(n,label);let mut f=[(0,8);6];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.header_row(n,true,&f[..v.len()]);};
  let e=owner.startup_prerequisites();let first=e.reads[0];let seq=first.and_then(|r|r.record_sequence());let t=owner.ruleset_control_trace();
  row(2,"ERROR RULE N RECEIPTS R1 PEER SEQ LO HI",&[self.error,e.total[0],u32::from(t.done_mask),first.map_or(u32::MAX,|r|r.peer.port),seq.map_or(u32::MAX,|v|v as u32),seq.map_or(u32::MAX,|v|(v>>32)as u32)]);
  let query=self.wlan_query.snapshot(owner);row(26,"PD WLAN WLFW UNPARSED RULE OMIT",&[query[1],owner.tftp_wire_counts()[2],query[7],t.unparsed,e.omitted[0]]);
  let group=|n|owner.ruleset_queued_turn_trace(n).map_or([0,0,0],|q|{
   let mut commands=0;for(i,c)in q.writer.commands.iter().enumerate(){commands|=u32::from((*c).min(255))<<(8*i);}
   [q.flags,commands,q.writer.writes.min(255)|(q.writer.rx_veto.min(255)<<8)|(q.writer.blocked.min(255)<<16)|(q.writer.stop.min(255)<<24)]});
  let a=group(0);let b=group(1);row(28,"GROUP R2 FLAGS CMDS RESULT R3",&[a[0],a[1],a[2],b[0],b[1],b[2]]);
 }
}
