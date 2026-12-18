# B9 Custom Moonlight 0.5.3 — AC3 low latency (experiment)

## Owner observations
- Original RTX 3070 Ti Sunshine host and clean Ryzen 5/GTX 1660 Ti laptop both reproduce AC3 audio delay. Laptop: nearly 5 s via ARC, around 2–3 s on TV speakers. PCM 2.0 with SMP/SMP: no meaningful delay; subsequent PCM test estimated ~50 ms. These are owner estimates, not calibrated end-to-end measurements. Confirm exactly which 5.1 PCM output reaches the receiver.
- v0.5.1 SMP/SMP with AC3 and 5.1 produces DD 5.1 at the receiver. v0.5.2 NDL PCM6 produced no audio. Offline HTML5 AC3 MP4 was reported in sync. None of these proves the cause of the delay.

## Build
Base commit 0b69700ebad91dab3e95c0de71f63cd04e03934f (v0.5.1); upstream tag v1.6.36 and existing SDK/FFmpeg recipe. No change to Opus speaker mapping, AC3 640 kbit/s 48 kHz frame size or encoding format. Video continues using existing WEBRTC, pauseAtDecodeTime=false, video buffer, HDR and wall-clock nanosecond timestamps.

Separate package ID **com.b9custom.moonlight.lowlatency**, title **B9 AC3 Low Latency**, expected IPK com.b9custom.moonlight.lowlatency_0.5.3_arm.ipk. Pair hosts separately; settings and cache are deliberately isolated with separate paths even if HOME is shared. Keep v0.5.1 installed. No LG system library changes, no automatic TV installation. Close the other app before starting a stream.
SS4S_AudioInfo gains B9-private options; the application and all packaged SS4S modules must be rebuilt together (do not mix with precompiled modules).

## Test sequence
Use the same laptop, scene, resolution, bitrate and receiver settings for each test. Set Video backend and Audio backend to webOS SMP, 5.1 Surround and Dolby Digital AC3. Restart app after backend changes; reconnect stream after toggling AC3 experiments.
1. Defaults: sync ENABLED (Disable SMP audio sync unchecked), buffer Default (32768), sample clock unchecked. Enable AC3 diagnostics. Measure time between a PC sound meter/flash and audible output, and check DD 5.1.
2. Disable SMP audio sync only. Repeat test. If picture or audio is impaired, undo.
3. Restore sync; choose buffer 16384, then 8192; try 4096 only if prior smaller value is stable. Raw SMP values, exact units and behavior are not known. Avoid smaller than one 2560-byte access unit if they are bytes. Listen for glitches/dropout; revert if unstable.
4. Restore defaults; enable AC3 sample-clock timestamps only. This anchors first post-load AC3 access unit on the same nanosecond time base as video, advances 32 ms per attempted complete access unit including rejected feeds, and reanchors forward after a gap >250 ms. Resets on player load; never changes video timestamps or retries stale packets. This is a fixed sample-count experiment, not actual audio presentation timestamps; drift and long-stream behavior need tests.
5. Combine only settings individually shown to improve results. Verify all six channels, DD 5.1 indicator, AV sync, input response, 10 minute stability. Test TV speakers vs ARC/optical if useful. Toggle off AC3 for PCM fallback.
6. Performance overlay with diagnostics enabled shows average local AC3 encode and SS4S audio feed call duration, cumulative accepted/drop counts, updated every ~150 attempted frames. PmLog tagged B9-AC3 includes max times; B9-SMP includes selected payload options and PTS minus wall time. These values do not measure Starfish internal queues, TV output or receiver timing. "OK" only means the backend reported acceptance.

## Validation
Host C sample-clock test validates frame spacing, drop advancement, gap re-anchor and reset. Python patch anchors checked using saved source snapshot normalized to upstream ID/version/title. Low-latency patch reapplied successfully. Actual ARM build and TV behavior must be verified via Actions and owner tests. No release or merge to main.
