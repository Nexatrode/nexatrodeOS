//! Bounded encrypted-sector read-ahead. Authorization and decryption remain in
//! the caller; a hit supplies ciphertext, never an already-authorized payload.
pub const BLOCK_BYTES:usize=4096;
pub const READ_AHEAD_BLOCKS:usize=10;
const WINDOW_BYTES:usize=BLOCK_BYTES*READ_AHEAD_BLOCKS;
pub struct ReadAhead {
    data:[[u8;WINDOW_BYTES];2],
    first:[usize;2],
    count:[usize;2],
    recent:usize,
}
impl ReadAhead {
    pub const fn new()->Self{Self{data:[[0;WINDOW_BYTES];2],first:[0;2],count:[0;2],recent:1}}
    pub fn lookup(&mut self,block:usize,out:&mut[u8;BLOCK_BYTES])->bool{
        for slot in 0..2 {
            if block>=self.first[slot]&&block-self.first[slot]<self.count[slot]{
                let at=(block-self.first[slot])*BLOCK_BYTES;
                out.copy_from_slice(&self.data[slot][at..at+BLOCK_BYTES]);self.recent=slot;return true;
            }
        }false
    }
    pub fn install(&mut self,first:usize,count:usize,mut byte:impl FnMut(usize)->u8)->bool{
        if count==0||count>READ_AHEAD_BLOCKS||first.checked_add(count).is_none(){return false;}
        let slot=1-self.recent;
        for i in 0..count*BLOCK_BYTES{self.data[slot][i]=byte(i);}
        self.first[slot]=first;self.count[slot]=count;self.recent=slot;true
    }
    pub fn clear(&mut self){
        if self.count!=[0;2]{for window in &mut self.data{for byte in window{unsafe{core::ptr::write_volatile(byte,0)}}}}
        self.count=[0;2];self.first=[0;2];self.recent=1;
        core::sync::atomic::compiler_fence(core::sync::atomic::Ordering::SeqCst);
    }
}
#[cfg(test)] mod tests {
    use super::*;
    #[test] fn sequential_photo_reads_keep_header_and_batch_ciphertext(){
        let mut cache=ReadAhead::new();let mut output=[0;BLOCK_BYTES];let mut reads=0;
        for block in 0..342 {for wanted in [0,block]{
            if !cache.lookup(wanted,&mut output){let count=READ_AHEAD_BLOCKS.min(342-wanted);assert!(cache.install(wanted,count,|i|((wanted+i/BLOCK_BYTES)%251) as u8));reads+=1;assert!(cache.lookup(wanted,&mut output));}
            assert!(output.iter().all(|&b|b==(wanted%251) as u8));
        }}assert!(reads<=36,"{reads} reads instead of 684");
    }
    #[test] fn bad_ranges_tail_eviction_and_invalidation(){
        let mut cache=ReadAhead::new();let mut out=[0;BLOCK_BYTES];assert!(!cache.lookup(0,&mut out));
        assert!(cache.install(99,1,|_|17));assert!(cache.lookup(99,&mut out));assert!(!cache.lookup(100,&mut out));
        for (first,count) in [(0,0),(0,11),(usize::MAX,1)]{assert!(!cache.install(first,count,|_|panic!("invalid fill")));}
        assert!(cache.lookup(99,&mut out));cache.clear();assert!(!cache.lookup(99,&mut out));assert!(cache.data.iter().flatten().all(|&b|b==0));
        assert!(cache.install(99,1,|_|28));assert!(cache.lookup(99,&mut out));assert!(out.iter().all(|&b|b==28));
    }
}
