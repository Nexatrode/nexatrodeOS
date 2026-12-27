//! Elide only a proven no-op host-owned metadata refresh. No cursor cache.
use super::*;
use crate::qcom_qmi_router::Address;
const N:usize=core::TFTP_OWNER_PEER_SLOTS;
type Snapshot=[(Option<Address>,u8);N];
struct Matches<'a>{peers:&'a[Option<Address>;N],firmware:&'a[Option<Address>;N],previous:&'a Snapshot,p:usize,f:usize}
impl Matches<'_>{
 fn add(&mut self,peer:Address,kind:u8,firmware:bool)->bool{
  if self.peers.get(self.p)!=Some(&Some(peer))||self.previous.get(self.p)!=Some(&(Some(peer),kind)){return false;}
  self.p+=1;
  if firmware{if self.firmware.get(self.f)!=Some(&Some(peer)){return false;}self.f+=1;}
  true
 }
 fn complete(&self)->bool{
  self.peers[self.p..].iter().all(Option::is_none)&&self.previous[self.p..].iter().all(|v|*v==(None,0))&&self.firmware[self.f..].iter().all(Option::is_none)
 }
}
impl<I:Io> Adapter<I>{
 fn peer_snapshot_same(&self,held:&[Option<TftpHandle>],retained:&[(Option<Address>,u8,bool);N],previous:&Snapshot)->Result<bool,Error>{
  let Some((peers,firmware))=self.session.peer_metadata_view()else{return Ok(false)};
  let mut m=Matches{peers,firmware,previous,p:0,f:0};
  for handle in held.iter().flatten(){
   let(route,packet)=self.session.tftp_datagram(handle)?;
   #[cfg(all(feature="sunfish-registry-grant-headers",feature="sunfish-ipa-independent-server-runtime",feature="sunfish-wlan-elf-oack-queue-trace",feature="sunfish-wlan-registry-ack-trace",feature="sunfish-glink-intent-request-experiment",feature="sunfish-tftp-oack-prime-rx",feature="sunfish-tx3-own-return-turn",feature="sunfish-elf-own-return-turn",feature="sunfish-registry-converted-grant-turn",feature="sunfish-glink-tftp-control-fairness-experiment"))]
   let fw_rrq=crate::qcom_tftp::decode_firmware_read_request(packet).is_ok();
   #[cfg(not(all(feature="sunfish-registry-grant-headers",feature="sunfish-ipa-independent-server-runtime",feature="sunfish-wlan-elf-oack-queue-trace",feature="sunfish-wlan-registry-ack-trace",feature="sunfish-glink-intent-request-experiment",feature="sunfish-tftp-oack-prime-rx",feature="sunfish-tx3-own-return-turn",feature="sunfish-elf-own-return-turn",feature="sunfish-registry-converted-grant-turn",feature="sunfish-glink-tftp-control-fairness-experiment")))]
   let fw_rrq=crate::qcom_tftp::decode_read_request(packet).is_ok();
   let is_firmware=(route.source.port==crate::qcom_tftp_server_check::SERVICE_PORT&&fw_rrq)||(0x5100..=0x51ff).contains(&route.source.port);
   if !m.add(route.destination,1,is_firmware){return Ok(false);}
  }
  for &(peer,kind,firmware) in retained{if let Some(peer)=peer{if !m.add(peer,kind,firmware){return Ok(false);}}}
  Ok(m.complete())
 }
 /// None means no bookkeeping mutation and no fresh metadata gate. It conveys
 /// no authority for a following physical operation, which keeps its own checks.
 pub(crate) fn refresh_tftp_peer_snapshot_if_changed(&mut self,g:u64,held:&[Option<TftpHandle>],retained:&[(Option<Address>,u8,bool);N],previous:&Snapshot)->Result<Option<Snapshot>,Error>{
  self.check(g)?;
  self.peer_snapshot_count(0);
  match self.peer_snapshot_same(held,retained,previous){
   Ok(true)=>{self.peer_snapshot_count(1);Ok(None)},
   result=>{self.peer_snapshot_count(if result.is_err(){3}else{2});self.refresh_tftp_peer_snapshot(g,held,retained).map(Some)}
  }
 }
 fn peer_snapshot_count(&mut self,index:usize){
  if let Some(w)=self.ring.elf_reply.as_mut().filter(|w|!w.window.trace.finished){w.sample_costs.record_peer_snapshot(index);}
 }
}
