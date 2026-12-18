# B9 HTML5 Adaptive v0.1.1
Independent webOS experiment. Base: HTML5 Probe v0.1.0; owner verified MSE AC3 with receiver Dolby Digital indicator and 640 ms target (~656 ms media clock; approximately one second heard). Lower targets gave a nearly immediate tone but playback then stopped/crashed. Exact cause and discrete output channel count are not established. H.264+AC3 capability query returned false. Stable Moonlight and old probe remain intact.

Changes: new single-AC3-frame 32 ms fMP4 mode (64 ms original retained), 8 ms pump timer, bounded submitted timeline, history prune only at sufficient forward queue. Auto controller begins at 640 ms, reduces target by 32 ms per second when actual media clock advances, floor initially 256 ms. When the clock does not advance for 350 ms during requested unpaused playback, increase target by 128 ms and raise floor by 32 ms for the observed stall. Continuous stalls can raise to 1280 ms; no claim that this cures native playback errors. Fixed modes remain available. Native stalled/waiting events shown separately from observed media clock interruptions. Small local diagnostic state is retained for post-crash reopening (no network or recording).

Test: close original probe/Moonlight, launch **B9 HTML5 Adaptive**, select **AC3 32 ms**, keep **Buffert: auto**. Wait 15–25 seconds; press Testton several times and note receiver, target, actual clock stalls, perceived delay and whether the app exits. If it breaks, retry 64 ms with auto, or fixed 320/384 ms; note last state if app exits. Actual measured browser media clock and app marker do not measure physical speaker latency. 
Build:
```sh
python3 generate.py
node --check app/probe.js
node test_fragments.js
node test_buffer.js
python3 package.py
```
All media generated; no LG system library changes, firmware changes, automatic installations or native SMP integration. Host tests validate fragments and controller logic, not the B9 browser/ARC.
