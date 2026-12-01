// Child of the boot module: Channels stays private to that module.
#[cfg(all(test,feature="sunfish-elf-between-writers"))]
pub(crate)fn between_queue_cached(a:&mut crate::qcom_glink_fifo::Adapter<crate::Fake>,b:&[u8]){
 let mut bytes=[0;core::MAX_TX_RECORD_BYTES];bytes[..b.len()].copy_from_slice(b);let mut early=[None;8];early[0]=Some(Early{bytes,len:b.len()});a.ring.control=Some(Runtime{channels:Channels::new(),early});
}
