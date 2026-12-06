# B9 0.5.2 PCM6 diagnostic (alternative to AC3 branches)

Base: release v0.4.0 (a64db424ed48b9fa1585d880b4322a831ed687e4), not the experimental shared SMP pipeline. No FFmpeg, no AC3 encoder, no changes to SMP video or LG system libraries. NDL webOS4 previously advertises only 2 channels when PCM/Opus are requested; this experiment advertises 6 and logs actual native open result. Uses standard Sunshine surround negotiation for NDL, as in v0.5.0. Does not claim to enable Dolby Digital Live or a native Dolby encoder. It only tests whether native PCM6 is accepted and how LG routes it. A native open result of zero does not prove correct channels or ARC passthrough.

## Test
Build manual baseline workflow on experiment/ndl-pcm6-v052. Expected com.b9custom.moonlight_0.5.2_arm.ipk. Keep working v0.4.0/v0.5.0 IPKs. Select SMP video, NDL audio, 5.1 surround, and Sunshine Steam Streaming Speakers. No AC3 checkbox in this version. Set TV Digital Sound Out to Auto first, then compare Pass Through. Start at low receiver volume; stop if garbled. Overlay should show PCM 5.1ch (ndl-webos4). Record receiver format, six independent channel positions, sync and startup. If native audio open fails or receiver is stereo, return to stereo or reinstall working IPK. Ordinary ARC cannot transmit 5.1 LPCM, so output must be encoded by TV to obtain DD over ARC; eARC differs. No proof that NDL can engage LG's encoder. No publication or installation done.

## Status
Unbuilt source experiment. The upstream NDL API's actual six-channel PCM capability and LG encoder accessibility remain unverified.
