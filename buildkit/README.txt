B9 Custom Moonlight 0.1.0 - build kit / experimental baseline

This is not a precompiled IPK. It builds upstream Moonlight TV v1.6.36
(GPL-3.0) with a separate application identity, version and launcher title.
Audio/video engines remain upstream in this first baseline. The separate
b9_acb.py tool allows manual low-delay A/B testing of a matching active
pipeline, without hard-coding IDs or changing system files. It does not
make DTS work; Sunshine transports Opus audio, so a separate real-time
encoding and ARC output path still needs implementation and testing.

Windows: WSL with Ubuntu (x86_64) required. In PowerShell, check wsl -l -v.
If no Linux distribution is installed: wsl --install -d Ubuntu (admin;
Windows may request restart). Extract ZIP, then double-click START-BUILD.cmd
or run wsl bash ./build.sh from the extracted directory in PowerShell.
Ubuntu may request sudo password. It downloads dependencies and the upstream
SDK and builds under ~/b9-custom-moonlight-v0.1.0. No automatic TV install.
If successful, output/ contains the IPK, source patch, source commit and
submodule references, checksum and build log. Keep these for reproducibility.
If unsuccessful, send output/build.log. Scripts have not been tested end to
end against the upstream build server or the TV.

Manual ACB testing (after pairing and starting a stream).
Replace tv.example with your TV's IP address or hostname:
  wsl python3 ./b9_acb.py status --host tv.example
  wsl python3 ./b9_acb.py on --host tv.example
  wsl python3 ./b9_acb.py off --host tv.example
The tool asks SSH for the TV root login if needed. No password is stored.
Use --app com.limelight.webos to test upstream, or --app
com.b9custom.audiotest to test the existing DTS test app. Commands are
opt-in and apply only to one currently playing foreground pipeline.
If no matching managed pipeline exists (e.g. a different backend), the
script deliberately refuses to send any state-changing call. Stop the
stream if any issue occurs. 'Accepted' is not proof of low latency.

Upstream: https://github.com/mariotaku/moonlight-tv/tree/v1.6.36
Build SDK: https://github.com/openlgtv/buildroot-nc4/releases/tag/webos-b17b4cc
Packaging: https://github.com/webosbrew/ares-cli-rs/releases/tag/v0.7.0
No original LG binary files are included or modified.
