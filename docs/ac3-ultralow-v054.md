# B9 Custom Moonlight 0.5.4 — AC3 ultra-low buffer experiment

Base: v0.5.3 commit 2a8b018de77aebe12a6cf8dc94a8e45300eab477. Owner confirmed SMP/SMP Dolby Digital 5.1 and reported lower latency with audio sync disabled and progressively reduced source buffer. At 8192 the estimated delay was 1.5–2 seconds via receiver; at 4096 around 1.5 seconds or less without artifacts. Sample-clock timestamps made no perceptible improvement. TV speakers with optimized settings still took just over one second. These are owner estimates, not calibrated timing measurements. Source-buffer and output changes do not uniquely identify the remaining bottleneck.

## Changes
- New 3072 and 2560 raw source-buffer maximum choices, in addition to the prior choices. At 640 kbit/s an AC3 access unit is exactly 2560 bytes and represents 32 ms (1536 samples at 48 kHz). If the SMP parameter uses byte units, 2560 is a single frame; exact units, boundary behavior and effect on internal downstream buffering are unverified. No truncation or subdivision of AC3 units; no retries of rejected packets. We deliberately avoid smaller values.
- Independent, opt-in LIVE contentsType selector (otherwise WEBRTC), guarded by webOS4 SMP + AC3. This changes shared pipeline transmission mode and may affect video latency/sync. Other video parameters/encoder/PCM paths unchanged.
- Keep existing Disable SMP audio sync and sample-clock/diagnostic switches. No changes to the previously zero prebuffer and queue level values; their native semantics are unknown.
- Separate app ID com.b9custom.moonlight.ultralow, title B9 AC3 Ultra Low, independently isolated config/cache. Defaults replicate v0.5.1; previous apps are unchanged. Expected IPK com.b9custom.moonlight.ultralow_0.5.4_arm.ipk.

## Test
Use same resolution, FPS, receiver, host, and sound test. Close older app before launching. Set both backends SMP, 5.1 Surround and Dolby Digital AC3. Keep Disable SMP audio sync enabled, sample-clock disabled, diagnostics enabled. Reconnect between changes.
1. Baseline: WEBRTC and 4096. Check same latency and DD 5.1 as v0.5.3.
2. WEBRTC/3072, then WEBRTC/2560 if sound is stable. If glitches, drops or silence, restore prior working value. Actual latency as heard takes priority over accepted feed counters.
3. At best stable buffer toggle LIVE. Compare picture response, sound delay, DD 5.1 and sync. If no video or video latency rises noticeably, turn LIVE off.
4. Verify all six channels and stability for ≥10 minutes. Roll back by reopening v0.5.3 if necessary.

See v0.5.3 notes for diagnostics and clock test. Upstream SDK, FFmpeg and provenance recipes retained. No LG firmware changes or automatic installation.
