#!/usr/bin/env python3
"""Apply narrowly scoped, repeatable changes to Moonlight TV v1.6.36."""
from pathlib import Path
import sys

def patch(root):
    root=Path(root)
    changes={
        'CMakeLists.txt': [
            ('set(WEBOS_APPINFO_ID "com.limelight.webos")','set(WEBOS_APPINFO_ID "com.b9custom.moonlight.lowlatency")'),
            ('project(moonlight VERSION ${MOONLIGHT_VERSION} LANGUAGES C)','project(moonlight VERSION 0.5.3 LANGUAGES C)'),
        ],
        'third_party/ss4s/modules/webos/smp/src/smp_player.c': [
            ('jkeyval(J_CSTR_TO_JVAL("pauseAtDecodeTime"), jboolean_create(true))',
             'jkeyval(J_CSTR_TO_JVAL("pauseAtDecodeTime"), jboolean_create(false))'),
        ],
        'deploy/webos/appinfo.json': [('"title": "Moonlight"','"title": "B9 AC3 Low Latency"')],
    }
    pending=[]
    for name,pairs in changes.items():
        path=root/name
        data=path.read_text()
        for old,new in pairs:
            if data.count(new)==1 and old not in data: continue
            if data.count(old)!=1 or new in data: raise RuntimeError(f'Unexpected source: {name}: {old}')
            data=data.replace(old,new,1)
        pending.append((path,data))
    for path,data in pending: path.write_text(data)
    print('Custom app ID, version, launcher title and SMP pause-off applied.')

if __name__=='__main__': patch(sys.argv[1])

