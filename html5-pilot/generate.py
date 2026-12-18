#!/usr/bin/env python3
"""Build original AC3/AAC test fragments; no media is checked into Git."""
from pathlib import Path
import base64, json, struct, subprocess, tempfile
from fractions import Fraction

ROOT=Path(__file__).resolve().parent
APP=ROOT/'app'
def ff(*args):
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y',*map(str,args)],check=True)
def probe(p):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_packets','-of','json',str(p)]))
def boxes(d,a=0,b=None):
    if b is None:b=len(d)
    while a<b:
        if b-a<8:raise ValueError('truncated box')
        n,t=struct.unpack_from('>I4s',d,a)
        if n<8 or a+n>b:raise ValueError('invalid box length')
        yield t,a,a+n
        a+=n
def u32(d,p):return struct.unpack_from('>I',d,p)[0]
def b64(d):return base64.b64encode(d).decode('ascii')
def adts_prefix(data,n):
    p=0
    for _ in range(n):
        assert len(data)-p>=7 and data[p]==0xff and data[p+1]&0xf6==0xf0
        size=((data[p+3]&3)<<11)|(data[p+4]<<3)|(data[p+5]>>5)
        assert size>=7 and p+size<=len(data)
        p+=size
    return data[:p]
def unpack(p, seconds, expected):
    info=probe(p)
    tracks={}
    for s in info['streams']:
        idx=s['index']; ident=int(s['id'],16); codec=s['codec_name']
        duration=seconds/Fraction(s['time_base'])
        assert duration.denominator==1
        packets=[x for x in info['packets'] if x['stream_index']==idx]
        assert len(packets)==expected[codec],(p,codec,len(packets))
        cursor=0
        for pkt in packets:
            assert int(pkt['dts'])==int(pkt['pts'])==cursor, (p, pkt, cursor)
            cursor+=int(pkt.get('duration',1024 if codec=='aac' else 0))
            if codec=='ac3':assert int(pkt['size'])==2560 and int(s['channels'])==6 and s['sample_rate']=='48000'
        assert cursor==duration,(p,codec,cursor,duration)
        if codec=='h264':assert 'K' in packets[0]['flags']
        tracks[ident]=int(duration)
    d=p.read_bytes()
    top=list(boxes(d))
    assert [t for t,*_ in top].count(b'moof')==1
    _,a,b=next(x for x in top if x[0]==b'moof')
    _,m,n=next(x for x in top if x[0]==b'mdat')
    assert b==m
    init=d[:a]; media=d[a:n]; fields=[]
    for typ,start,end in boxes(d,a+8,b):
        if typ==b'mfhd': seq=start+12-a
        if typ==b'traf':
            children={t:(p,q) for t,p,q in boxes(d,start+8,end)}
            h,_=children[b'tfhd']; f,_=children[b'tfdt']
            track=u32(d,h+12)
            ver=d[f+8]
            width=8 if ver==1 else 4
            offset=f+12
            assert int.from_bytes(d[offset:offset+width],'big')==0
            fields.append({'offset':offset-a,'width':width,'step':tracks[track]})
    assert len(fields)==len(tracks)
    return init, {'data':b64(media),'seq':seq,'times':fields}
