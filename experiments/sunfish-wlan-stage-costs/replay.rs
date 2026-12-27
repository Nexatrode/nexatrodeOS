use receipt::*;
fn main() {
    let head = u32::MAX as u64-19;
    let peer = 0x21;
    let local = 0x5100;
    let ack = [0,4,0,1];
    started(local,peer,&[0,3,0,1],head,0);
    let op = |cat,write| costs::operation(cat,write,&[Some(1),Some(3),Some(6),Some(10)],true);
    costs::poll(Some(||u32::MAX as u64-18),false,false,false);
    op(1,false);
    costs::poll(Some(||u32::MAX as u64-8),true,true,false);
    costs::poll(Some(||u32::MAX as u64-7),false,false,false);
    op(2,false);
    observed(local,peer+1,&ack,ACK_RX,Some(||4));
    observed(local,peer,&ack,ACK_RX,Some(||10));
    observed(local,peer,&ack,ACK_RX,Some(||11));
    op(3,false);
    costs::poll(Some(||21),true,false,false);
    op(0,false);
    observed(local,peer,&ack,ACK_APPLIED,Some(||40));
    costs::poll(Some(||41),false,false,false);
    op(2,false);
    costs::poll(Some(||51),true,false,true);
    op(3,true);
    started(local,peer,&[0,3,0,1],60,0);
    assert_eq!(costs::row(9),[0;6]);
    started(local,peer,&[0,3,0,2],80,0);
    assert_eq!(rates(),[1,100,30,30,40,100]);
    assert_eq!(costs::row(0),[30,2,4,8,6,1]);
    assert_eq!(costs::row(1),[0,3,3,0,0,2]);
    assert_eq!(costs::row(2),[2,1,0,28,12,6]);
    assert_eq!(costs::row(3),[30,2,4,8,6,0]);
    assert_eq!(costs::row(4),[3,0,0,0,3,1]);
    assert_eq!(costs::row(5),[0,0,0,11,6,3]);
    assert_eq!(costs::row(6),[40,2,4,8,6,0]);
    assert_eq!(costs::row(7),[0,0,3,3,0,1]);
    assert_eq!(costs::row(8),[1,0,1,10,6,3]);
    assert_eq!(costs::row(9),[1,0,0,0,0,0]);
    costs::operation(2,false,&[None;4],true);
    costs::operation(1,false,&[Some(4),Some(1),Some(5),Some(8)],true);
    costs::operation(2,false,&[Some(0);4],false);
    started(local,peer,&[0,3,0,4],90,0);
    assert_eq!(costs::row(9),[1,1,3,0,0,0]);
    for n in 4u16..928 {
        let [h,l]=n.to_be_bytes();
        let ack=[0,4,h,l];
        observed(local,peer,&ack,ACK_RX,Some(||120));
        op(0,false);
        observed(local,peer,&ack,ACK_APPLIED,Some(||150));
        let [hi,lo]=(n+1).to_be_bytes();
        started(local,peer,&[0,3,hi,lo],100,0);
    }
    assert_eq!(costs::row(9)[0],1);
    assert_eq!(costs::row(9)[3],924);
    // Model all adjacent intervals in a 924-block stream. No device timing inferred.
    use std::sync::atomic::{AtomicU64,Ordering};
    static NOW: AtomicU64=AtomicU64::new(0);
    fn now()->u64 { NOW.load(Ordering::Relaxed) }
    for n in 1u16..=924 {
        let head=1000+u64::from(n)*200;
        let [h,l]=n.to_be_bytes();
        started(local,peer+1,&[0,3,h,l],head,0);
        op(1,false);
        NOW.store(head+60,Ordering::Relaxed);
        observed(local,peer+1,&[0,4,h,l],ACK_RX,Some(now));
        op(2,false);
        NOW.store(head+150,Ordering::Relaxed);
        observed(local,peer+1,&[0,4,h,l],ACK_APPLIED,Some(now));
        op(3,true);
    }
    assert_eq!(costs::row(9)[0],924);
    assert_eq!(costs::row(0)[0],30+923*60);
    assert_eq!(costs::row(3)[0],30+923*90);
    assert_eq!(costs::row(6)[0],40+923*50);
    for n in [0,3,6] {assert_eq!(costs::row(n)[1],925);}
    println!("924 block accounting passed");
    println!("Passed all stage sums, cross-boundary poll, rollover, duplicate, foreign, skipped, failed and reversed samples");
}
