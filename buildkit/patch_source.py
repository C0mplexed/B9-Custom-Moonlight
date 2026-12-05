#!/usr/bin/env python3
"""Apply narrowly scoped, repeatable changes to Moonlight TV v1.6.36."""
from pathlib import Path
import sys

def patch(root):
    root=Path(root)
    changes={
        'CMakeLists.txt': [
            ('set(WEBOS_APPINFO_ID "com.limelight.webos")','set(WEBOS_APPINFO_ID "com.b9custom.moonlight")'),
            ('project(moonlight VERSION ${MOONLIGHT_VERSION} LANGUAGES C)','project(moonlight VERSION 0.1.0 LANGUAGES C)'),
        ],
        'deploy/webos/appinfo.json': [('"title": "Moonlight"','"title": "B9 Custom Moonlight"')],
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
    print('Custom app ID, version and launcher title applied.')

if __name__=='__main__': patch(sys.argv[1])
