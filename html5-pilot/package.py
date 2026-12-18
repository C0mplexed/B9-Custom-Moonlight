#!/usr/bin/env python3
"""Package a webOS app using the same IPK format as the working audio probe."""
import pathlib, io, tarfile, json, time, struct, zlib, hashlib
root=pathlib.Path(__file__).parent;app=root/'app';meta=json.loads((app/'appinfo.json').read_text());appid=meta['id'];ver=meta['version'];epoch=int(time.time())
def png(size):
    # Original generated utility icon: three audio activity bars.
    def pixel(x,y):
        u=x/size;v=y/size
        for cx,h in ((0.29,.34),(.50,.62),(.71,.46)):
            if abs(u-cx)<.055 and abs(v-.5)<h/2:return bytes((107,231,189))
        return bytes((17,36,51))
    data=b''.join(b'\x00'+b''.join(pixel(x,y) for x in range(size)) for y in range(size))
    def chunk(t,p):return struct.pack('>I',len(p))+t+p+struct.pack('>I',zlib.crc32(t+p))
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',size,size,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(data))+chunk(b'IEND',b'')
(app/'icon.png').write_bytes(png(80));(app/'largeIcon.png').write_bytes(png(130))
def archive(items,dirs=()):
    out=io.BytesIO()
    with tarfile.open(fileobj=out,mode='w:gz',format=tarfile.USTAR_FORMAT) as t:
        for name in dirs:
            i=tarfile.TarInfo(name);i.type=tarfile.DIRTYPE;i.mode=0o755;i.mtime=epoch;t.addfile(i)
        for name,data in items.items():
            i=tarfile.TarInfo(name);i.size=len(data);i.mode=0o644;i.mtime=epoch;t.addfile(i,io.BytesIO(data))
    return out.getvalue()
control=f'Package: {appid}\nVersion: {ver}\nSection: misc\nPriority: optional\nArchitecture: all\nwebOS-Package-Format-Version: 2\nDescription: B9 HTML5 AC3 Probe\n'.encode()
a=f'usr/palm/applications/{appid}';p=f'usr/palm/packages/{appid}';allowed=['appinfo.json','index.html','probe.js','fragment.js','buffer.js','acb.js','media.js','icon.png','largeIcon.png']
items={f'{a}/{x}':(app/x).read_bytes() for x in allowed}
items[f'{p}/packageinfo.json']=json.dumps({'id':appid,'version':ver,'app':appid,'services':[]}).encode()
parts={'debian-binary':b'2.0\n','control.tar.gz':archive({'control':control}),'data.tar.gz':archive(items,['usr','usr/palm','usr/palm/applications',a,'usr/palm/packages',p])}
out=root/'output';out.mkdir(exist_ok=True)
output=out/f'{appid}_{ver}_all.ipk'
with output.open('wb') as f:
    f.write(b'!<arch>\n')
    for name,data in parts.items():
        f.write(f'{name:<16}{epoch:<12}{0:<6}{0:<6}{"100644":<8}{len(data):<10}`\n'.encode('ascii'));f.write(data);f.write(b'\n' if len(data)%2 else b'')
(out/'sha256.txt').write_text(hashlib.sha256(output.read_bytes()).hexdigest()+'  '+output.name+'\n')
print(output)
