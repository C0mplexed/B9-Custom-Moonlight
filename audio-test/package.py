import pathlib, io, tarfile, json, time
root=pathlib.Path(__file__).parent; app=root/'app'; meta=json.loads((app/'appinfo.json').read_text()); id=meta['id']; ver=meta['version']; epoch=int(time.time())
def archive(items,dirs=()):
 out=io.BytesIO()
 with tarfile.open(fileobj=out,mode='w:gz',format=tarfile.USTAR_FORMAT) as t:
  for name in dirs:
   i=tarfile.TarInfo(name);i.type=tarfile.DIRTYPE;i.mode=0o755;i.mtime=epoch;t.addfile(i)
  for name,data in items.items():
   i=tarfile.TarInfo(name);i.size=len(data);i.mode=0o644;i.mtime=epoch;t.addfile(i,io.BytesIO(data))
 return out.getvalue()
control=f'Package: {id}\nVersion: {ver}\nSection: misc\nPriority: optional\nArchitecture: all\nwebOS-Package-Format-Version: 2\nDescription: B9 Audio Test\n'.encode()
a=f'usr/palm/applications/{id}'; p=f'usr/palm/packages/{id}'; items={f'{a}/{x.name}':x.read_bytes() for x in app.iterdir() if x.is_file()};items[f'{p}/packageinfo.json']=json.dumps({'id':id,'version':ver,'app':id,'services':[]}).encode()
parts={'debian-binary':b'2.0\n','control.tar.gz':archive({'control':control}),'data.tar.gz':archive(items,['usr','usr/palm','usr/palm/applications',a,'usr/palm/packages',p])}
output=root.parent/f'{id}_{ver}_all.ipk'
with output.open('wb') as f:
 f.write(b'!<arch>\n')
 for name,data in parts.items():
  f.write(f'{name:<16}{epoch:<12}{0:<6}{0:<6}{"100644":<8}{len(data):<10}'.encode('ascii')+b'\x60\n');f.write(data);f.write(b'\n' if len(data)%2 else b'')
print(output)
