#!/usr/bin/env python3
"""Offline analysis of capture.raw, not an automatic codec detector."""
import argparse, pathlib, wave, struct, math
p=argparse.ArgumentParser(); p.add_argument('capture',type=pathlib.Path); p.add_argument('--pcm-rate',type=int,choices=[8000,16000],help='Explicitly interpret as mono signed 16-bit little-endian PCM (unverified)'); p.add_argument('--extract-msbc',action='store_true',help='Extract only complete H2-framed candidate mSBC frames'); a=p.parse_args(); d=a.capture.read_bytes()
print(f'Bytes: {len(d)}')
print('First 64 bytes:',d[:64].hex(' '))
seq=(0x08,0x38,0xc8,0xf8)
positions=[i for i in range(max(0,len(d)-59)) if d[i]==1 and d[i+1] in seq and d[i+2]==0xad]
ss=set(positions); regular=[i for i in positions if i+60 in ss and d[i+61]==seq[(seq.index(d[i+1])+1)%4]]
print(f'H2/mSBC candidate headers: {len(positions)}, consecutive valid 60-byte sequence pairs: {len(regular)}')
if len(d)>=2:
 v=struct.unpack('<'+'h'*(len(d)//2),d[:len(d)//2*2]); rms=math.sqrt(sum(x*x for x in v)/len(v)); print(f'If PCM S16LE: samples={len(v)}, RMS={rms:.1f}, peak={max(map(abs,v))}')
if a.pcm_rate:
 out=a.capture.with_name(f'{a.capture.stem}-candidate-{a.pcm_rate}.wav')
 with wave.open(str(out),'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(a.pcm_rate); w.writeframes(d[:len(d)//2*2])
 print('Unverified PCM interpretation:',out)
if a.extract_msbc:
 if len(regular)<3: raise SystemExit('Insufficient repeated mSBC framing; refusing extraction')
 out=a.capture.with_suffix('.msbc'); selected=[]; last=-60
 for i in positions:
  if i-last>=60 and (i in regular or i-60 in regular): selected.append(d[i+2:i+59]); last=i
 out.write_bytes(b''.join(selected)); print(f'Candidate raw mSBC frames: {len(selected)} in {out}')
