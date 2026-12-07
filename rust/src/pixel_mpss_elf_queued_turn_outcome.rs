/* ELF_QUEUED_OUTCOME_BEGIN */
//! Existing exact writer and startup outcome views; no new observation or policy.
use super::*;
impl RuntimeDomain{
 pub(super) fn show_elf_queued_turn_outcome(&self,d:&Display,owner:&ModemOwner){
  self.show_tx4_elf_writer(d,owner);d.replace_line(1,"ELF QUEUED TURN OUTCOME");
  let age=|t|self.time_from_us(Some(self.runtime_started),t);
  let row=|n,label,v:&[u32]|{d.header_label(n,label);let mut f=[(0,8);6];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.header_row(n,true,&f[..v.len()]);};
  let s=owner.service_registry_trace();let x=s.elf_exchange;let c=x.and_then(|x|x.host_credit);let post=x.and_then(|x|x.first_tftp_request);let ipa=owner.linux_ipa_report();
  let flags=ipa.and_then(|r|r.protocol.map(|p|u32::from(p.modem_ready)|(u32::from(p.qmi_uc_ready)<<1)|(u32::from(p.indication_requested)<<2)|(u32::from(p.indication_sent)<<3)|(u32::from(r.protocol_complete)<<4)|(u32::from(r.failed)<<5)|(u32::from(r.pending_record)<<6)|(u32::from(r.record_queued)<<7)|(u32::from(r.held_response)<<8)|(u32::from(p.initial_boot)<<9)));
  row(4,"BODY HOST IPA PENDING RESP POST",&[x.map_or(u32::MAX,|x|u32::from(x.qmi_matches_reference)),c.map_or(u32::MAX,|c|u32::from(c.requested)|(u32::from(c.remote_intent.is_some())<<1)|(u32::from(c.completed)<<2)),flags.unwrap_or(u32::MAX),ipa.and_then(|r|r.pending_message_id).map_or(u32::MAX,u32::from),ipa.map_or(u32::MAX,|r|r.responses_accepted),post.map_or(u32::MAX,|p|match p.path_kind{"SERVER CHECK"=>1,"MCFG TMP"=>2,"OTA FIREWALL RULESET"=>3,"MODEM EFS"=>4,"WLANMDSP MBN"=>5,"OTHER PATH"=>6,_=>7})]);
  d.wire_row(4,3,&[(post.map_or(u32::MAX,|p|u32::from(p.opcode)),8),(post.map_or(u32::MAX,|p|p.source_port),8),(post.map_or(u32::MAX,|p|p.body_bytes),8)]);
  let f=owner.elf_reply_fifo();let b=f.and_then(|f|f.fifo.completion);
  row(26,"ORIG_ACK ELF_READ VIS CORE OWNER AHEAD",&[age(owner.original_tftp_write_trace().and_then(|w|w.ack.done_at)),age(f.and_then(|f|f.fifo.peer_tail_at)),age(b.and_then(|b|b.first_visible)),age(f.and_then(|f|f.core_done_at)),age(s.elf.and_then(|e|e.done)),b.and_then(|b|b.bytes_ahead).unwrap_or(u32::MAX)]);
 }
}
/* ELF_QUEUED_OUTCOME_END */
