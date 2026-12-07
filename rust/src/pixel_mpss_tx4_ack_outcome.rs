/* TX4_ACK_OUTCOME_BEGIN */
//! Exact existing ACK follow-up and independent retained control journal.
use super::*;
impl RuntimeDomain{
 pub(super) fn show_tx4_ack_outcome(&self,d:&Display,owner:&ModemOwner){
  for n in 2..=28{d.replace_line(n,"");}/* TX4_POST_BURST_GATES_BEGIN */
/* TX4_CREDIT_PREDECESSORS_BEGIN */
#[cfg(feature="sunfish-tx4-credit-predecessors")]
/* TX4_ORDINARY_CREDIT_BEGIN */
#[cfg(feature="sunfish-tx4-ordinary-credit-turn")]
 d.replace_line(1,"TX4 ORDINARY CREDIT TURN");
#[cfg(not(feature="sunfish-tx4-ordinary-credit-turn"))]
/* TX4_ORDINARY_CREDIT_END */
 d.replace_line(1,"TX4 CREDIT PREDECESSORS");
#[cfg(not(feature="sunfish-tx4-credit-predecessors"))]
/* TX4_CREDIT_PREDECESSORS_END */
#[cfg(feature="sunfish-tx4-post-burst-gates")]
 d.replace_line(1,"TX4 POST BURST GATES");
#[cfg(not(feature="sunfish-tx4-post-burst-gates"))]{
/* TX4_POST_BURST_GATES_END */
/* TX4_VETO_FALLBACK_BEGIN */
/* TX4_RETURN_BURST_BEGIN */
#[cfg(feature="sunfish-tx4-return-burst")]
  d.replace_line(1,"TX4 RETURN BURST");
#[cfg(not(feature="sunfish-tx4-return-burst"))]
/* TX4_RETURN_BURST_END */
#[cfg(feature="sunfish-tx4-veto-fallback")]
  d.replace_line(1,"TX4 VETO FALLBACK");
  #[cfg(not(feature="sunfish-tx4-veto-fallback"))]
/* TX4_VETO_FALLBACK_END */
d.replace_line(1,"TX4 ACK FOLLOWUP OUTCOME");/* TX4_POST_BURST_GATES_BEGIN */
}
/* TX4_POST_BURST_GATES_END */

