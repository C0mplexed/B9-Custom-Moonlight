/* Generate a continuous five-second test timeline using the browser's exact
 * retiming code; ffprobe/ffmpeg then validate timestamps and decoding. */
var fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert'),child=require('child_process'),os=require('os');
var frag=require('./app/fragment.js');
var ctx={};vm.runInNewContext(fs.readFileSync(path.join(__dirname,'app','media.js'),'utf8'),ctx);
var tmp=fs.mkdtempSync(path.join(os.tmpdir(),'b9-html5-'));
try{
 Object.keys(ctx.B9_MEDIA).forEach(function(mode){
  var d=ctx.B9_MEDIA[mode],count=50,out=[Buffer.from(frag.bytes(d.init))];
  for(var i=0;i<count;i++)out.push(Buffer.from(frag.fragment(d.chunks[i%10===5?'tone':'quiet'],i)));
  var file=path.join(tmp,mode+'.mp4');fs.writeFileSync(file,Buffer.concat(out));
  var p=JSON.parse(child.execFileSync('ffprobe',['-v','error','-show_packets','-show_streams','-of','json',file],{encoding:'utf8'}));
  p.streams.forEach(function(s){
   var tb=s.time_base.split('/').map(Number),pkts=p.packets.filter(function(x){return x.stream_index===s.index;});
   var units=Math.round(d.seconds*tb[1]/tb[0]),per=mode==='av'?(s.codec_name==='h264'?4:5):mode==='aac'?3:mode==='ac3fast'?1:2;
   assert.equal(pkts.length,count*per);
   pkts.forEach(function(x,j){assert.equal(Number(x.pts),j*units/per);assert.equal(Number(x.dts),j*units/per);});
   assert(Math.abs(Number(s.duration)-count*d.seconds)<0.001);
  });
  child.execFileSync('ffmpeg',['-v','error','-xerror','-i',file,'-f','null','-']);
  // Marker media is real signal, not just timestamps: compare center RMS
  // to a silent fragment after several fragments have been decoded.
  var pcm=child.execFileSync('ffmpeg',['-v','error','-i',file,'-map','0:a:0','-c:a','pcm_f32le','-f','f32le','-'],{maxBuffer:32*1024*1024});
  var channels=mode==='aac'?2:6,channel=mode==='aac'?0:2,frames=Math.round(d.seconds*48000);
  function rms(idx){var e=0,n=0;for(var j=frames*idx;j<frames*(idx+1);j++){
    var v=pcm.readFloatLE((j*channels+channel)*4);e+=v*v;n++;
  }return Math.sqrt(e/n);}
  assert(rms(5)>0.015,mode+' missing audible tone');
  assert(rms(2)<0.002,mode+' quiet segment too loud');
  console.log(mode+': '+count+' fragments; exact timestamps, decode and tone verified');
 });
}finally{fs.readdirSync(tmp).forEach(function(f){fs.unlinkSync(path.join(tmp,f));});fs.rmdirSync(tmp);}
