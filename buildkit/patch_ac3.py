#!/usr/bin/env python3
"""AC3 encoder selection for NDL or explicitly paired SMP on webOS4."""
from pathlib import Path
import sys

root = Path(sys.argv[1])
encoder = (Path(__file__).parent / "b9_ac3_encoder.inc").read_text()
pending = {}

def edit(name, old, new):
    p = root / name
    data = pending.get(p, p.read_text())
    if data.count(new) == 1:
        return
    if data.count(old) != 1:
        raise RuntimeError(f"Unexpected source: {name}: {old[:120]}")
    pending[p] = data.replace(old, new, 1)

edit("CMakeLists.txt",
     "target_link_libraries(moonlight-lib PUBLIC \x24{OPUS_LIBRARIES})",
     """target_link_libraries(moonlight-lib PUBLIC \x24{OPUS_LIBRARIES})
if (TARGET_WEBOS AND B9_AC3_PREFIX)
    target_compile_definitions(moonlight-lib PUBLIC B9_AC3_ENCODER=1)
    target_include_directories(moonlight-lib SYSTEM PRIVATE "\x24{B9_AC3_PREFIX}/include")
    target_link_libraries(moonlight-lib PUBLIC
        "\x24{B9_AC3_PREFIX}/lib/libavcodec.a"
        "\x24{B9_AC3_PREFIX}/lib/libavutil.a" m Threads::Threads)
endif ()""")
edit("src/app/app_settings.h", "    char *audio_backend;", "    char *audio_backend;\n    bool b9_ac3;")
edit("src/app/app_settings.c",
     '    ini_write_string(fp, "backend", config->audio_backend);',
     '    ini_write_string(fp, "backend", config->audio_backend);\n    ini_write_bool(fp, "b9_ac3", config->b9_ac3);')
edit("src/app/app_settings.c",
     '    } else if (INI_FULL_MATCH("audio", "device")) {',
     '    } else if (INI_FULL_MATCH("audio", "b9_ac3")) {\n        config->b9_ac3 = INI_IS_TRUE(value);\n    } else if (INI_FULL_MATCH("audio", "device")) {')
edit("src/app/stream/session.h", "    bool local_audio;", "    bool local_audio;\n    bool b9_ac3;")
edit("src/app/stream/session.c", "    config->stream.encryptionFlags = ENCFLG_AUDIO;",
     """    config->b9_ac3 = false;
#ifdef B9_AC3_ENCODER
    if (app_config->b9_ac3 && config->stream.audioConfiguration == AUDIO_CONFIGURATION_51_SURROUND) {
        const char *backend = SS4S_GetAudioModuleName();
        const char *video_backend = SS4S_GetVideoModuleName();
        bool supported_backend = backend && (strcmp(backend, "ndl-webos4") == 0 ||
            (strcmp(backend, "smp-webos4") == 0 && video_backend && strcmp(video_backend, "smp-webos4") == 0));
        if (!server->isGfe && supported_backend &&
            (audio_cap.codecs & SS4S_AUDIO_AC3) == SS4S_AUDIO_AC3 && audio_cap.maxChannels >= 6) {
            config->b9_ac3 = true;
        } else {
            commons_log_warn("B9-AC3", "AC3 requires Sunshine and NDL or paired SMP audio/video; normal audio selected");
        }
    }
#endif
    config->stream.encryptionFlags = ENCFLG_AUDIO;""")
edit("src/app/stream/session_worker.c",
     "    if (session->config.stream.audioConfiguration == AUDIO_CONFIGURATION_51_SURROUND) {",
     "    if (!session->config.b9_ac3 && session->config.stream.audioConfiguration == AUDIO_CONFIGURATION_51_SURROUND) {")