  let age=|t|self.time_from_us(Some(self.runtime_started),t);let delta=|a,b|self.time_from_us(a,b);
  let row=|n,label,v:&[u32]|{d.header_label(n,label);let mut f=[(0,8);6];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.header_row(n,true,&f[..v.len()]);};
  let wire=|n,lane,v:&[u32]|{let mut f=[(0,8);12];for(i,v)in v.iter().enumerate(){f[i]=(*v,8);}d.wire_row(n,lane,&f[..v.len()]);};
  let s=owner.service_registry_trace();let e=s.elf;let t=s.txn4;let history=owner.registry_window_trace();let pair=history.target.filter(|p|p.older_transaction==3&&p.newer_transaction==4&&p.peer.node==0&&p.peer.port==9&&p.publication.is_none_or(|v|v.transaction==4));let p=pair.and_then(|p|p.publication);let a=pair.map(|p|p.ack_followup);let conv=pair.and_then(|p|p.conversion.first);let w=owner.elf_window_trace();
  row(2,"ERROR PAIR STATE ACK_START FIN RESULT",&[self.error,u32::from(pair.is_some()),pair.map_or(u32::MAX,|p|if p.publication_frozen{2}else{1}),a.map_or(u32::MAX,|a|u32::from(a.started)),a.map_or(u32::MAX,|a|u32::from(a.finished)),a.map_or(u32::MAX,|a|u32::from(a.result))]);
  row(3,"TX4 Q PUB DONE ELF RX Q PUB",&[age(t.and_then(|t|t.queued)),age(t.and_then(|t|t.published)),age(t.and_then(|t|t.done)),age(e.and_then(|e|e.received)),age(e.and_then(|e|e.queued)),age(e.and_then(|e|e.published))]);
  row(4,"TX4_QP ELF_RXQ ELF_QP DONE TRIES OMIT",&[delta(t.and_then(|t|t.queued),t.and_then(|t|t.published)),delta(e.and_then(|e|e.received),e.and_then(|e|e.queued)),delta(e.and_then(|e|e.queued),e.and_then(|e|e.published)),age(e.and_then(|e|e.done)),w.map_or(u32::MAX,|w|w.attempts),w.map_or(u32::MAX,|w|w.ledger_omitted)]);
/* TX4_POST_BURST_GATES_BEGIN */
  #[cfg(feature="sunfish-tx4-post-burst-gates")]{
   let f=pair.and(owner.registry_control_work()).filter(|w|w.peer.node==0&&w.peer.port==9).map(|w|&w.post_burst);
/* TX4_CREDIT_PREDECESSORS_BEGIN */
   #[cfg(feature="sunfish-tx4-credit-predecessors")]{
/* TX4_ORDINARY_CREDIT_BEGIN */
#[cfg(feature="sunfish-tx4-ordinary-credit-turn")]{let c=pair.map(|p|p.ordinary_credit);row(5,"EARLY CREDIT ARM N RESULT SLOT REMOTE",&[c.map_or(u32::MAX,|c|u32::from(c.armed)),c.map_or(u32::MAX,|c|c.attempts),c.map_or(u32::MAX,|c|u32::from(c.result)),c.map_or(u32::MAX,|c|c.slot),c.map_or(u32::MAX,|c|c.remote)]);wire(5,3,&[c.map_or(u32::MAX,|c|c.source),c.map_or(u32::MAX,|c|c.destination)]);}
#[cfg(not(feature="sunfish-tx4-ordinary-credit-turn"))]{
/* TX4_ORDINARY_CREDIT_END */
    d.header_label(5,"CREDIT SOURCE_NODE DEST_NODE PACK16_16");let nodes=::core::array::from_fn::<u32,8,_>(|i|f.and_then(|f|f.records[i]).and_then(|r|r.state).and_then(|s|s.credit).and_then(|c|if c.source.node<=0xffff&&c.destination.node<=0xffff{Some((c.source.node<<16)|c.destination.node)}else{None}).unwrap_or(u32::MAX));wire(5,2,&nodes);
/* TX4_ORDINARY_CREDIT_BEGIN */
#[cfg(not(feature="sunfish-tx4-ordinary-credit-turn"))]{}
}
/* TX4_ORDINARY_CREDIT_END */
   }
   #[cfg(not(feature="sunfish-tx4-credit-predecessors"))]{
/* TX4_CREDIT_PREDECESSORS_END */
   d.header_label(5,"POST PATHS 0_NORMAL 1_EMPTY_RX 2_PLUS_FOLLOWUP");let paths=::core::array::from_fn::<u32,8,_>(|i|f.and_then(|f|f.records[i]).map_or(u32::MAX,|r|if r.guarded{1}else{r.followup.map_or(0,|p|2+u32::from(p))}));wire(5,2,&paths);
/* TX4_CREDIT_PREDECESSORS_BEGIN */
   }
/* TX4_CREDIT_PREDECESSORS_END */
  }
  #[cfg(not(feature="sunfish-tx4-post-burst-gates"))]
