# TX4 post-burst gates

IMG9979 confirms that the four-attempt return burst ran. It committed local43's return and one intent advertisement after the ordinary local3E return. Attempt three returned Idle with136cachedRXbytes and no early queued events. The next accepted record was a TFTP write from0:48 to1:5000 on local49; a positive grant ACK followed through another checked writer. The sample does not independently identify the physical FIFO packet or advertised backing ID. TX4 still waited about2547ms; ELF admission about2424ms. IPA/ELF completed, WLAN requests/WLFW servers remained0. Three ordinary outcomes and seven header identities were omitted and remain unknown.

This profile adds observation, with the previous bounded policy unchanged. It brackets both common checked-writer paths after that exact burst's nonempty-RX Idle. Normal writers, guarded writers and explicit OACK followups are included. A pure Core getter validates the first3→4 pair's opaque request identity and reads simultaneous pre-entry software state. Existing actual selector-counter deltas and newly committed headers are captured independently. Pre-entry state may change during normal Core maintenance; it is not a substitute for the actual selector result.

An exact successful publication freezes the capture at the existing work-completion point, including publication outside a bracket and a receipt before the next writer; it never invents a callback or header.

There are no added hardware or clock reads, writer opportunities, reservations, latch resets or selector changes. FIFO checks, grant order, credits, errors/quarantine and completion ownership remain. CPU bookkeeping can affect timing; no speedup or WiFi readiness is claimed. Feature-off restores source412df582 exactly.

Panel **TX4 POST BURST GATES** keeps the parent timings, original ACK scope, burst row13, forty-header journal and ELF/WLAN outcomes. Row7 shows calls/omissions/active/finished for the new eight-position first4/latest4 capture. Original ordinary-only records are replaced by these all-path records. Row5 gives corresponding paths:0 normal,1 fresh-empty guarded,2+the source-bound `OackFollowup` enum discriminant for an explicit followup. Missing paths areFFFFFFFF.

Small record columns are: committed-header age, work ordinal FROM, STATE, BACK, REQ, FIT, GATES, CMD, PARAM, RX. GATES and CMD use four hex digits; all others eight. Internal end ordinals remain available in the sealed capture. A header is shown only for exactly one parsed committed TX increment with no intervening RX/unparsed increment. Idle/error/ambiguous/missing header times remain unknown. Header age is not callback start or duration.

STATE bits0target present;1unsent;2own return complete;3raw fitting/assigned remote;4route/flow readiness;5unsent flow predecessor;6ready QRTR credit;7pending positive grant ACK;8pending negative ACK;9reserved unadvertised backing;10ACK yield;11registry turn used;12protected ready TFTP;13protected original WRQ;14old credit loan spent;15old grant loan spent;16return-burst budget spent;17guarded path. Bits18/19/20 tag BACK as reserved/reusable/last-grant respectively. Last-grant data does not prove a live ACK obligation. REQ is the last validated grant request size. FIT is a raw fitting/assigned remote ID, independently of readiness and final selection. Bit21 means cached early RX events are present. Bits22/23 are publication-after-known/value. The high byte is result:0interrupted,1Idle,2AwaitingIntent,3Blocked,4Blocked with committed notification,5Session commit,6error. FFFFFFFF is unavailable, not an empty queue. RX is the cached byte count; an early-event bit means zero bytes still does not mean empty work.

GATES packs actual ordinary-priority and borrowed-grant counter deltas as PP/GG. FF means unavailable/no unique delta. These retain the existing source meanings: priority0used,1protectedTFTP,2pendingACK,3ownreturn,4no candidate,5other candidate,6no priority,7selected. Grant0noACK,1denied,2no unadvertised backing,3no yield/conversion/ready handoff,4used registry turn,5TFTP,6WRQ,7ownreturn,8old grant spent,9other candidate,10not selected,11selected. Earlier failed conditions do not establish later ones. A Session commit can be an ACK, credit or another reply; only exact publication state identifies TX4.

Tests cover both paths, real TFTP priority, explicit followup, generation/opaque foreign scope, clockless getters/headers, exact joins/overflow, errors/unwind, retention/freeze and real receipts through idle. Enabled/disabled actual checked streams include the group-yield window and a TFTP arrival, with complete wire and IO comparison. Physical tests pin all columns/high fields/unknowns and both framebuffers. Native selected-stack and exact codegen, SDK reproduction, actual eight Normal-NC mappings,304capability negatives and strict current package/source/review evidence must pass before delivery. Both final consumers require the exact declared artifact/source inventories, current profile/panel and the authenticated original review freeze plus current complete source coverage. Stack analysis excludes TLS/indirect/unlisted paths.

After verified delivery, manually temporarily boot from cold fastboot:

```sh
"$HOME/Library/Android/sdk/platform-tools/fastboot" -s 02281FQC200058 boot \
  "/Volumes/untitled/sel4-personal-os/.cache/sunfish-native-wifi/private/native-tx4-post-burst-gates-v1/fastboot.img"
```

Send the settled TX4 POST BURST GATES panel. All prior images/workspaces remain preserved; preparation performs no device actions.
