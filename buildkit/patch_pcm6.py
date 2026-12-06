#!/usr/bin/env python3
"""Diagnostic: try 6-channel PCM through NDL on webOS4, with baseline video."""
from pathlib import Path
import sys
root = Path(sys.argv[1])
pending = {}
def edit(name, old, new):
    p = root / name
    data = pending.get(p, p.read_text())
    if data.count(new) == 1:
        return
    if data.count(old) != 1:
        raise RuntimeError(f"Unexpected source: {name}: {old[:120]}")
    pending[p] = data.replace(old, new, 1)

name = "third_party/ss4s/modules/webos/ndl/webos4/ndl_audio.c"
edit(name, """    if (wantedCodecs & (SS4S_AUDIO_AAC | SS4S_AUDIO_AC3)) {
        capabilities->maxChannels = 6;
    } else {
        capabilities->maxChannels = 2;
    }""", """    /* Experimental advertisement only; actual device acceptance is unknown.
     * Stereo remains available, and no new compressed format is introduced. */
    (void) wantedCodecs;
    capabilities->maxChannels = 6;""")
edit(name, """    if (NDL_DirectAudioOpen(&context->audioInfo) != 0) {""",
     """    int rc = NDL_DirectAudioOpen(&context->audioInfo);
    SS4S_NDL_webOS4_Log(SS4S_LogLevelInfo, "B9-PCM6",
        "NDL audio open: codec=%d channels=%d rate=%d rc=%d",
        (int)info->codec, (int)info->numOfChannels, (int)info->sampleRate, rc);
    if (rc != 0) {""")
name = "src/app/stream/session_worker.c"
edit(name, '#include "session_worker.h"', '#include "session_worker.h"\n#include <string.h>\n#include "ss4s.h"')
edit(name, """    if (session->config.stream.audioConfiguration == AUDIO_CONFIGURATION_51_SURROUND) {""",
     """    const char *b9_audio_module = SS4S_GetAudioModuleName();
    bool b9_pcm6 = !server->isGfe && b9_audio_module &&
                   strcmp(b9_audio_module, "ndl-webos4") == 0;
    if (!b9_pcm6 && session->config.stream.audioConfiguration == AUDIO_CONFIGURATION_51_SURROUND) {""")
# Sunshine standard surround negotiation, as in the v0.5.0 experiment.
name = "src/app/stream/audio/session_audio.c"
edit(name, "        SS4S_PlayerAudioFeed(player, buffer, unit_size * decode_len);",
     "        if (decode_len > 0) SS4S_PlayerAudioFeed(player, buffer, unit_size * decode_len);")
for p, data in pending.items():
    p.write_text(data)
print("B9 NDL PCM6 diagnostic applied; video unchanged.")
