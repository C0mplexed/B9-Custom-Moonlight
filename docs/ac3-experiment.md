# B9 Custom Moonlight 0.5.0 — experimental AC3
Base: exact release v0.4.0, including its SMP pause-off change. No edits to video, HDR or SS4S modules. This is a build candidate, not an installed or validated release.

## Build
Use the existing **Build experimental baseline** workflow with branch `experiment/ac3-v050`, or run `bash buildkit/build.sh` in x86_64 Linux/WSL. The recipe uses an isolated 0.5.0 workspace and builds FFmpeg 7.1.3 from a pinned commit with only the fixed-point AC3 encoder. The FFmpeg source and license are captured in build artifacts. Do not use the Homebrew publication workflow until the source collection path and FFmpeg corresponding-source packaging have been reviewed.

## Test on B9
1. Keep the 0.4.0 IPK. Install 0.5.0 only after a successful CI build.
2. First test stereo with AC3 disabled. Keep the existing video backend (e.g. SMP) and 1440p120/HDR settings.
3. Set audio backend to webOS NDL if not already selected, restart the app when requested, choose 5.1 Surround, enable Dolby Digital AC3, and connect to Sunshine.
4. Verify the receiver identifies Dolby Digital, not PCM or DTS. Test each discrete speaker, LFE, lip sync, sustained gameplay, audio dropouts and CPU load.
5. Disable AC3 and reconnect if there is any failure. No runtime codec switching, no queue growth, no automatic publication or TV installation.

## Design
NDL webOS4 already implements NDL_DIRECTAUDIO_SRC_TYPE_AC3 and the existing low-delay settings (16/48); SMP audio is disabled for webOS4 upstream. This experiment uses NDL audio, not the old DTS-through-video injection. Standard Sunshine negotiation avoids the legacy custom surround mapping; Moonlight common expects FL FR FC LFE BL BR. Actual channel placement must be verified with a channel test. FFmpeg buffers 1536 samples/channel (32 ms), encodes one 2560-byte 640 kbps AC3 frame and directly feeds it to NDL. Rejected frames are dropped instead of retried. NDL's internal buffering and audio/video synchronization remain hardware-dependent; no latency guarantee. Encoder initialization or native open failure requires reconnect with AC3 disabled. No changes to LG system libraries.

## Status
Code candidate only; ARM build and actual TV/receiver behavior are not yet verified. No changes to main, existing release, Homebrew catalog or the TV.