/* TX4_POST_BURST_GATES_END */
  row(5,"ACK WORK_BEFORE AFTER CMD PARAM PUB_BEFORE AFTER",&[a.and_then(|a|a.work_before).unwrap_or(u32::MAX),a.and_then(|a|a.work_after).unwrap_or(u32::MAX),a.filter(|a|a.started&&a.finished).and_then(|a|a.command).map_or(u32::MAX,u32::from),a.filter(|a|a.started&&a.finished&&a.command.is_some()).map_or(u32::MAX,|a|a.parameter),a.and_then(|a|a.published_before).map_or(u32::MAX,u32::from),a.and_then(|a|a.published_after).map_or(u32::MAX,u32::from)]);
  row(6,"RX_VETO FRESH_BYTES EARLY PAIR_OLD NEW PORT",&[a.filter(|a|a.started&&a.finished&&a.result!=6).map_or(u32::MAX,|a|u32::from(a.rx_veto)),a.and_then(|a|a.fresh_rx).map_or(u32::MAX,|v|v.0),a.and_then(|a|a.fresh_rx).map_or(u32::MAX,|v|v.1),pair.map_or(u32::MAX,|p|u32::from(p.older_transaction)),pair.map_or(u32::MAX,|p|u32::from(p.newer_transaction)),pair.map_or(u32::MAX,|p|p.peer.port)]);
/* TX4_VETO_FALLBACK_BEGIN */
  #[cfg(not(feature="sunfish-tx4-veto-fallback"))]{
/* TX4_VETO_FALLBACK_END */
  row(7,"FIRST_CONV ARM AD ACK BACKING REQUEST EXIT",&[age(conv.and_then(|c|c.armed_at)),age(conv.and_then(|c|c.advertised_at)),age(conv.and_then(|c|c.ack_at)),conv.map_or(u32::MAX,|c|c.intent),conv.map_or(u32::MAX,|c|c.request_intent),conv.and_then(|c|c.exit).map_or(u32::MAX,|v|u32::from(v.0))]);
  d.header_label(8,"PAIR PRIORITY GATES0_7");wire(8,2,&p.map_or([u32::MAX;8],|p|p.turn_gates));d.header_label(9,"PAIR GRANT GATES0_5 / 6_B");let g=p.map_or([u32::MAX;12],|p|p.grant_gates);wire(9,2,&g[..6]);wire(9,3,&g[6..]);
  row(10,"PAIR CALLS MASK TXN BYTES ACK_SENT BLOCK",&[p.map_or(u32::MAX,|p|p.calls),p.map_or(u32::MAX,|p|p.mask),p.map_or(u32::MAX,|p|u32::from(p.transaction)),p.map_or(u32::MAX,|p|u32::from(p.bytes)),p.map_or(u32::MAX,|p|p.ack.sent),p.map_or(u32::MAX,|p|p.ack.blocked)]);
/* TX4_VETO_FALLBACK_BEGIN */
  }
  #[cfg(feature="sunfish-tx4-veto-fallback")]{
/* TX4_POST_BURST_GATES_BEGIN */
  #[cfg(not(feature="sunfish-tx4-post-burst-gates"))]{
/* TX4_POST_BURST_GATES_END */
   let f=pair.and(owner.registry_control_work()).filter(|w|w.peer.node==0&&w.peer.port==9).map(|w|&w.fallback);
   row(7,"FALLBACK CALLS OMIT ACTIVE FIN PAIR_CALLS MASK",&[f.map_or(u32::MAX,|f|f.calls),f.map_or(u32::MAX,|f|f.omitted),f.map_or(u32::MAX,|f|u32::from(f.active)),f.map_or(u32::MAX,|f|u32::from(f.finished)),p.map_or(u32::MAX,|p|p.calls),p.map_or(u32::MAX,|p|p.mask)]);
   d.header_label(8,"US BEFORE AFTER RGGP CMD PARAM RX EARLY");
   d.header_label(10,"FALLBACK TAIL");
   for(i,(n,lane))in[(8,2),(8,3),(9,0),(9,1),(9,2),(9,3),(10,2),(10,3)].into_iter().enumerate(){
    let x=f.and_then(|f|f.records[i]);let h=x.and_then(|x|x.header);
    let flags=x.map_or(u32::MAX,|x|(u32::from(x.result)<<24)|(u32::from(x.priority.unwrap_or(255))<<16)|(u32::from(x.grant.unwrap_or(255))<<8)|(u32::from(x.published_before.unwrap_or(false)))|(u32::from(x.published_after.unwrap_or(false))<<1)|(u32::from(x.published_before.is_some())<<4)|(u32::from(x.published_after.is_some())<<5));
    wire(n,lane,&[age(h.and_then(|h|h.at)),x.and_then(|x|x.before).unwrap_or(u32::MAX),x.and_then(|x|x.after).unwrap_or(u32::MAX),flags,h.map_or(u32::MAX,|h|u32::from(h.command)),h.map_or(u32::MAX,|h|h.parameter),x.and_then(|x|x.rx).map_or(u32::MAX,|r|r.0),x.and_then(|x|x.rx).map_or(u32::MAX,|r|r.1)]);
   }
