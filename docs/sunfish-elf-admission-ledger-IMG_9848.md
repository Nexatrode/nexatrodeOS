# IMG_9848 — unpublished transaction4, then capacity, then real credit retirement

Settled ELF ADMISSION LEDGER, runtime error0. Private raw photo, readable PNG, exact transcription, checked intervals and command/title association are under `native-elf-admission-ledger-v1/device-result/`. The image remains SHA2569cfeb6689bae7895aa7635e6a899f7bc39d916e2b799c6a487133ee42d6b61f6, built from22786a58. This is not an independent handset image hash. No device command was run by the agent.

All five admission attempts are retained; none omitted. There are three later registry receipts and no omitted receipts. No registry receipt preceded admission (LAST=FFFFFFFF).

| Attempt | Time, hex | Reason | Gates | Transaction3 | Transaction4 |
| --- | --- | --- | --- | --- | --- |
| 1 | 0152EF28 | 1, same-peer eligibility | 19 | flags3b, intent4 | flags28, no intent |
| 2 | 0162E35D | 1, same-peer eligibility | 19 | flags3b, intent4 | flags28, no intent |
| 3 | 016D50A6 | 2, ordinary TX pool full | 01 | flags3b, intent4 | flags3b, intent10 |
| 4 | 01767235 | 2, ordinary TX pool full | 01 | flags3b, intent4 | flags3b, intent10 |
| 5 | 0178FE9A | 0, admitted | 01 | flags3b, intent4 | flags3b, intent10 |

Flags28 means the older transaction4 is unstarted, with no assigned remote buffer; local QRTR condition and reference token are retained. After publication016984AE it has flags3b: started, fully published, buffer assigned, local QRTR condition satisfied, reference token retained, GLINK completion still pending. Aggregate gates19→01 therefore clears unpublished8 and no-remote-slot10. Bit01 remains because both older owners are still present; this is allowed by the existing selected third-ELF admission policy. It is not a remaining universal block.

The slot that frees at017766ED is slot0, real GLINK RX_DONE, opening metadata01370007: published52/52-byte QRTR RESUME_TX credit from1:5000 to0:22, intent0. It is not an EFS reply or a registry reply. The bounded capacity retry enters017886B3 and admits ELF into slot0 at0178FE9A; owner queue0178FEA0 follows6us later. Flags0f and result1 show the retry ran successfully. Neither a new third-reply allowance nor an early retirement of an owned buffer is needed.

| Interval | ms |
| --- | ---: |
| ELF acceptance → receive-pass end | 42.967 |
| Receive end → registry entry | 0.031 |
| Registry entry → selection | 12.295 |
| Acceptance → first admission attempt | 73.699 |
| First → second same-peer rejection | 1045.557 |
| First rejection → transaction4 publication | 1480.070 |
| Transaction4 publication → first full-pool rejection | 248.815 |
| First full-pool rejection → real slot release | 661.072 |
| Slot release → owner queue | 104.371 |
| Acceptance → owner queue | 2568.027 |
| Queue → publication | 111.852 |
| Publication → observed modem read | 6.117 |

The long first interval brackets transaction4 still being unpublished; it is not a measured duration spent inside its writer. Interleaved service, receive and writer work are not enumerated here. The first73.699ms, following1480.070ms until transaction4 publication,248.815ms to first full rejection,661.072ms to free and104.371ms to queue sum to2568.027ms. Displayed standalone phase/duration rows can differ by1us because they convert ticks independently.

Transaction3 published013BD40F, modem-read013BEC23, receipt visible01751611 and processed017FBA98. Its receipt was already visible89.120ms before the second full rejection; processing followed visibility697.479ms later. This resembles IMG_9838's earlier visibility/processing opportunity. It does not permit skipping preceding FIFO bytes or treating visibility as a processed receipt. Transaction3 and4 actual completions occur329.484ms and522.523ms after ELF publication, so ELF did not wait for their GLINK returns. The existing third-reply allowance is demonstrated again.

EFS1 and2 completed00FF2B6C and0103E595, both before close010E949E and before ELF acceptance0151CF45. They cannot be the outstanding owners causing this boot's later full pool. Original final ACK00E1F3AF precedes ELF. ELF publishes017AB38C, modem read017ACB71, receipt visible017EC526, completion0188DF2E. Historical IPA1, PD7fffffff, live37, WLAN RRQ0, WLFW0, ELF complete1.

Compared with IMG_9847, acceptance-to-queue2555.649→2568.027ms and queue-to-publication111.371→111.852ms are nearly unchanged. This diagnostic identifies the intermediate gates; it is not an overall speed or WLAN advancement result.

The next offline work should reuse the existing transaction4 publication, early-service and bounded receive/full-pool replays. The current evidence separates an unpublished predecessor from later real capacity pressure; it does not identify each callback inside the1480ms window. Compare with IMG_9838 and the already implemented receive/capacity handoffs before adding or repeating a probe. No repeat boot of this image or other Pixel command is required to establish these results.
