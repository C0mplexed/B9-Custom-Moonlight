#!/usr/bin/env python3
"""Expose shared SMP audio on webOS4, keeping automatic audio selection unchanged."""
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
        raise RuntimeError(f'Unexpected source: {name}: {old}')
    pending[p] = data.replace(old, new, 1)

smp = 'third_party/ss4s/modules/webos/smp/'
edit(smp+'CMakeLists.txt',
     'ss4s_add_module(smp-webos4 FOR_VIDEO IN_GROUP smp',
     'ss4s_add_module(smp-webos4 FOR_AUDIO FOR_VIDEO IN_GROUP smp')
edit(smp+'CMakeLists.txt',
     'SS4S_MODULE_CHECK=SS4S_ModuleCheck_SMP_WEBOS4 SS4S_JAIL_CHECK=1)',
     'SS4S_MODULE_CHECK=SS4S_ModuleCheck_SMP_WEBOS4 SS4S_JAIL_CHECK=1 SS4S_SMP_AUDIO=1 B9_SMP_WEBOS4_AUDIO=1)')
edit(smp+'src/smp_player.c',
     '    jobject_set(option, J_CSTR_TO_BUF("needAudio"), jboolean_create(false));',
     '''#ifdef B9_SMP_WEBOS4_AUDIO
    jobject_set(option, J_CSTR_TO_BUF("needAudio"), jboolean_create(audioInfo != NULL));
#else
    jobject_set(option, J_CSTR_TO_BUF("needAudio"), jboolean_create(false));
#endif''')
edit(smp+'src/smp_player.c',
     '''    if (ctx->state == SMP_STATE_UNLOADED && ctx->waitAudioVideoReady) {
        StarfishPlayerUnlock(ctx);
        return SMP_FEED_OK;
    }''',
     '''    if (ctx->state == SMP_STATE_UNLOADED && ctx->waitAudioVideoReady) {
#ifdef B9_SMP_WEBOS4_AUDIO
        // Do not report a dropped pre-load AC3 access unit as accepted.
        if (esData == 2 && ctx->audioInfo.codec == SS4S_AUDIO_AC3) {
            StarfishPlayerUnlock(ctx);
            return SMP_FEED_NOT_READY;
        }
#endif
        StarfishPlayerUnlock(ctx);
        return SMP_FEED_OK;
    }''')
# SMP shares a player only if the two selected modules are identical. In Auto,
# do not let the new audio capability silently change existing configurations.
sel = 'third_party/commons/media/ss4s/modules-list/ss4s_modules.c'
edit(sel,
     'if (selected->has_audio && preference_auto(preferences->audio_module)) {',
     'if (selected->has_audio && strcmp(selected->id, "smp-webos4") != 0 && preference_auto(preferences->audio_module)) {')
edit(sel,
     'if (info->has_audio && (preferences == NULL || preference_auto(preferences->audio_module))) {',
     'if (info->has_audio && strcmp(info->id, "smp-webos4") != 0 && (preferences == NULL || preference_auto(preferences->audio_module))) {')
edit(sel,
     '''        if (selected != NULL && selected->has_audio &&
            (!checkModule ||''',
     '''        if (selected != NULL && selected->has_audio &&
            (strcmp(selected->id, "smp-webos4") != 0 || selected_video_module == selected) &&
            (!checkModule ||''')
edit(sel,
     'if (!info->has_audio || checkModule && (selected_video_module != NULL &&',
     'if (!info->has_audio || strcmp(info->id, "smp-webos4") == 0 || checkModule && (selected_video_module != NULL &&')
for path, data in pending.items():
    path.write_text(data)
print('SMP webOS4 audio exposed explicitly; default audio and video parameters preserved.')
