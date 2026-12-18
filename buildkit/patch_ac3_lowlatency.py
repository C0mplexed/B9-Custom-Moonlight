#!/usr/bin/env python3
"""Opt-in B9 AC3 only: independent sync, buffer, timestamp experiments and stats."""
from pathlib import Path
import sys

kit = Path(__file__).parent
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

# Separate config/cache even on systems where HOME is shared.
path = 'src/app/platform/webos/path_webos.c'
edit(path, 'path_join(basedir, "conf")', 'path_join(basedir, "conf-b9-ac3-ultralow")')
edit(path, '"/tmp/moonlight-tv/conf"', '"/tmp/b9-ac3-ultralow/conf"')
edit(path, 'path_join(basedir, "cache")', 'path_join(basedir, "cache-b9-ac3-ultralow")')
edit(path, '"/tmp/moonlight-tv/cache"', '"/tmp/b9-ac3-ultralow/cache"')

fields = """    bool b9_ac3;
    bool b9_ac3_no_sync;
    bool b9_ac3_live;
    bool b9_ac3_sample_pts;
    bool b9_ac3_diagnostics;
    int b9_ac3_buffer_max;"""
for name in ('src/app/app_settings.h', 'src/app/stream/session.h'):
    edit(name, '    bool b9_ac3;', fields)
name = 'src/app/app_settings.c'
edit(name, '    ini_write_bool(fp, "b9_ac3", config->b9_ac3);',
     '''    ini_write_bool(fp, "b9_ac3", config->b9_ac3);
    ini_write_bool(fp, "b9_ac3_no_sync", config->b9_ac3_no_sync);
    ini_write_bool(fp, "b9_ac3_live", config->b9_ac3_live);
    ini_write_bool(fp, "b9_ac3_sample_pts", config->b9_ac3_sample_pts);
    ini_write_bool(fp, "b9_ac3_diagnostics", config->b9_ac3_diagnostics);
    ini_write_int(fp, "b9_ac3_buffer_max", config->b9_ac3_buffer_max);''')
edit(name, '    } else if (INI_FULL_MATCH("audio", "device")) {',
     '''    } else if (INI_FULL_MATCH("audio", "b9_ac3_no_sync")) {
        config->b9_ac3_no_sync = INI_IS_TRUE(value);
    } else if (INI_FULL_MATCH("audio", "b9_ac3_live")) {
        config->b9_ac3_live = INI_IS_TRUE(value);
    } else if (INI_FULL_MATCH("audio", "b9_ac3_sample_pts")) {
        config->b9_ac3_sample_pts = INI_IS_TRUE(value);
    } else if (INI_FULL_MATCH("audio", "b9_ac3_diagnostics")) {
        config->b9_ac3_diagnostics = INI_IS_TRUE(value);
    } else if (INI_FULL_MATCH("audio", "b9_ac3_buffer_max")) {
        set_int(&config->b9_ac3_buffer_max, value);
        switch (config->b9_ac3_buffer_max) {
            case 0: case 2560: case 3072: case 4096: case 8192: case 16384: break;
            default: config->b9_ac3_buffer_max = 0; break;
        }
    } else if (INI_FULL_MATCH("audio", "device")) {''')
edit('src/app/stream/session.c', '    config->b9_ac3 = false;',
     '''    config->b9_ac3 = false;
    config->b9_ac3_no_sync = app_config->b9_ac3_no_sync;
    config->b9_ac3_live = app_config->b9_ac3_live;
    config->b9_ac3_sample_pts = app_config->b9_ac3_sample_pts;
    config->b9_ac3_diagnostics = app_config->b9_ac3_diagnostics;
    config->b9_ac3_buffer_max = app_config->b9_ac3_buffer_max;''')
