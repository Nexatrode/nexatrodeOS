//! Bounded host-owned request selection; no validation survives this call.
use super::*;
impl<I:Io> Adapter<I>{
 pub(crate) fn select_ready_tftp_request(&mut self,generation:u64,held:&[Option<TftpHandle>;core::MAX_REQUESTS],busy:&[Option<crate::qcom_qmi_router::Address>;core::MAX_REQUESTS])->Result<Option<TftpHandle>,Error>{
  self.gate(generation)?;
  for handle in held.iter().flatten(){let(route,_)=self.session.tftp_datagram(handle)?;if !busy.iter().flatten().any(|peer|*peer==route.destination){return Ok(Some(*handle));}}
  Ok(None)
 }
}
