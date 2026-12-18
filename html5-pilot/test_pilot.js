const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert'),child=require('child_process'),os=require('os'),f=require('./app/fragment');
let ctx={};vm.runInNewContext(fs.readFileSync(path.join(__dirname,'app','media.js'),'utf8'),ctx);
const d=ctx.B9_MEDIA.ac3,dir=fs.mkdtempSync(path.join(os.tmpdir(),'b9-pilot-')),file=path.join(dir,'pilot.mp4');
try{
 let parts=[Buffer.from(f.bytes(d.init))];
 for(let i=0;i<32;i++)parts.push(Buffer.from(f.fragment(d.chunks[i>=15&&i<17?'pilot_tone':'pilot'],i)));
 fs.writeFileSync(file,Buffer.concat(parts));
 child.execFileSync('ffmpeg',['-v','error','-xerror','-i',file,'-f','null','-']);
 let pcm=child.execFileSync('ffmpeg',['-v','error','-i',file,'-c:a','pcm_f32le','-f','f32le','-'],{maxBuffer:16777216});
 let frames=3072;
 function amplitude(fragment,freq,channel){
  let x=0,y=0;
  for(let i=0;i<frames;i++){let v=pcm.readFloatLE(((fragment*frames+i)*6+channel)*4);
   let a=2*Math.PI*freq*i/48000;x+=v*Math.cos(a);y+=v*Math.sin(a);}
  return 2*Math.hypot(x,y)/frames;
 }
 for(let i=2;i<14;i++){
   assert(amplitude(i,312.5,2)>0.012,'pilot missing');
   assert(amplitude(i,625,2)<0.004,'unexpected tone');
 }
 assert(amplitude(16,312.5,2)>0.012,'pilot missing during marker');
 assert(amplitude(16,625,2)>0.06,'marker missing');
 assert(amplitude(24,312.5,2)>0.012,'pilot missing after marker');
 console.log('Continuous pilot and marker measured in decoded AC3 center channel');
}finally{fs.unlinkSync(file);fs.rmdirSync(dir);}
