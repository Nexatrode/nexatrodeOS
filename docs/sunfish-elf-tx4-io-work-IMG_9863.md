# IMG_9863: ELF TX4 IO Work

Settled panel associated by its title and the preceding manual command with source `3d1c69e450968d5f76af45a6f79ee0f28cf58769`, private profile `native-elf-tx4-io-work-v1`, image SHA256 `460c6df7fa1bc00cdfcea1a99adfb7c3b3979b112e7171817753d0e520461141`. The handset's image hash was not independently measured. Raw photo, full-resolution crops, transcription and arithmetic are under that profile's `device-result/`. All113 delivered top-level artifacts rehash unchanged; the original manifest remains immutable.

Runtime error0; overflow0. ELF completed. Historical IPA1 and live IPA flags0x1F; registration1, driver1, committed publications4, accepted responses1, no pending message. Live services0x25=37; PD state0x7FFFFFFF; WLAN RRQ0; WLFW servers0. This establishes no new WLAN startup milestone.

## Transaction4 already published before ELF arrived

| Phase | Runtime microseconds, hex |
|---|---|
|TX4 receive|0142AC37|
|TX4 queue|0145FC40|
|TX4 publication|01489E60|
|TX4 completion|0175FBC3|
|Control-work start/end|0145FC39 / 01489E54|

TX4 receive-to-queue217.097ms, queue-to-publication172.576ms. Its publication preceded ELF receive by282.653ms. Thus transaction4 cannot have been an unpublished predecessor blocking this boot's ELF after arrival, unlike IMG_9862. It remained a GLINK owner until its genuine return; publication and retirement are distinct.

The complete short TX4 window has1RX,2TX,3stored headers and zero producer/display omissions:

| Existing observer time | Direction | Command | Parameter | Bytes | Meaning |
|---|---|---|---|---|---|
|0146D7FE|RX|7|34|8|52-byte receive-intent request|
|0147C6D7|TX|6|3C|8|host returns local receive buffer0x3C|
|01489E47|TX|9|10|F0|240-byte registry DATA, QRTR1, source4003→destination9, QMI transaction4/message21|

No advertisement, grant ACK or QRTR credit packet is present in this specific short window. That is not evidence about preceding or subsequent windows. Prearm elapsed117,305us across58outer calls and one pass; arm0147C70D. Header times in this older TX4 capture are existing observer timestamps; the new RX/TX journals below use validated cursor sample START tags.

## ELF's queue-to-publication wait dominates its earlier phase

| Phase | Runtime microseconds, hex |
|---|---|
|Receive|014CEE7D|
|Queue|014E0D40|
|Publication|015FF0F6|
|Observed modem read|016008C6|
|Receipt last absent|016C080B|
|Receipt first visible|016C5105|
|Core completion|01785A0A|
|Owner completion|0178A26B|

Receive-to-queue73.411ms versus1,626.030ms in IMG_9862. Queue-to-publication1,172.406ms versus203.988ms. Publication-to-observed-read6.096ms. Read-to-receipt-visibility804.927ms; visible-to-Core788.741ms; Core-to-Owner18.529ms. Publication-to-Owner1,618.293ms. Total receive-to-Owner2,864.110ms versus3,218.377ms previously, about354.267ms shorter.

These are subtractions of independently converted displayed ages; separately displayed durations can differ by1us. This was an observation-only image, so boot-to-boot variation must not be described as a demonstrated scheduling fix. No queued-writer choice/gate record is rendered here; its1.172-second wait cannot be assigned to a specific blocker from this photo alone.

## Actual receipt prefix: DEL_CLIENT node0, port49

RX count12, omissions0, finished1, total0x190=400bytes. SampleSTART is not decode time.

| Ordinal | SampleSTART | GLINK command | Parameter | Actual bytes | QRTR / deleted client |
|---|---|---|---|---|---|
|1|01611BBA|9|51|128|QRTR DATA1|
|2|01645274|7|6C|8|108-byte intent request|
|3|01668402|9|52|128|QRTR DATA1|
|4|016A5C3D|7|34|8|52-byte intent request|
|5|016C8DDC|9|53|72|QRTR6 DEL_CLIENT, node0/port49|
|6|016E1103|E|0|8|genuine reusable return|
|7|01702344|E|1|8|genuine reusable return|
|8|017235AF|E|2|8|genuine reusable return|
|9|01744824|E|3|8|genuine reusable return|
|A|01759BA6|E|10|8|genuine TX4 return, matching its actual published intent10|
|B|0176EFB1|E|4|8|genuine reusable return|
|C|017842FC|E|5|8|exact ELF return; freezes journal|

The120bytes ahead of ELF are72-byte DEL_CLIENT + six8-byte returns `(0,1,2,3,10,4)`. The two128-byte DATA records and two intent requests had already preceded that visible prefix. This boot has six older returns ahead, versus eight in IMG_9862; do not force identical schedules onto different boots. The displayed DATA metadata does not identify filenames or TFTP opcodes. The port49 close is identified exactly, but this panel does not establish which filename that client requested.

## Fourteen committed writes, not294 packets

TX count0xE=14, omissions6, total0x110=272bytes, bad0, clockless0. First2/latest6 records are retained. Their commands are: receive-intent advertisement, positive grant ACK; then later positive grant ACK, RX_DONE for buffer52, advertisement,72-byte QRTR DATA from local5004→peer23 on remote intent4D, RX_DONE for buffer53, advertisement. The six middle headers are not recoverable from this bounded journal. This is not a full fourteen-packet chronology, and the DATA packet's TFTP opcode is not rendered.

The final CPU-side IO snapshots are:

| Profiler category | Duration us | Calls | Mean us/call |
|---|---|---|---|
|Status|253557|137|1850.8|
|Cursor|253990|137|1853.9|
|FIFO reads, including TX readback|98124|53|1851.4|
|Control/write bucket|648805|294|2206.8|
|Total|1254476|621|2020.1|

The source maps the last category to RX-length reporting, TX writes, TX-head stores, RX-tail stores, barriers/paired observations and notifications (`sunfish_mpss_linux_transport_native.rs`, Io implementation). It is therefore wrong to interpret294 as packet writes, or648.805ms as exclusively writing packet payloads. The read category also includes TX readback. These are outer operation elapsed scopes including validation; they are not exclusive CPU-time or radio airtime measurements.

The captured1.254476seconds of621checked operations accounts for much of the1.618293-second publication-to-Owner interval, with about2ms per operation. There are genuine control writes interleaved with receive processing. The next offline investigation should explain the1.172-second queued writer wait and the repeated checked operations using the saved writer traces and current source. Keep FIFO validation, grant advertisement-before-ACK and QRTR credits intact. No additional Pixel command is required just to analyze this result.
