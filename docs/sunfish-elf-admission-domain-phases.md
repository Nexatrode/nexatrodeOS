# ELF admission phases

The IMG_0006 boot completed ELF and IPA but recorded no WLAN firmware request and no WLFW server. The normalized table comparison cost fell about 2.5% in that one boot; route cost was essentially unchanged. This is not a statistical performance result. The larger remaining interval was about 2.43 seconds from first ELF receipt to successful reply queueing, outside the existing publication-to-receipt meter.

The default-off `sunfish-elf-admission-domain-phases` leaf retains zero-table groups and adds a separate, bounded measurement of that earlier interval. It binds the exact first ELF request, generation and clock source. Duplicate or foreign requests cannot reset or stop it. Failed queue attempts leave it active; successful admission freezes it. Reset clears it. Faults, mixed or missing clocks, inconsistent coverage, saturation and arithmetic overflow make diagnostic numbers unknown without changing transport results.

Native records each actual checked operation in independent four-category counters even when older timing scopes are disabled. It shares existing validation stage samples when clocks agree, retaining both full validations. The cap is 8,192 operations; saturation stops further diagnostic sampling. No FIFO check, grant advertisement/ACK ordering, QRTR credit, route/table check, memory attribute or fault boundary is relaxed.

The selected **ELF ADMISSION PHASES** panel shows elapsed, checked and remaining time; pre/body/post spans; status/cursor/read/control calls; fault, ASID, route, register, setup and table phases; all eight saved admission gate snapshots with exact owners; and independent old receipt/completion/startup evidence. `FFFFFFFF` means unknown. A valid zero is shown as zero. Older caller bins remain captured but are not displayed on this screen. Both framebuffers and stale-row clearing are tested against an independent glyph oracle.

Required private firmware, storage snapshots, toolchains and sealed evidence live under `.wifi`; only `.cache/sunfish-wifi-build` is disposable. Older releases and source/evidence workspaces are preserved. Preparation performs no device operations. The final release must pass the complete offline suites, named negative controls, selected stack audit, package/capability audit, clean committed byte identity and an independent cache-denied verification before use.

This diagnostic does not establish working WiFi or predict that the next boot will connect.
