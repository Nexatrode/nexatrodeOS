def scope(src,patch):
    native=src/"sunfish_mpss_linux_transport_native.rs"
    cfg='    #[cfg(all(feature="sunfish-wlan-elf-timing",feature="sunfish-elf-admission-domain-phases"))]\n'
    patch(native,'    failed: bool,',cfg+'    wlan_stage_enabled: bool,\n    failed: bool,')
    patch(native,'            failed: false,',cfg+'            wlan_stage_enabled: false,\n            failed: false,')
    old='    pub fn owner_timing_clock(&mut self, clock: fn() -> u64) { self.clock = Some(clock); }'
    patch(native,old,old+'\n'+cfg+'''    pub fn enable_wlan_stage_costs(&mut self) {
        crate::qcom_glink_qmi::wlan_receipt::costs::stop();
        self.wlan_stage_enabled=true;
    }''')
    patch(native,'let wlan_active=crate::','let wlan_active=self.wlan_stage_enabled && crate::')
    old='        opening.with_io(|io| io.owner_timing_clock(counter));'
    patch(src/'pixel_mpss_runtime.rs',old,old+'\n'+cfg+'        opening.with_io(|io| io.enable_wlan_stage_costs());')
    owner=src/'qcom_modem_owner.rs'
    for end in ['false,false,false);','true,\n                matches!(rx,Receive::Idle),matches!(rx,Receive::Pending{..}));']:
        old='crate::qcom_glink_qmi::wlan_receipt::costs::poll(self.rmtfs_event_clock,'+end
        patch(owner,old,'if self.firmware_peers.iter().any(Option::is_some) { '+old+' }')
    for prefix in ['self.firmware_peers = firmware.active_peers().map(|p| p.map(|p|\n                ', 'self.firmware_peers = server.active_peers().map(|p| p.map(|p| ']:
        old=prefix+'crate::qcom_qmi_router::Address { node: p.node, port: p.port }));'
        patch(owner,old,old+'''
        #[cfg(feature="sunfish-wlan-elf-timing")]
        if self.firmware_peers.iter().all(Option::is_none) {crate::qcom_glink_qmi::wlan_receipt::costs::stop();}''')
    test=src.parents[1]/'tests/sunfish_mpss_linux_transport_native_cases.rs'
    old='   io.elf_domain_reset();io.owner_timing_enable(false);let before=C.get();io.observe().unwrap();assert_eq!(C.get(),before);assert!(io.elf_category_costs().is_none());'
    patch(test,old,old+'\n'+cfg+'''   {
       use crate::qcom_glink_qmi::wlan_receipt as wr;
       let head=tick();
       wr::started(0x51fa,0x77,&[0,3,0,23],head,0);
       let before=C.get(); io.observe().unwrap(); assert_eq!(C.get(),before);
       io.enable_wlan_stage_costs();
       let before=C.get(); io.observe().unwrap(); assert_eq!(C.get(),before);
       let prev=wr::costs::row(0);
       wr::started(0x51fa,0x77,&[0,3,0,24],tick(),0);
       let before=C.get(); io.observe().unwrap(); assert_eq!(C.get()-before,4);
       wr::observed(0x51fa,0x77,&[0,4,0,24],wr::ACK_RX,Some(tick));
       io.cursor_snapshot().unwrap();
       wr::observed(0x51fa,0x77,&[0,4,0,24],wr::ACK_APPLIED,Some(tick));
       io.read_rx(0,&mut bytes).unwrap();
       wr::started(0x51fa,0x77,&[0,3,0,25],tick(),0);
       assert_eq!(wr::costs::row(0)[1],prev[1]+1);
       assert_eq!(wr::costs::row(0)[2],prev[2]+1);
       assert_eq!(wr::costs::row(0)[3],prev[3]+1);
       assert_eq!(wr::costs::row(0)[4],prev[4]+1);
       wr::costs::stop();
       let before=C.get(); io.observe().unwrap(); assert_eq!(C.get(),before);
   }''')
