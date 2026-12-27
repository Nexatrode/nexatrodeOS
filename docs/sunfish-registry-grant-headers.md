# IMG_0121 and the pending registry grant

IMG_0121 is the manual boot associated with the sealed ELF WAIT AND STARTUP image. The panel title matches the requested image; no handset-side hash was measured. Original photo, conversion, OCR and crops are retained under .superpowers/sdd/2026-12-14-registry-grant-headers/device-IMG0121 and copied into the next release. Ambiguous small digest journal numbers are not used to infer a different server error code. Current source's missing-file reply is ERROR1,19bytes; the captured primary MCFG reply also explicitly reports opcode5/number1/19bytes.

ELF received0x00E4BB4E, queued0x00F6FEEF, published0x00F8CA60 and completed0x00F948C0. The1196961us admission wait overlaps transaction4's1106763us queue-to-publication wait. Transaction4's frozen priority counters are0,0,23,0,0,0,1,1. In qcom_glink_qmi::observe_registry_turn_gates, index2 means intent_request_ack.is_some(), after the earlier used-turn/TFTP tests. It includes both positive and negative pending grant acknowledgements. It is not an RX-FIFO gate, not a duration, and not proof of a fresh converted grant. The converted-grant entry is absent; its four MAX fields cannot be treated as a completed or missing ordinary grant. The first selected writer committed GLINK RX_DONE6, parameter0x46. Later choices and the pending grant's request/advertisement/ACK order were displaced by the previous view.

Transaction3 published0x00CFFEE8, peer tail crossed0x00D913A1, its exact RX_DONE was first observed at0x00F03FA3 with96bytes ahead, and Core accepted it at0x00F4101F. These observation sites distinguish transport consumption, FIFO visibility and host retirement; none proves modem application acceptance. The first failed ELF snapshot retains transaction3 flags0x3b/intent3 and unpublished transaction4 flags0x28/no intent. The admitted snapshot has transaction4 flags0x3b/intent0x10. The bounded existing admission rule already allows that published predecessor without prematurely retiring its GLINK ownership.

The selected MCFG request arrived0x010373B0, ERROR1 published0x01057801, completion0x01066031, close0x01077899. It completed normally before close; no client DATA/ACK/ERROR was captured for that failed open. The file was absent at dispatch and later became a one-byte RAM file after a separate write. Its request options wereblksize7680,timeoutms1000,wsize10,tsize0; ERROR replies have no negotiated options. This does not support creating a file in advance. The saved successful Linux journal requests WLAN before its first absent MCFG read. The saved locator topology remains a lookup response, not a domain launch command. Exact successful Linux ELF payload and private modem launch prerequisites remain unobserved. IPA and ELF completed; WLAN requests and WLFW servers remain zero.

## Next image

Default-off sunfish-registry-grant-headers inherits sunfish-elf-wait-startup. Only three production files change: Cargo feature, existing selected-view dispatch, and an appended read-only renderer in pixel_mpss_elf_publication_receipt.rs. Tagged inverses bind every Rust input to the sealed immediate parent. Runtime, FIFO validation, grant scheduling, QRTR credits, server replies and capture hooks are unchanged. No extra MMIO, clock sample, service turn or journal is added. Rendering costs CPU and is not a performance change.

REGISTRY GRANT HEADERS projects the already retained transaction4 queue-to-publication window on the recovered storage path. Earlier boots had control-header screens, but their different scheduling and storage path do not substitute for this boot's pending-ACK interval. The existing capture keeps its first16/latest24 headers, counts omissions, and ends at exact transaction4 publication. Full retained headers and the narrower grant-eligibility counters must be read together before proposing an earlier writer turn. If entries were omitted, their order/contents remain unknown.

-2: error, exact3-to4 peer0:9 pair guard, work peer, start/end; last lane finished/omitted/unparsed/clockless/other-command counts.
-3: ELF receive/queue/publication/Owner completion.
-4: exact predecessor3 queue/publication/peer-tail/first-visible/Core receipt/bytes ahead.
-5: guarded4 receive/queue/publication/Owner receipt/publication calls/mask.
-6: eight priority counters for4 then3, lanes2/3.
-7: all12 grant eligibility counters, first6 thenlast6. Gate meanings are the ordered predicates in observe_registry_grant_eligibility, not simultaneous independent failures.
-8: pending-ACK sent/blocked/done-ahead/advertisements-ahead/maxage and first writer timestamp. Last lane passes/firstflags/firstgate/choice timestamp/command/parameter/result.
-9: accepted RX, committed TX, retained headers, omitted/unparsed/clockless.
-10: header legend.
-11–20: all40 fixed retained slots, four per row. Columns: sample time, TX direction, GLINK command, channel, parameter, record bytes, QRTR kind/source/destination, tag/A/B. Command7's parameter is requested receive size; command8 parameter is the grant ACK value. Metadata tagA=TFTP opcode-number/category-length, D=DEL_CLIENT node/port,0/2/4=QMI flags/transaction/message, F=unclassified. Empty slots retain MAX sentinels at each displayed field width; narrow fields therefore show F,FF orFFFF. Fields are projected from accepted RX/committed TX, not new wire samples. Holes do not shift neighboring records. Sample timestamps are not exact wire emission times.
-21: RX counts forcommands6,7,8,9,5,4; last lane TX counts for the same commands. These include evicted records.
-22: all four exact ELF admission receipts, sequence/time/transaction/remoteintent/ownersremaining/matchedfailure/target/omitted.
-23: captured MCFG receive/publication/completion/close/opcode/number; last lane peer/localport/replybytes/file-before/sequence-low/high.
-24: original MCFG request options thenreply options atlanes2/3.
-25: first failed thenadmitted ELF snapshot atlanes2/3: time/sequence/reason/count/gates/two packedowners andintents.
-26: original write peer/WRQ/DATA/finalACK publication/completion/close.
-27: IPA/PD/WLAN/WLFW/ELF/hostcredit.
-28: storage TRY/RET/FOLLOW/NREQ and RAMMCFG write/file counts.

Focused regression first fails on the old selected title, then verifies literal independent identities, all40 records and metadata forms, both physical framebuffers, fixed missing slots, absent/wrong peer or transaction, MAX/clockless fields and clearing a dirty viewport. Full source/composed host suites retain checked ordering/fault/backpressure/reuse coverage. Clean target rebuild, byte identity, selected stack/codegen, original Linux C byte comparisons, two packaged capability audits, exact eight NC mappings, independent SDK/loader reproduction and separate cache-denied seal/verify gate release. No Pixel command is issued during preparation.
