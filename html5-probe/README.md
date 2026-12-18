# B9 HTML5 AC3 Probe v0.1.0

Independent webOS web app for the rooted LG OLED65B9SLA / webOS 4.x. Tests MSE, **not** an integrated Moonlight client. No system libraries, service, network permissions, recording, or native TV modification. Close Moonlight before testing. Source files are original; media and icon assets are generated during build.

## Test on TV

1. Install `com.b9custom.html5probe_0.1.0_all.ipk` in webOS Dev Manager. Launch B9 HTML5 AC3 Probe, choose the usual HDMI ARC output (or optical as a separate test). Lower receiver volume.
2. Select **AC3-ljud (audio)**. It appends 64 ms fMP4 fragments at a bounded 320 ms target. The stream is initially silent; wait until media time advances, then press **Testton**. The UI flashes immediately; a 128 ms center marker is injected in the next available fragments. Repeat twice, listening for actual lag and receiver DD 5.1. If stalled, try larger buffer or Resume.
3. If unsuccessful, choose **AC3-ljud (video)** (same audio-only media, different HTML element). Then try **H.264 + AC3** (160 ms independently decodable fragments; the media image is white during the audio marker, allowing A/V sync comparison independent of the immediate UI flash).
4. **AAC stereo (kontroll)** is an MSE control if AC3 fails. The codec-support queries are hints, not proof; generic MP4 MIME is attempted if exact MIME is rejected. Capture a photo of status and capabilities. Errors are explicit. If the receiver only gets PCM, report it too.
5. The displayed media clock and submitted/HTML buffer estimates exclude LG audio/ARC and receiver delay. The button/flash-to-audible-tone interval is the user-observed result; a phone recording of both would support a more accurate measurement. No microphone capture in this app. The 320 ms target is intentionally bounded; a complete fragment may take it up to 64/160 ms beyond the requested threshold. 192/640/1280 ms alternatives are experiments, not guaranteed native buffer lengths.

Audio-only isolated success is a prerequisite, not proof of simultaneous native SMP-video + HTML5-audio support or acceptable ARC routing. If it works, design the next Moonlight integration step. Local file AC3 was previously confirmed by the owner; there is no need to redo that test.

## Build and verification

Dependencies: Python 3, FFmpeg with libx264/ac3/aac, Node.js.
```sh
python3 generate.py
node --check app/probe.js
node test_fragments.js
python3 package.py
```
The generator asserts exact packet durations, PTS, AC3 frame sizes, channel count, moov compatibility and tfdt fields. Node assembles 50 fragments with the same retiming function as the browser and verifies continuous timestamps, decode, silence and audible center tone with FFmpeg. Packaging generates IPK using the same webOS 2.0 format as the previously working B9 audio test app. Browser support, physical receiver DD 5.1 and actual latency are untested on the TV. No automatic installation. Retain all previous Moonlight apps.