edit("src/app/ui/settings/panes/audio.pane.c",
     "    lv_obj_set_width(ch_dropdown, LV_PCT(100));",
     """    lv_obj_set_width(ch_dropdown, LV_PCT(100));
#ifdef B9_AC3_ENCODER
    pref_checkbox(view, "Dolby Digital AC3 (5.1, experimental)", &app_configuration->b9_ac3, false);
    pref_desc_label(view, "Requires Sunshine and 5.1. For ARC test, choose webOS SMP for both audio and video; NDL remains available.", false);
#endif""")
name = "src/app/stream/audio/session_audio.c"
edit(name, '#include "logging.h"', '#include "logging.h"\n\n#ifdef B9_AC3_ENCODER\n' + encoder + '#endif')
edit(name, "AUDIO_INFO audio_stream_info;", "AUDIO_INFO audio_stream_info;\n\nstatic void aud_cleanup(void);")
edit(name,
     "    if (session->audio_cap.codecs & SS4S_AUDIO_OPUS && SS4S_GetAudioPreferredCodecs(&info) & SS4S_AUDIO_OPUS) {",
     """    bool use_ac3 = false;
#ifdef B9_AC3_ENCODER
    use_ac3 = session->config.b9_ac3;
    if (use_ac3 && (opusConfig->channelCount != 6 || opusConfig->sampleRate != 48000)) {
        commons_log_error("B9-AC3", "Unexpected Opus format; disable AC3 and reconnect");
        aud_cleanup();
        return SS4S_AUDIO_OPEN_ERROR;
    }
#endif
    if (!use_ac3 && session->audio_cap.codecs & SS4S_AUDIO_OPUS && SS4S_GetAudioPreferredCodecs(&info) & SS4S_AUDIO_OPUS) {""")
edit(name, "        if (rc != 0) {\n            return rc;\n        }",
     "        if (rc != 0) {\n            aud_cleanup();\n            return rc;\n        }")
edit(name, "        buffer = calloc(unit_size, frame_size);",
     """        buffer = calloc(unit_size, frame_size);
        if (!buffer) {
            aud_cleanup();
            return SS4S_AUDIO_OPEN_ERROR;
        }
#ifdef B9_AC3_ENCODER
        if (use_ac3) {
            if (!b9_ac3_open()) {
                commons_log_error("B9-AC3", "AC3 encoder initialization failed; disable AC3 and reconnect");
                aud_cleanup();
                return SS4S_AUDIO_OPEN_ERROR;
            }
            codec = SS4S_AUDIO_AC3;
            info.samplesPerFrame = B9_AC3_SAMPLES;
        }
#endif""")
edit(name, "    info.codecData = buffer;", "    info.codecData = use_ac3 ? NULL : buffer;")
edit(name, "    return SS4S_PlayerAudioOpen(player, &info);",
     """    int result = SS4S_PlayerAudioOpen(player, &info);
    if (result != SS4S_AUDIO_OPEN_OK) {
        if (use_ac3)
            commons_log_error("B9-AC3", "Native AC3 open failed (%d); disable AC3 and reconnect", result);
        aud_cleanup();
    } else if (use_ac3) {
        commons_log_info("B9-AC3", "Raw AC3 selected: 48000 Hz, 6 channels, 640 kbps, backend=%s", SS4S_GetAudioModuleName());
    }
    return result;""")
edit(name, "static void aud_cleanup() {",
     "static void aud_cleanup(void) {\n#ifdef B9_AC3_ENCODER\n    b9_ac3_close();\n#endif")
edit(name, "        SS4S_PlayerAudioFeed(player, buffer, unit_size * decode_len);",
     """        if (decode_len <= 0) return;
#ifdef B9_AC3_ENCODER
        if (b9_enc) {
            b9_ac3_feed(player, (const int16_t *)buffer, decode_len);
            return;
        }
#endif
        SS4S_PlayerAudioFeed(player, buffer, unit_size * decode_len);""")

for path, data in pending.items():
    path.write_text(data)
print("B9 AC3 encoder selection applied for NDL and paired SMP.")