name = 'src/app/ui/settings/panes/audio.pane.c'
edit(name, '    pref_desc_label(view, "Requires Sunshine and 5.1. For ARC test, choose webOS SMP for both audio and video; NDL remains available.", false);',
     '''    pref_desc_label(view, "Requires Sunshine and 5.1. For ARC test, choose webOS SMP for both audio and video; NDL remains available.", false);
    pref_header(view, "AC3 low latency (SMP webOS4)");
    pref_desc_label(view, "Change one setting at a time, then reconnect the stream. Defaults reproduce v0.5.1.", false);
    pref_checkbox(view, "Disable SMP audio sync", &app_configuration->b9_ac3_no_sync, false);
    pref_checkbox(view, "Use LIVE instead of WEBRTC (AC3 only)", &app_configuration->b9_ac3_live, false);
    pref_title_label(view, "AC3 source buffer maximum");
    static const pref_dropdown_int_entry_t buffers[] = {
        {"Default (32768)", 0, true},
        {"16384", 16384, false},
        {"8192", 8192, false},
        {"4096", 4096, false},
        {"3072", 3072, false},
        {"2560 (one AC3 frame)", 2560, false},
    };
    lv_obj_t *buf = pref_dropdown_int(view, buffers, sizeof(buffers) / sizeof(buffers[0]),
                                      &app_configuration->b9_ac3_buffer_max, NULL);
    lv_obj_set_width(buf, LV_PCT(100));
    pref_checkbox(view, "Use AC3 sample-clock timestamps", &app_configuration->b9_ac3_sample_pts, false);
    pref_checkbox(view, "AC3 diagnostics in performance overlay", &app_configuration->b9_ac3_diagnostics, false);
    pref_desc_label(view, "Buffer values are raw SMP parameters; units and effect are not verified. Diagnostics measure local calls, not speaker latency.", false);''')
# Internal SS4S ABI extension: rebuilt application and all bundled modules use
# the identical header; never use external precompiled modules with this test.
edit('third_party/ss4s/include/ss4s/audio.h', '    const char *streamName;\n} SS4S_AudioInfo;',
     '''    const char *streamName;
    /* B9-private AC3 options; unused by other codecs and modules. */
    bool b9_ac3_no_sync;
    bool b9_ac3_live;
    bool b9_ac3_sample_pts;
    bool b9_ac3_diagnostics;
    int b9_ac3_buffer_max;
} SS4S_AudioInfo;''')
name = 'src/app/stream/audio/session_audio.c'
edit(name, '            info.samplesPerFrame = B9_AC3_SAMPLES;',
     '''            info.samplesPerFrame = B9_AC3_SAMPLES;
            if (strcmp(SS4S_GetAudioModuleName(), "smp-webos4") == 0) {
                info.b9_ac3_no_sync = session->config.b9_ac3_no_sync;
                info.b9_ac3_live = session->config.b9_ac3_live;
                info.b9_ac3_sample_pts = session->config.b9_ac3_sample_pts;
                info.b9_ac3_diagnostics = session->config.b9_ac3_diagnostics;
                info.b9_ac3_buffer_max = session->config.b9_ac3_buffer_max;
            }''')
edit(name, 'if (!b9_ac3_open()) {', 'if (!b9_ac3_open(session->config.b9_ac3_diagnostics)) {')

# Expose aggregate timing directly in the existing overlay without reading
# non-atomic counters from the audio thread.
edit('src/app/stream/video/session_video.h', 'extern struct AUDIO_INFO audio_stream_info;',
     '''extern struct AUDIO_INFO audio_stream_info;
#ifdef B9_AC3_ENCODER
#include <stdbool.h>
bool b9_ac3_get_diagnostics(int *encode_us, int *feed_us, int *accepted, int *dropped);
#endif''')
name = 'src/app/ui/streaming/streaming.controller.c'
edit(name, '''    lv_label_set_text_fmt(controller->stats_items.audio, "%s, %s (%s)", audio_stream_info.format,
                          audio_stream_info.channels, SS4S_ModuleInfoGetId(app->ss4s.selection.audio_module));''',
     '''#ifdef B9_AC3_ENCODER
    int ac3_encode_us, ac3_feed_us, ac3_ok, ac3_drop;
    if (b9_ac3_get_diagnostics(&ac3_encode_us, &ac3_feed_us, &ac3_ok, &ac3_drop)) {
        lv_label_set_text_fmt(controller->stats_items.audio,
                              "%s, %s (%s)\\nEnc %.2f ms | Feed %.2f ms\\nOK %d | Drop %d",
                              audio_stream_info.format, audio_stream_info.channels,
                              SS4S_ModuleInfoGetId(app->ss4s.selection.audio_module),
                              ac3_encode_us / 1000.0, ac3_feed_us / 1000.0, ac3_ok, ac3_drop);
    } else
#endif
    {
        lv_label_set_text_fmt(controller->stats_items.audio, "%s, %s (%s)", audio_stream_info.format,
                              audio_stream_info.channels, SS4S_ModuleInfoGetId(app->ss4s.selection.audio_module));
    }''')

# All media JSON/video defaults retained, only AC3 for the webOS4 module changes.
smp = 'third_party/ss4s/modules/webos/smp/src/'
edit(smp+'smp_player.h', '#include <pthread.h>',
     '#include <pthread.h>\n#ifdef B9_SMP_WEBOS4_AUDIO\n#include "b9_smp_clock.h"\n#endif')