def make(mode,work):
    is_aac=mode=='aac'; av=mode=='av'; n=5 if av else (1 if mode=='ac3fast' else 2)
    duration=Fraction(4,25) if av else (Fraction(4,125) if mode=='ac3fast' else Fraction(8,125))
    chunks={}
    for label in (('quiet','tone','pilot','pilot_tone') if mode=='ac3' else ('quiet','tone')):
        # Six-channel AC3 center-only marker, low level, 48 kHz. A quiet
        # segment is completely silent. AAC stereo is an MSE control.
        if mode=='ac3':
            # 312.5 Hz and 625 Hz both have integer periods per 32 ms frame.
            # -34 dBFS pilot runs continually; marker remains low-volume.
            tone={'quiet':'0','tone':'0.12*sin(2*PI*625*t)',
                  'pilot':'0.02*sin(2*PI*312.5*t)',
                  'pilot_tone':'0.02*sin(2*PI*312.5*t)+0.12*sin(2*PI*625*t)'}[label]
        else:
            tone='0.12*sin(2*PI*660*t)' if label=='tone' else '0'
        if is_aac:
            raw=work/(label+'.aac')
            ff('-f','lavfi','-i','aevalsrc='+tone+'|'+tone+':s=48000:c=stereo','-frames:a','5','-c:a','aac','-b:a','128k','-f','adts',raw)
            # AAC encoder priming: skip first packet; select three 1024-sample AUs.
            data=raw.read_bytes(); prefix=adts_prefix(data,1); raw.write_bytes(adts_prefix(data[len(prefix):],3))
        else:
            raw=work/(label+'.ac3')
            ff('-f','lavfi','-i','aevalsrc=0|0|'+tone+'|0|0|0:s=48000:c=5.1','-frames:a',str(n+2),'-c:a','ac3','-b:a','640k','-f','ac3',raw)
            data=raw.read_bytes()
            # Skip first frame (encoder startup), extract exactly N complete AUs.
            data=data[2560:2560*(n+1)]
            assert len(data)==2560*n and all(data[i:i+2]==b'\x0b\x77' for i in range(0,len(data),2560))
            raw.write_bytes(data)
        mp4=work/(mode+'-'+label+'.mp4')
        video_args=['-f','lavfi','-i','color=c='+('white' if label=='tone' else 'black')+':s=320x180:r=25:d=0.16'] if av else []
        encode_args=['-map','0:v','-map','1:a','-c:v','libx264','-preset','ultrafast','-tune','zerolatency','-profile:v','baseline','-level','3.0','-pix_fmt','yuv420p','-g','4','-keyint_min','4','-sc_threshold','0'] if av else []
        ff(*video_args,'-f','aac' if is_aac else 'ac3','-i',raw,*encode_args,'-c:a','copy',*(['-bsf:a','aac_adtstoasc'] if is_aac else []),'-use_editlist','0','-movflags','+delay_moov+default_base_moof+frag_keyframe',mp4)
        counts={'h264':4,'ac3':5} if av else ({'aac':3} if is_aac else {'ac3':n})
        init,chunk=unpack(mp4,duration,counts)
        if label=='quiet': common=init
        else:
            if is_aac:
                # The two AAC encodes advertise different average/max bitrates;
                # all other initialization bytes (including AudioSpecificConfig)
                # must match. Use the higher-bitrate tone init for both.
                a=bytearray(common);b=bytearray(init)
                for tag,offset in ((b'esds',26),(b'btrt',8)):
                    i=a.index(tag)+offset
                    assert i==b.index(tag)+offset
                    a[i:i+8]=b[i:i+8]
                assert a==b,(mode,'incompatible AAC init')
                common=init
            else: assert init==common,(mode,'incompatible init')
        chunks[label]=chunk
    if av:
        i=common.index(b'avcC')
        codec='avc1.'+common[i+5:i+8].hex()
        mime='video/mp4; codecs="'+codec+', ac-3"'
    else:
        mime='audio/mp4; codecs="'+('mp4a.40.2' if is_aac else 'ac-3')+'"'
    return {'mime':mime,'seconds':float(duration),'init':b64(common),'chunks':chunks,'audio':not av}

def main():
    APP.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        media={mode:make(mode,work) for mode in ('ac3fast','ac3','av','aac')}
    (APP/'media.js').write_text('var B9_MEDIA = '+json.dumps(media,separators=(',',':'))+';\n')
    print('Generated validated audio-only AC3 32 and 64 ms, H.264+AC3 160 ms, AAC control 64 ms.')
if __name__=='__main__':main()