/* TX4_POST_BURST_GATES_BEGIN */
  }
/* TX4_POST_BURST_GATES_END */
  }
/* TX4_VETO_FALLBACK_END */
/* TX4_POST_BURST_GATES_BEGIN */
  #[cfg(feature="sunfish-tx4-post-burst-gates")]{
   let f=pair.and(owner.registry_control_work()).filter(|w|w.peer.node==0&&w.peer.port==9).map(|w|&w.post_burst);
   row(7,"POST CALLS OMIT ACTIVE FIN PAIR_CALLS MASK",&[f.map_or(u32::MAX,|f|f.calls),f.map_or(u32::MAX,|f|f.omitted),f.map_or(u32::MAX,|f|u32::from(f.active)),f.map_or(u32::MAX,|f|u32::from(f.finished)),p.map_or(u32::MAX,|p|p.calls),p.map_or(u32::MAX,|p|p.mask)]);
/* TX4_CREDIT_PREDECESSORS_BEGIN */
   #[cfg(feature="sunfish-tx4-credit-predecessors")]{d.header_label(8,"US FROM STATE CREDIT SRC DST REMOTE LEN SENT WIRE");d.header_label(10,"CREDIT PREDECESSOR TAIL");}
   #[cfg(not(feature="sunfish-tx4-credit-predecessors"))]{
/* TX4_CREDIT_PREDECESSORS_END */
   d.header_label(8,"US FROM STATE BACK REQ FIT GATES CMD PARAM RX");d.header_label(10,"POST BURST TAIL");/* TX4_CREDIT_PREDECESSORS_BEGIN */
   }
/* TX4_CREDIT_PREDECESSORS_END */

   for(i,(n,lane))in[(8,2),(8,3),(9,0),(9,1),(9,2),(9,3),(10,2),(10,3)].into_iter().enumerate(){
    let r=f.and_then(|f|f.records[i]);let state=r.and_then(|r|r.state);let h=r.and_then(|r|r.header);
    let flags=r.zip(state).map_or(u32::MAX,|(r,s)|s.flags|(u32::from(r.guarded)<<17)|(u32::from(r.rx.is_some_and(|r|r.1!=0))<<21)|(u32::from(r.published_after.is_some())<<22)|(u32::from(r.published_after.unwrap_or(false))<<23)|(u32::from(r.result)<<24));
    let gates=r.map_or(u32::MAX,|r|(u32::from(r.priority.unwrap_or(255))<<8)|u32::from(r.grant.unwrap_or(255)));
/* TX4_CREDIT_PREDECESSORS_BEGIN */
    #[cfg(feature="sunfish-tx4-credit-predecessors")]{
     let c=state.and_then(|s|s.credit);let credit=c.and_then(|c|if c.slot<=0xffff&&c.ready_count<=0xffff{Some((c.ready_count<<16)|c.slot)}else{None}).unwrap_or(u32::MAX);
     let wire_kind=h.and_then(|h|r.and_then(|r|r.wire_qrtr).filter(|q|q[0]<=0xffff).map(|q|(u32::from(h.command)<<16)|q[0])).unwrap_or(u32::MAX);
     let v=[age(h.and_then(|h|h.at)),r.and_then(|r|r.before).unwrap_or(u32::MAX),flags,credit,c.map_or(u32::MAX,|c|c.source.port),c.map_or(u32::MAX,|c|c.destination.port),c.map_or(u32::MAX,|c|c.remote),c.filter(|c|c.len<=0xffff).map_or(0xffff,|c|c.len),c.filter(|c|c.sent<=0xffff).map_or(0xffff,|c|c.sent),wire_kind];let mut fields=v.map(|v|(v,8));fields[7].1=4;fields[8].1=4;d.wire_row(n,lane,&fields);
    }
    #[cfg(not(feature="sunfish-tx4-credit-predecessors"))]{
