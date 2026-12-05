# Development baseline — 2026-12-05

## Owner-reported observations
- Rooted LG B9, reported webOS 4.10.0. Custom app ID com.b9custom.moonlight.
- Windows Sunshine host: Ryzen 5 5600X, 64 GB RAM, RTX 3070 Ti. USB Ethernet on TV measured ~252 Mbit/s.
- 1440p120 reported excellent. 4K120 HEVC Main10 via SMP-webOS4 starts responsive then decode latency grows continuously. Opening Steam alone reproduces it. Reducing requested bitrate to 20 Mbit/s delays onset but does not prevent it.
- Screenshot: incoming ~120.04 FPS, network ~1 ms, network loss 0%, host processing 6.34 ms, decode latency ~1626 ms. These counters do not directly measure photons on the panel.
- Manual ACB setLowDelayMode gave an immediately noticeable responsiveness improvement, not fully reflected in decode statistics.
- Offline AC3 test reportedly sounded clear and used correct speakers over ARC; DTS test produced metallic/wrong-channel audio. PCM test also did not provide desired output. Do not infer native SMP AC3 real-time success from file playback.
- Installed SS4S modules include ss4s-smp-webos4.so, ss4s-smp-webos3.so, ss4s-smp-webos.so, ss4s-ndl-webos4.so, ss4s-ndl-webos5.so, ss4s-ndl-esplayer.so, ss4s-lgnc.so, ss4s-alsa.so, ss4s-pulse.so, ss4s-sdl.so.
- The SMP modules contain pauseAtDecodeTime, ptsToDecode, ac3PlusInfo, srcBufferLevelAudio, srcBufferLevelVideo. SS4S_PAUSE_AT_DECODE_TIME was not found by the owner's strings search.

## Video experiment (first)
1. Resolve exact upstream v1.6.36 and SS4S revisions; inspect how SMP payload is constructed. Keep a baseline build and checksum.
2. Test pauseAtDecodeTime=false as one isolated change, preserving timestamps, HDR and all other settings. The parameter exists in the installed library; behavior is unverified.
3. Compare 4K120 on same Steam scene, plus 1440p120 and 4K60 controls. Track time-to-ramp, incoming/presented FPS, decode latency, dropped frames, A/V sync and visible responsiveness. Keep bitrate fixed during each comparison.
4. Only then change buffer thresholds with verified units and semantics. Never drop arbitrary compressed HEVC reference frames. Consider keyframe-aware recovery only after measurement.
5. Apply ACB Low Delay to the matching active pipeline, with safe lifecycle handling and opt-in until verified.
6. 75/90/100 FPS are possible experiments, not guaranteed panel modes or supported decoder rates.

## Audio experiment
Sunshine transports Opus; target path is Opus 5.1 -> PCM -> explicit speaker mapping -> real-time AC3 48 kHz, initially 640 or 448 kbit/s -> validated native playback path -> HDMI ARC.
- Inspect Opus decoder's actual mapping and FFmpeg channel layout; do not assume decoded order matches AC3's internal order.
- Use bounded sample FIFO: AC3 frames contain 1536 samples/channel (32 ms at 48 kHz); timestamp by sample count and handle underruns, backpressure, teardown and A/V sync.
- Offline generator uses FL FR FC LFE BL BR; playback sequence FL FC FR BR BL LFE. The 0.1.0 source uses HTML video and MP4, not native live AC3.
- Verify that native SMP can accept AC3 or an alternative native path before promising ARC output. Account for receiver/TV audio settings.
- Verify actual channels, format, latency and long-term stability. Retain stereo fallback.

## Build and rollback
Original buildkit changes app ID, version and launcher title only. Its ACB script is manual; no real-time AC3 or SMP modification is implemented. Full locally modified checkout and original IPK are not present in this repository. Preserve WSL checkout and installed working IPK before changes. Avoid overwriting a working app with an untested build. Keep all LG system libraries unchanged.
