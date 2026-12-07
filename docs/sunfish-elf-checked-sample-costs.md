# ELF checked sample costs

IMG9992 confirms that full service profiling works: the early receive records now accumulate costs. The outer router/service/gap totals are526.174/907.135/0.042ms. The four recorded I/O categories total1412.420ms within a1433.353ms publication-to-completion interval. IPA and ELF complete, but WLAN and WLFW remain zero; MCFG is still next. Single-boot timings and enabled profiling intervals are not an isolated speed benchmark or exclusive CPU time.

There is no established safe check removal. Existing notes already cover status/cursor fault ordering, barrier-observation pairs, retained table expectations, Normal-NC bursts, metadata word access and unchanged peer bookkeeping. The earlier caller-cost view could not time the early service interval. Its zero costs must not be reused as evidence that this work was free.

The new **ELF CHECKED SAMPLE COSTS** view reuses the existing32-site first-ELF sample dictionary under the inherited full service coverage. It adds no collector, clock reads, validation change or runtime turn relative to the full-service parent. It draws directly, avoiding parent-panel overdraw. Different rendering/compiler layout can still perturb timing.

Rows6–13 show FILE_ID, LINE, attempts, observed errors, status/cursor/control calls, measured microseconds and flags for all32 retained sites. Row5 shows attempts/errors/bin count/OTHER attempts/pending index/invalid/overflow, plus existing final coarse calls and service counters. Row14 preserves explicit OTHER costs; row15 shows coarse I/O and TX completeness. Existing exact receipt bounds, all24 retained RX headers, detail costs, grant/normal-return state and live outcomes remain below. TX headers are replaced, and TX omissions remain visible.

Sample costs cover status, cursor and the sample's control operations. They exclude READ and other operations, overlap the coarse totals, and must not be added to those totals again. A pending entry has unknown duration and flag0x100. Missing, saturated, regressed or zero-clock costs stay unknown; known zero remains zero. Observed errors and unfinished measurements remain distinct. First32 sites are retained, with all further/unknown sites accumulated in OTHER.

The image includes a current `caller-source-map.json`: FNV1a32 over UTF-8 basename, actual compiled caller line, source hashes and explicit collision lists. A file ID is not authentication; retain all colliding candidates and unknown IDs. This lets the next panel be matched to the checked sample call sites without another collector.

The next observation should identify where repeated validation samples occur and their measured cost. It does not establish firmware startup, WiFi scanning or an association with an access point. All FIFO, grant, credit, ownership and fault boundaries remain unchanged.
