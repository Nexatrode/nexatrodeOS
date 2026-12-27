//! Committed writes inside the exact ELF receipt window. Diagnostic only.
use super::RegistryWireHeader;
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
pub struct ElfTransmitRecord{pub ordinal:u32,pub size:u32,pub header:Option<RegistryWireHeader>,pub io:Option<[u64;4]>,pub calls:Option<[u32;4]>}
#[derive(Debug,Default)]
pub struct ElfTransmitWork{/* ELF_WINDOW_COVERAGE_BEGIN */
#[cfg(feature="sunfish-elf-window-coverage")]
pub window_calls:[Option<[u32;4]>;2],
/* ELF_ADMISSION_RECEIPT_BEGIN */
#[cfg(feature="sunfish-elf-admission-receipt")]
pub receipt_checks: ReceiptChecks,
/* ELF_ADMISSION_RECEIPT_END */
/* ELF_WINDOW_COVERAGE_END */
pub records:[Option<ElfTransmitRecord>;8],pub count:u32,pub omitted:u32,pub unparsed:u32,pub unknown_samples:u32,pub bytes:Option<u64>,pub overflow:bool,pub arm_calls:Option<[u32;4]>,pub last_rx_calls:Option<[u32;4]>}
impl ElfTransmitWork{
 pub(super) fn record(&mut self,h:Option<RegistryWireHeader>,size:usize,io:Option<[u64;4]>,calls:Option<[u32;4]>){
  self.count=match self.count.checked_add(1){Some(n)=>n,None=>{self.overflow=true;u32::MAX}};
  self.bytes=self.bytes.and_then(|n|n.checked_add(size as u64));if self.bytes.is_none(){self.overflow=true;}
  if h.is_none(){self.unparsed=self.unparsed.saturating_add(1);}
  if h.and_then(|h|h.at).is_none(){self.unknown_samples=self.unknown_samples.saturating_add(1);}
  let r=Some(ElfTransmitRecord{ordinal:self.count,size:u32::try_from(size).unwrap_or(u32::MAX),header:h,io,calls});
  if let Some(slot)=self.records.iter_mut().find(|s|s.is_none()){*slot=r;}else{self.records.copy_within(3..8,2);self.records[7]=r;self.omitted=self.omitted.saturating_add(1);}
 }
}
const _:()={assert!(::core::mem::size_of::<ElfTransmitWork>()<=2048);};
/* ELF_WINDOW_COVERAGE_BEGIN */
#[cfg(feature="sunfish-elf-window-coverage")]
impl ElfTransmitWork{
 fn delta(a:Option<[u32;4]>,b:Option<[u32;4]>)->Option<[u32;4]>{let(a,b)=a.zip(b)?;let mut out=[0;4];for i in 0..4{if a[i]==u32::MAX||b[i]==u32::MAX{return None;}out[i]=b[i].checked_sub(a[i])?;}Some(out)}
 /// Existing always-on counters, sampled at publication and exact RX_DONE only.
 pub fn window_call_delta(&self)->Option<[u32;4]>{Self::delta(self.window_calls[0],self.window_calls[1])}
 /// Diagnostic gap only. Never used to repair or manufacture coverage.
 pub fn unprofiled_call_delta(&self)->Option<[u32;4]>{Self::delta(Some(Self::delta(self.arm_calls,self.last_rx_calls)?),Some(self.window_call_delta()?))}
}
/* ELF_ADMISSION_RECEIPT_BEGIN */
#[cfg(feature="sunfish-elf-admission-receipt")]
#[derive(Debug,Default)]
pub struct ReceiptChecks {
    pub groups: u32,
    pub failures: u32,
    pub missing_groups: u32,
    pub first_missing: Option<[u32; 2]>,
    pub last_missing: Option<[u32; 2]>,
    pub missing: [u32; 4],
    pub invalid: bool,
}

#[cfg(feature="sunfish-elf-admission-receipt")]
impl ReceiptChecks {
    pub fn record(&mut self, site: [u32; 2], failed: bool, gap: Option<[u32; 4]>) {
        self.groups = self.groups.saturating_add(1);
        self.failures = self.failures.saturating_add(u32::from(failed));
        self.invalid |= self.groups == u32::MAX;
        let Some(gap) = gap else {
            self.invalid = true;
            return;
        };
        if gap != [0; 4] {
            self.missing_groups = self.missing_groups.saturating_add(1);
            self.first_missing.get_or_insert(site);
            self.last_missing = Some(site);
            for (sum, count) in self.missing.iter_mut().zip(gap) {
                *sum = sum.saturating_add(count);
                self.invalid |= *sum == u32::MAX;
            }
        }
    }
}

#[cfg(feature="sunfish-elf-admission-receipt")]
impl ElfTransmitWork {
    pub(super) fn record_receipt_check(
        &mut self, site: [u32; 2], failed: bool,
        all: [Option<[u32; 4]>; 2], profile: [Option<[u32; 4]>; 2],
    ) {
        let gap = Self::delta(Self::delta(profile[0], profile[1]), Self::delta(all[0], all[1]));
        self.receipt_checks.record(site, failed, gap);
    }
}
/* ELF_ADMISSION_RECEIPT_END */
/* ELF_WINDOW_COVERAGE_END */