/* TX4_CREDIT_PREDECESSORS_END */
    let v=[age(h.and_then(|h|h.at)),r.and_then(|r|r.before).unwrap_or(u32::MAX),flags,state.and_then(|s|s.backing).unwrap_or(u32::MAX),state.map_or(u32::MAX,|s|s.requested),state.and_then(|s|s.fitting).unwrap_or(u32::MAX),gates,h.map_or(u32::MAX,|h|u32::from(h.command)),h.map_or(u32::MAX,|h|h.parameter),r.and_then(|r|r.rx).map_or(u32::MAX,|r|r.0)];let mut fields=v.map(|v|(v,8));fields[6].1=4;fields[7].1=4;d.wire_row(n,lane,&fields);
/* TX4_CREDIT_PREDECESSORS_BEGIN */
    }
/* TX4_CREDIT_PREDECESSORS_END */
   }
  }
/* TX4_POST_BURST_GATES_END */
  let work=pair.and(owner.registry_control_work()).filter(|w|w.peer.node==0&&w.peer.port==9);
  row(11,"WORK START END FIN RX TX RETAINED",&[age(work.and_then(|w|w.start)),age(work.and_then(|w|w.end)),work.map_or(u32::MAX,|w|u32::from(w.finished)),work.map_or(u32::MAX,|w|w.rx),work.map_or(u32::MAX,|w|w.tx),work.map_or(u32::MAX,|w|w.headers.iter().flatten().count()as u32)]);
  row(12,"WORK OMIT BAD NOCLK OTHER ACK_DONE ADS",&[work.map_or(u32::MAX,|w|w.omitted),work.map_or(u32::MAX,|w|w.unparsed),work.map_or(u32::MAX,|w|w.unknown_times),work.map_or(u32::MAX,|w|w.other_commands),p.map_or(u32::MAX,|p|p.ack.done_ahead),p.map_or(u32::MAX,|p|p.ack.ads_ahead)]);
/* TX4_RETURN_BURST_BEGIN */
  #[cfg(feature="sunfish-tx4-return-burst")]{
   let b=pair.map(|p|p.return_burst);d.header_label(13,"BURST RETURN N COMMIT RESULTS PUB RX");
   wire(13,2,&[b.map_or(u32::MAX,|b|b.returned),b.map_or(u32::MAX,|b|u32::from(b.attempts)),b.map_or(u32::MAX,|b|u32::from(b.commits)),b.map_or(u32::MAX,|b|b.results),b.and_then(|b|b.published).map_or(u32::MAX,u32::from),b.and_then(|b|b.rx).map_or(u32::MAX,|r|r.0)]);
   wire(13,3,&[b.map_or(u32::MAX,|b|(u32::from(b.started)<<16)|u32::from(b.finished)),b.and_then(|b|b.before).unwrap_or(u32::MAX),b.and_then(|b|b.after).unwrap_or(u32::MAX),b.map_or(u32::MAX,|b|u32::from(b.end_reason)),b.and_then(|b|b.rx).map_or(u32::MAX,|r|r.1),b.map_or(u32::MAX,|_|4)]);
  }
  #[cfg(not(feature="sunfish-tx4-return-burst"))]{
