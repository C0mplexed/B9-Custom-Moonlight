# B9 Custom Moonlight

Experimental Moonlight TV client for rooted LG B9 (webOS 4.x). Based on [Moonlight TV v1.6.36](https://github.com/mariotaku/moonlight-tv/tree/v1.6.36). Stable experiment ID: `com.b9custom.moonlight`. v0.5.3 has its own ID: `com.b9custom.moonlight.lowlatency`. v0.5.4 uses `com.b9custom.moonlight.ultralow` and can be installed alongside both. See [v0.5.4 test instructions](docs/ac3-ultralow-v054.md).

## Goals
- Correct AC3 5.1 over HDMI ARC with low latency.
- Retain HEVC Main10/HDR10; improve SMP queue handling and ACB low delay.
- Investigate stable 4K120; 1440p120 is the known working fallback.

## Layout
- `buildkit/`: original v0.1.0 build recipe and manual ACB control.
- `audio-test/`: offline AC3 channel test source; generated media is not tracked.
- `docs/`: hardware observations and development plan.
- `AGENTS.md`: working rules for future sessions.

The upstream source is fetched by the build recipe; this is not yet a full fork or a verified release. Do not replace LG system libraries. Upstream components retain their respective licenses (Moonlight TV GPL-3.0). Before distributing binaries, provide corresponding source and applicable notices.

See [development notes](docs/development.md).