edit(smp+'smp_player.h', '    uint64_t openTime;',
     '''    uint64_t openTime;
#ifdef B9_SMP_WEBOS4_AUDIO
    B9SmpClock b9_ac3_clock;
    unsigned b9_ac3_feed_count;
#endif''')
name = smp+'smp_player.c'
edit(name, '    jvalue_ref payload = MakeLoadPayload(ctx, ctx->hasAudio ? &ctx->audioInfo : NULL,',
     '''#ifdef B9_SMP_WEBOS4_AUDIO
    ctx->b9_ac3_clock = (B9SmpClock){0};
    ctx->b9_ac3_feed_count = 0;
#endif
    jvalue_ref payload = MakeLoadPayload(ctx, ctx->hasAudio ? &ctx->audioInfo : NULL,''')
edit(name, '    uint64_t diff = StarfishPlayerGetTime() - ctx->openTime;',
     '''    uint64_t diff = StarfishPlayerGetTime() - ctx->openTime;
#ifdef B9_SMP_WEBOS4_AUDIO
    if (esData == 2 && ctx->audioInfo.codec == SS4S_AUDIO_AC3 &&
        ctx->audioInfo.sampleRate == 48000 && ctx->audioInfo.samplesPerFrame == 1536) {
        uint64_t wall_pts = diff;
        if (ctx->audioInfo.b9_ac3_sample_pts)
            diff = b9_smp_clock_next(&ctx->b9_ac3_clock, wall_pts);
        // Advance on each attempt, including native feed rejection. No retry.
        if (ctx->audioInfo.b9_ac3_diagnostics &&
            (++ctx->b9_ac3_feed_count == 1 || ctx->b9_ac3_feed_count % 150 == 0))
            StarfishLibContext->Log(SS4S_LogLevelInfo, "B9-SMP",
                "AC3 pts=%llu wall=%llu delta_ms=%lld sample_clock=%d",
                (unsigned long long)diff, (unsigned long long)wall_pts,
                (long long)(((int64_t)diff - (int64_t)wall_pts) / 1000000),
                ctx->audioInfo.b9_ac3_sample_pts);
    }
#endif''')
edit(name, '    jvalue_ref option = jobject_create();',
     '''    bool audioSync = true;
    const char *contentsType = "WEBRTC";
    int audioBufferMax = 32768;
#ifdef B9_SMP_WEBOS4_AUDIO
    if (audioInfo && audioInfo->codec == SS4S_AUDIO_AC3) {
        audioSync = !audioInfo->b9_ac3_no_sync;
        if (audioInfo->b9_ac3_live) contentsType = "LIVE";
        switch (audioInfo->b9_ac3_buffer_max) {
            case 2560: case 3072: case 4096: case 8192: case 16384:
                audioBufferMax = audioInfo->b9_ac3_buffer_max;
                break;
            default: break;
        }
        StarfishLibContext->Log(SS4S_LogLevelInfo, "B9-SMP",
            "AC3 options audioSync=%d contentsType=%s srcBufferLevelAudio.max=%d sample_clock=%d diag=%d",
            audioSync, contentsType, audioBufferMax, audioInfo->b9_ac3_sample_pts, audioInfo->b9_ac3_diagnostics);
    }
#endif
    jvalue_ref option = jobject_create();''')
edit(name, 'jkeyval(J_CSTR_TO_JVAL("audioSync"), jboolean_true()),',
     'jkeyval(J_CSTR_TO_JVAL("audioSync"), jboolean_create(audioSync)),')
edit(name, 'jkeyval(J_CSTR_TO_JVAL("srcBufferLevelAudio"), CreateMinMax(1, 32768)),',
     'jkeyval(J_CSTR_TO_JVAL("srcBufferLevelAudio"), CreateMinMax(1, audioBufferMax)),')
edit(name, 'jkeyval(J_CSTR_TO_JVAL("contentsType"), J_CSTR_TO_JVAL("WEBRTC")),',
     'jkeyval(J_CSTR_TO_JVAL("contentsType"), jstring_create(contentsType)),')
header = root / (smp+'b9_smp_clock.h')
content = (kit/'b9_smp_clock.h').read_text()
if header.exists() and header.read_text() != content:
    raise RuntimeError(f"Unexpected preexisting header: {header}")
pending[header] = content
for p, data in pending.items():
    p.write_text(data)
print("B9 AC3 low-latency options applied; unchanged defaults for PCM/video.")
