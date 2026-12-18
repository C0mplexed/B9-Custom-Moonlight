# B9 AC3 Pilot v0.1.2

B9 webOS 4.x independent diagnostic, based on HTML5 Adaptive v0.1.1. Owner reports 64 ms AC3 fragments over ARC worked at 288–384 ms after starting at 640 ms, 256 ms stopped/crashed. Foreground audio-only MSE pipeline identified by currentAppId and ADEC. The owner applied ACB setLowDelayMode to the earlier probe and reports tone nearly immediate for 3–8 clicks, after which sound disappeared while media time continued. The cause and physical latency are unmeasured.

This probe uses 64 ms AC3 fragments with a continuous phase-aligned center pilot (312.5 Hz, peak 0.02 FS) and 625 Hz marker (peak 0.12 FS, 128 ms). Automatic pulses every two seconds and pilot are independently switchable. This checks silence gating versus an actual audio-path stoppage. Initial 640 ms buffer is gradually ramped down to selected fixed drift target (default 384 ms). Changing target while playing doesn't restart the source. No history pruning by default; optional previous removal policy can be toggled to test whether eviction contributes to the problem. Test stops after 120 seconds of submitted media or 130 seconds of wall time; retained compressed data is bounded. User can mark audio lost; media time, target, pulse count and last ACB response stored locally.

## Test
1. Close the prior probe; start B9 AC3 Pilot. Lower receiver volume. Defaults: pilot ON, auto pulses ON, history removal OFF, drift 384 ms. Press Start AC3 64 ms.
2. Wait until pilot and pulses are audible. Press ACB Low Delay på. The app attempts the same Luna request the owner used manually, scoped to only its unique foreground media pipeline with ADEC. If app permissions prevent it, use the SSH fallback below (do not hardcode a stale pipeline ID).
3. Listen for 30–60 seconds. If audio stops, mark Ljud borta and see whether turning ACB off restores output. If stable, separately turn pilot off, or separately enable history removal, to isolate cause. Do not change several factors at once. Check ARC DD indicator and audible pulse-to-flash delay. Choose 512 ms if 384 stutters. 
4. If testing ACB again after restarting, target the new pipeline. No firmware, system-library changes or auto-installation. Local app settings unchanged outside probe. Prior apps remain installed independently.

SSH fallback while this probe is playing:
```sh
node -e 'var c=require("child_process"),a="com.b9custom.html5probe.pilot",l=function(s,p){return JSON.parse(c.execFileSync("luna-send",["-n","1","-f","luna://"+s,JSON.stringify(p)],{encoding:"utf8"}))},p=l("com.webos.media/getActivePipelines",{}).filter(function(x){return x.currentAppId===a&&x.is_foreground===true&&x.type==="media"&&x.resource.some(function(r){return r.resource==="ADEC"})});if(p.length!==1)throw Error("ACTIVE="+p.length);console.log(JSON.stringify(l("com.webos.service.acb/setLowDelayMode",{appId:a,pipelineId:p[0].id,lowDelayMode:process.argv[1]==="on",forced:false})))' on
```
Replace final on with off to disable. Calls are opt-in and scoped. Acceptance does not establish that the native audio renderer used the setting.

Build:
```sh
python3 generate.py
node --check app/probe.js
node test_fragments.js
node test_acb.js
node test_pilot.js
node test_buffer.js
python3 package.py
```
Host tests verify MP4 retiming, decoding, pilot and marker energy and safe ACB selection. Native TV behavior and web-app service authorization remain untested.
