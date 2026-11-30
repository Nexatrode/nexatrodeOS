# IMG_9868: denial converted on a genuine free return

Settled ELF DENIED RETURN PATH, error0. Associated through preceding manual command/title with main3306bbfb and imageSHA256c3d1b91bf6abf117de091466651c454a7e54ac6fdfa82d2f66fbca22accd5ec1; handset hash not independently measured. Raw photo, original PNG/crops, transcription and arithmetic are private under native-elf-denied-return-path-v1/device-result/. All112delivered top-level artifacts remain unchanged; original manifest is preserved.

## This boot's grant succeeded

One successful return is retained; no return omissions, overflow or revocations. Its writer-pass start is01258431, ordinal3. It returns wire buffer45 while a108-byte(6Chex) request is pending. There are zero Free physical receive slots and zero Available announcement-eligible slots before the return; next internal ID46 is usable. These are receive buffers, distinct from the ordinary transmit-record pool.

Before flags43 mean done-pending40, retry-full-intent1 and negative ACK2. This is Control state6, with no announcement-reuse, first-WRQ-exception or wire-reuse bit. After the committed return the physical slot is Free0, flags03. The actual fresh-slot conversion branch2 runs: final flags04mean positive ACK and no retry, fresh backing46 replaces unknown backing, reused backing remains unavailable, and the slot becomes Advertising1. Aggregate promotions are0none/0reused/1fresh. Thus this return safely supplies fresh backing; it does not stay denied through that return. One ACK is recorded sent by the publication summary, but its individual time and the backing advertisement time are not rendered.

The trace froze at ELF publication. Its zero revocations applies to that admitted/unpublished scope, not every grant in the boot. This different schedule does not retrospectively explain IMG_9867's ten returns. Runtime reserve-used1/exact-match1/finished1 show that this boot used the existing bounded ELF record, unlike9867's ordinary allocation.

## Waiting moved to other phases

| Phase | Runtime us hex |
|---|---|
|ELF receive / queue|010916EA / 0122F43B|
|ELF publication / Owner completion|0127C760 / 013C374A|
|Observed modem consumption|0127DF69|
|Receipt last absent / first visible|012CEC87 / 012D370A|
|Normal Core completion|013BEEF5|

Receive→queue1695.057ms(separate display1695.056), queued316.197ms, publication→Owner1339.370ms, total3350.624ms. IMG_9867 had73.642ms/1051.364ms/1914.949ms/3039.955ms. The queued interval is735.167ms shorter, but total acceptance→completion is310.669ms longer. This observation-only build demonstrates no overall performance improvement. Its five timed writer passes consume185.276ms, maximum gap50.670ms. The panel does not render their actual individual callback records; do not reconstruct their full packet order from the aggregate counts or the return's ordinal.

Modem consumption is observed6.153ms after publication. Receipt appears350.113ms after that consumption sample, then normal Core accepts it964.587ms after visibility; Owner follows18.517ms later. FIFO arm0127C755 has unread0 and remote intent6. Eleven RX records have no producer omissions. The128bytes ahead of completion are not identified here. The first retained DEL_CLIENT is node0/port47,72bytes, ordinal3, sample012D73A7(15.517ms after the completion first became visible). Do not assume it and seven returns are the prefix without the complete journal for this boot.

Post-publication outer costs: status190411us/102calls, cursor190598us/102, reads78401us/42, controls505154us/227; sum964564us/473calls. Six control details are0/20736/20565/16811/426414/20626us and0/11/11/9/185/11calls. Independent detail rounding sums505152us versus displayed505154. Barriers/paired checked observations dominate this control bucket; those numbers are not bare-fence latency or packet counts. Twelve committed TX records have four omitted headers. The later IO scope does not measure the1.695-second prequeue wait.

IPA1/currentflags1F/reg1/driver1/commits4/responses1/no pending message;37live services, PD7FFFFFFF, ELF complete1. **WLAN RRQ0/WLFW0**: correct grant conversion and ELF completion did not establish WLAN startup in this boot.

## Next offline decision

IMG_9861/9862 already show a similar reserve-used/long-prequeue/short-writer pattern, and9862 identifies an unpublished transaction4 via its admission ledger. That historical condition cannot be assigned to9868, whose ledger and TX4 publication are hidden. The existing producer already stores admission, writer, denial and accepted-RX evidence. Reuse these together in one settled startup-chain view, preserving counts and independent omission scopes, rather than adding another isolated grant counter or assuming identical schedules. No timing/check/credit/retirement policy change is justified by this photo alone.
