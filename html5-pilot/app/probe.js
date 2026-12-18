(function(){
'use strict';
var el=function(id){return document.getElementById(id);};
var $status=el('status'),$detail=el('detail'),$marker=el('marker'),$flash=el('flash');
var active=null,flashTimer=null,bufIndex=0,targets=[384,512,640,320,288,256],pilotOn=true,autoPulse=true,pruneOn=false;
var buttons=['ac3','pilot','auto','tone','buffer','acbon','acboff','lost','resume','stop','prune'].map(el),focusIndex=0;
function clock(){return window.performance&&performance.now?performance.now():Date.now();}
function ms(x){return Math.round(x*1000)+' ms';}
function status(s){$status.textContent=s;}
function saveState(s,note){
 try{localStorage.setItem('b9-pilot-last',s.mode+' / '+s.tag+' | tid '+(s.media.currentTime||0).toFixed(2)+' s | mål '+s.ctrl.target+' ms | '+note+' | '+(s.lastLoss||'')+' | '+(s.lastAcb||''));}catch(e){}
}
try{var previous=localStorage.getItem('b9-pilot-last');if(previous)el('last').textContent='Förra körningen: '+previous;}catch(e){}
function supports(mime){try{return window.MediaSource&&MediaSource.isTypeSupported(mime)?'JA':'NEJ';}catch(e){return 'FEL';}}
el('caps').textContent='MSE: '+(window.MediaSource?'JA':'NEJ')+' | AC3: '+supports(B9_MEDIA.ac3.mime)+' | H.264+AC3: '+supports(B9_MEDIA.av.mime)+' | AAC: '+supports(B9_MEDIA.aac.mime);
function stopped(s){return active!==s||s.failed;}
function stop(reason){
 var s=active;active=null;
 if(flashTimer!==null){clearTimeout(flashTimer);flashTimer=null;}
 $flash.className='';$flash.textContent='Knappsignal';
 if(s){
   if(s.timer!==null)clearInterval(s.timer);
   if(!s.failed)saveState(s,typeof reason==='string'?reason:'Stoppad manuellt');
   try{s.media.pause();s.media.removeAttribute('src');s.media.load();}catch(e){}
   if(s.url)URL.revokeObjectURL(s.url);
 }
 el('media').textContent='';$detail.textContent='';$marker.textContent='';status('Stoppat.');
}
function fail(s,msg){
 if(stopped(s))return;
 s.failed=true;
 if(s.timer!==null){clearInterval(s.timer);s.timer=null;}
 status('FEL: '+msg);saveState(s,'FEL: '+msg);
}
function play(s){
 if(stopped(s))return;
 try{
   s.playError=null;var p=s.media.play();
   if(p&&typeof p.catch==='function')p.catch(function(e){
     if(!stopped(s)){s.playError='Spela nekades: '+e.message+' – tryck Spela / fortsätt.';status(s.playError);}
   });
 }catch(e){s.playError='Spela: '+e.message;status(s.playError);}
}
function start(mode,tag){
 stop("Bytte testläge");
 if(!window.MediaSource){status('MediaSource saknas.');return;}
 var d=B9_MEDIA[mode],m=document.createElement(tag),now=clock(),s={media:m,mode:mode,d:d,tag:tag,ms:new MediaSource(),url:null,sb:null,next:0,pending:0,lastMarker:null,timer:null,failed:false,opened:false,initDone:false,waiting:0,started:now,ctrl:new B9Buffer(now),lastUi:0,lastSave:0,requestedPlay:false};
 s.ctrl.setManual(640,now);
 s.targetDesired=targets[bufIndex];s.nextRamp=null;s.lastPulse=now;s.pulses=0;s.losses=0;s.acbBusy=false;
 el('acbstatus').textContent='ACB: ej ändrat i denna körning';el('loss').textContent='';
 active=s;
 m.autoplay=false;m.preload='auto';m.setAttribute('playsinline','');
 if(tag==='audio')m.controls=false;
 el('media').appendChild(m);
 ['playing','waiting','stalled','pause'].forEach(function(ev){m.addEventListener(ev,function(){
  if(stopped(s))return;
  if(ev==='waiting'||ev==='stalled')s.waiting++;
  // A stale waiting/stalled DOM event is not proof of an interruption.
  s.lastEvent=ev;if(ev==='playing')status(s.tag+' / '+s.mode+' – spelar');
 });});
 m.addEventListener('error',function(){fail(s,'MediaError '+(m.error?m.error.code:'?')+' ('+s.mode+'/'+tag+')');});
 s.ms.addEventListener('sourceopen',function(){
   if(stopped(s)||s.opened)return;s.opened=true;
   // Standard codec MIME first, then generic audio/mp4 or video/mp4 in case
   // LG accepts a codec via a generic MIME even when its query says no.
   var generic=d.mime.split(';')[0],firstError='';
   try{s.sb=s.ms.addSourceBuffer(d.mime);s.mime=d.mime;}catch(e){
     firstError=e.name+': '+e.message;
     try{s.sb=s.ms.addSourceBuffer(generic);s.mime=generic+' (fallback)';}catch(e2){
       fail(s,'addSourceBuffer: '+firstError+' / '+e2.name+': '+e2.message);return;
     }
   }
   status('MSE öppnad – fyller buffert.');
   s.sb.addEventListener('error',function(){fail(s,'SourceBuffer error ('+s.mime+')');});
   s.sb.addEventListener('updateend',function(){if(stopped(s))return;s.initDone=true;pump(s);});
   try{s.sb.appendBuffer(B9_FRAG.bytes(d.init));}catch(e){fail(s,'init: '+e.message);return;}
 });
 s.ms.addEventListener('sourceclose',function(){if(!stopped(s))fail(s,'MediaSource stängdes');});
 s.url=URL.createObjectURL(s.ms);m.src=s.url;
 status('Öppnar '+tag+' / '+mode+' ...');
 s.timer=setInterval(function(){tick(s);},8);
 s.requestedPlay=true;play(s);
}
function pump(s){
 if(stopped(s)||!s.sb||!s.initDone||s.sb.updating||s.ms.readyState!=='open')return;
 var m=s.media,d=s.d,ct=m.currentTime||0;
 // Only one append in flight. Bound submitted future timeline even if
 // playback stalls; never keep feeding into a hung native player.
 var target=s.ctrl.target/1000,submitted=s.next*d.seconds-ct;
 try{
  // Never prune history when the queue is already running short. Remove
  // only behind the playhead, after the next-fragment target is reached.
  if(submitted>=target-0.0001){
    if(pruneOn&&s.sb.buffered.length&&ct-s.sb.buffered.start(0)>12&&
       s.sb.buffered.end(s.sb.buffered.length-1)-ct>=Math.max(0.128,d.seconds*2)){
      s.sb.remove(s.sb.buffered.start(0),ct-4);
    }
    return;
  }
  var isTone=s.pending>0,idx=s.next;
  if(isTone&&s.pending===s.markerCount&&s.lastMarker){
    s.lastMarker.pts=idx*d.seconds;s.lastMarker.sent=clock();
  }
  var variant=pilotOn?(isTone?'pilot_tone':'pilot'):(isTone?'tone':'quiet');
  s.sb.appendBuffer(B9_FRAG.fragment(d.chunks[variant],idx));
  s.next++;
  if(isTone)s.pending--;
 }catch(e){fail(s,'append/remove: '+e.name+' '+e.message);}
}
function tick(s){
 if(stopped(s))return;
 var m=s.media,t=m.currentTime||0,marker=s.lastMarker,now=clock();
 // Bound this diagnostic to 120 seconds even when history is retained.
 if(s.next*s.d.seconds>=120||now-s.started>=130000){stop('Testgräns 120 s');status('Test klart (120 s). Starta igen för nytt test.');return;}
 s.ctrl.observe(t,now,s.requestedPlay&&!m.paused);
 // Begin at 640 ms even if a small drift target was chosen. Reduce
 // gradually once the stream has actually advanced by half a second.
 if(t>=0.5&&!m.paused){
   if(s.nextRamp===null)s.nextRamp=now+500;
   if(s.ctrl.target<s.targetDesired)s.ctrl.setManual(s.targetDesired,now);
   else if(now>=s.nextRamp&&s.ctrl.target>s.targetDesired){
     s.ctrl.setManual(Math.max(s.targetDesired,s.ctrl.target-32),now);
     s.nextRamp=now+500;
   }
 }
 // Automatic 2-second markers on the wall clock, with no overlapping requests.
 if(autoPulse&&t>=1&&!s.pending&&now-s.lastPulse>=2000)tone(true);
 var ahead=0;
 try{if(m.buffered.length)ahead=Math.max(0,m.buffered.end(m.buffered.length-1)-t);}catch(e){}
 if(now-s.lastUi>100){
   s.lastUi=now;
   var progressing=s.ctrl.started&&!m.paused&&now-s.ctrl.lastProgress<350;
   status(s.playError||(s.tag+' / '+s.mode+' – '+(m.paused?'pausad':progressing?'spelar':s.ctrl.started?'väntar':'startar')+' | mål '+s.ctrl.target+' ms'));
   $detail.textContent='Tid '+t.toFixed(2)+' s | buffert '+ms(ahead)+' | mål '+s.ctrl.target+' ms | driftmål '+s.targetDesired+' ms | pulser '+s.pulses+' | skickat '+s.next+' | klockstopp '+s.ctrl.stalls+' | events '+s.waiting+' | '+(s.mime||'öppnar');
 }
 if(now-s.lastSave>1000){s.lastSave=now;saveState(s,'buffert '+ms(ahead)+' | klockstopp '+s.ctrl.stalls+' | '+(s.lastEvent||'init'));}
 if(marker&&typeof marker.pts==='number'){
  if(marker.crossed===null&&t>=marker.pts)marker.crossed=clock()-marker.click;
  $marker.textContent='Testton: skickad efter '+Math.round(marker.sent-marker.click)+' ms, medieklocka '+(marker.crossed===null?'väntar':Math.round(marker.crossed)+' ms')+' (ej högtalarlatens).';
 }
 if(!s.opened&&clock()-s.started>6000){fail(s,'MediaSource öppnades inte inom 6 s');return;}
 pump(s);
}
function tone(auto){
 var s=active;if(!s||s.failed||!s.sb||!s.initDone){status('Starta en MSE-ström först.');return;}
 if(s.pending){if(auto!==true)status('Vänta tills förra testtonen skickats.');return;}
 if(s.media.currentTime<0.08){status('Strömmen har inte börjat rulla – testa större målbuffert eller Spela / fortsätt.');return;}
 s.lastMarker={click:clock(),crossed:null};s.markerCount=2;s.pending=s.markerCount;s.lastPulse=clock();s.pulses++;
 $marker.textContent='Testton begärd ...';
 if(flashTimer!==null)clearTimeout(flashTimer);
 $flash.className='on';$flash.textContent='NU!';
 flashTimer=setTimeout(function(){$flash.className='';$flash.textContent='Knappsignal';flashTimer=null;},180);
 pump(s);
}
function acb(on){
 var s=active;
 if(!s||s.failed||s.media.currentTime<0.08){el('acbstatus').textContent='ACB: starta strömmen först';return;}
 if(s.acbBusy)return;
 s.acbBusy=true;el('acbstatus').textContent='ACB: begär '+(on?'på':'av')+' ...';
 B9Acb.apply(on,function(){return !stopped(s);},function(err,id){
   if(stopped(s))return;s.acbBusy=false;
   el('acbstatus').textContent=err?'ACB nekad: '+err.message+' (använd SSH vid behov)':'ACB '+(on?'PÅ':'AV')+' accepterat | '+id;
   s.lastAcb=el('acbstatus').textContent;saveState(s,s.lastAcb);
 });
}
el('ac3').onclick=function(){start('ac3','audio');};
el('pilot').onclick=function(){pilotOn=!pilotOn;this.textContent='Pilot: '+(pilotOn?'på':'av');};
el('auto').onclick=function(){autoPulse=!autoPulse;this.textContent='Autopuls: '+(autoPulse?'på':'av');};
el('tone').onclick=function(){tone(false);};
el('buffer').onclick=function(){
 bufIndex=(bufIndex+1)%targets.length;var v=targets[bufIndex];this.textContent='Driftbuffert: '+v+' ms';
 if(active&&!active.failed){active.targetDesired=v;if(active.media.currentTime>=0.5&&v>active.ctrl.target)active.ctrl.setManual(v,clock());pump(active);}
};
el('acbon').onclick=function(){acb(true);};el('acboff').onclick=function(){acb(false);};
el('lost').onclick=function(){
 var s=active;if(!s)return;s.losses++;
 var msg='Ljud borta #'+s.losses+' vid '+(s.media.currentTime||0).toFixed(2)+' s, mål '+s.ctrl.target+' ms, pulser '+s.pulses+' | pilot '+(pilotOn?'på':'av');
 s.lastLoss=msg;el('loss').textContent=msg;saveState(s,msg);
};
el('resume').onclick=function(){if(active){active.requestedPlay=true;play(active);}};
el('stop').onclick=stop;
el('prune').onclick=function(){pruneOn=!pruneOn;this.textContent='Rensa historik: '+(pruneOn?'på':'av');};
buttons.forEach(function(b,i){b.onfocus=function(){focusIndex=i;};});
document.addEventListener('keydown',function(e){
 var k=e.keyCode;
 if(k===37||k===39)focusIndex=(focusIndex+(k===37?buttons.length-1:1))%buttons.length;
 else if(k===38||k===40)focusIndex=(focusIndex+(k===40?5:-5)+buttons.length)%buttons.length;
 else if(k===13){if(!e.repeat)buttons[focusIndex].click();e.preventDefault();return;}
 else if(k===413){stop();e.preventDefault();return;}else return;
 buttons[focusIndex].focus();e.preventDefault();
});
window.addEventListener('pagehide',function(){stop('App stängdes');});
buttons[0].focus();
})();
