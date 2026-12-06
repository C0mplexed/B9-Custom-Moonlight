# B9 Custom Moonlight 0.5.1 — shared SMP AC3 experiment

## Evidence
Owner reports v0.5.0 AC3/NDL sounds much better but receiver reports PCM 2.0. Performance overlay shows AC3 5.1ch (ndl-webos4). Earlier DTS experiment got receiver DTS 3/2.1 but metallic sound and wrong channels. Offline AC3 test plays correctly, in sync, as Dolby Digital. Its generator uses FFmpeg AC3 at 448/640 kbps, 48 kHz, FL FR FC LFE BL BR, in MP4 with H264; the app plays it through HTML video. It does not prove that native raw AC3 passthrough works.

## Changes
Base: v0.5.0 commit fd98fd0eade2994816984786966140dbc8af2a89. Preserve encoder, channel mapping, bitrate, and SMP video parameters (pauseAtDecodeTime=false, WEBRTC, buffering, HDR). Enable existing SMP audio driver on webOS4, advertise it as an explicit audio choice, and require the same SMP module for video and audio. Keep Auto from selecting the new SMP audio capability. When shared SMP has audio, set needAudio=true. The existing Starfish AC3 payload uses codec AC3 and ac3PlusInfo channels=6, frequency=48; existing AudioFeed uses esData=2. No DTS-through-video injection or second media player. NDL is still selectable and uses the same encoder as 0.5.0. Early AC3 packets dropped before the joint pipeline opens are reported as not ready. Existing SMP timestamps are unchanged (monotonic clock relative to player creation); actual AV sync and latency require testing.

## Build and test
Use Build experimental baseline on branch experiment/ac3-smp-v051. Expected IPK com.b9custom.moonlight_0.5.1_arm.ipk. No publication workflow: source packaging needs further review. Keep working 0.5.0 and 0.4.0 packages.
1. Keep video backend SMP. Explicitly select webOS SMP as audio backend (not Auto), restart the app.
2. Select 5.1 Surround and enable Dolby Digital AC3. Start Sunshine stream.
3. Overlay should read AC3 5.1ch (smp-webos4) and video smp-webos4. Receiver should ideally report Dolby Digital 3/2.1, not PCM 2.0. Test correct channels, sync, latency, sustained gameplay.
4. If failure, select webOS NDL audio again and restart; this restores the previous audio path. SMP PCM/stereo mode is not validated.
5. If PCM persists, inspect SMP Load payload and actual audio track/ACB audio info events before modifying anything else.

## Status
Source patch anchors for new SMP changes checked against uploaded 0.4.0 source and reapplied successfully. No verified ARM build or TV test of 0.5.1 yet. No changes to main, previous releases, Homebrew catalog, system libraries or TV.