/* TX4_RETURN_BURST_END */
  let pre=pair.map(|p|p.prearm);row(13,"PREARM FIRST OWN_RETURN N FLAGS ELF_PEER_WAITS",&[age(pre.and_then(|p|p.first_pass_at)),age(pre.and_then(|p|p.own_done_at)),pre.map_or(u32::MAX,|p|p.passes),pre.and_then(|p|p.first_flags).unwrap_or(u32::MAX),e.map_or(u32::MAX,|e|e.waits_by_reason[1])]);/* TX4_RETURN_BURST_BEGIN */
  }
/* TX4_RETURN_BURST_END */

  d.header_label(14,"US D CMD_CH PARAM BYTES QT SRC DST TXN_MSG QMI_FLAG");
  for i in 0..40{let h=work.and_then(|w|w.headers[i]);let q=h.and_then(|h|h.qrtr);let meta=q.and_then(|q|if q[0]==6{h.and_then(|h|h.del_client)}else{Some([q[1],q[2]])});let values=[age(h.and_then(|h|h.at)),h.map_or(u32::MAX,|h|u32::from(h.tx)),h.map_or(u32::MAX,|h|(u32::from(h.channel)<<16)|u32::from(h.command)),h.map_or(u32::MAX,|h|h.parameter),h.map_or(u32::MAX,|h|u32::from(h.bytes)),q.map_or(u32::MAX,|q|q[0]),meta.map_or(u32::MAX,|m|m[0]),meta.map_or(u32::MAX,|m|m[1]),h.and_then(|h|h.qmi).map_or(u32::MAX,|q|(u32::from(q.1)<<16)|u32::from(q.2)),h.and_then(|h|h.qmi).map_or(u32::MAX,|q|u32::from(q.0))];let mut fields=values.map(|v|(v,8));fields[1].1=1;d.wire_row(15+i/4,i%4,&fields);}
  let blocker=e.and_then(|e|e.blocker);row(25,"ELF BLOCKER TX FLAGS WAIT TURN PUB DONE",&[blocker.map_or(u32::MAX,|b|u32::from(b.transaction)),blocker.map_or(u32::MAX,|b|u32::from(b.flags_at_wait)),age(blocker.and_then(|b|b.wait)),age(blocker.and_then(|b|b.first_turn)),age(blocker.and_then(|b|b.published)),age(blocker.and_then(|b|b.done))]);
  let f=owner.elf_reply_fifo();let b=f.and_then(|f|f.fifo.completion);row(26,"ELF READ ABS VIS AHEAD CORE OWNER",&[age(f.and_then(|f|f.fifo.peer_tail_at)),age(b.and_then(|b|b.last_absent)),age(b.and_then(|b|b.first_visible)),b.and_then(|b|b.bytes_ahead).unwrap_or(u32::MAX),age(f.and_then(|f|f.core_done_at)),age(e.and_then(|e|e.done))]);
  let q=self.wlan_query.snapshot(owner);let live=(0..64).filter(|i|owner.remote_server(*i).is_some()).count()as u32;row(27,"IPA PD WLAN WLFW LIVE ELF_DONE",&[u32::from(self.ipa_complete_seen),q[1],owner.tftp_wire_counts()[2],q[7],live,s.elf_exchange.map_or(u32::MAX,|e|u32::from(e.completed))]);
  row(28,"US P_READ READ_VIS VIS_CORE CORE_OWNER",&[delta(e.and_then(|e|e.published),f.and_then(|f|f.fifo.peer_tail_at)),delta(f.and_then(|f|f.fifo.peer_tail_at),b.and_then(|b|b.first_visible)),delta(b.and_then(|b|b.first_visible),f.and_then(|f|f.core_done_at)),delta(f.and_then(|f|f.core_done_at),e.and_then(|e|e.done))]);
 }
}
/* TX4_ACK_OUTCOME_END */
