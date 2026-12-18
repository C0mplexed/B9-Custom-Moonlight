(function(){
'use strict';
var el=function(id){return document.getElementById(id);};
var $status=el('status'),$detail=el('detail'),$marker=el('marker'),$flash=el('flash');
var active=null,flashTimer=null,bufIndex=0,targets=[0.320,0.640,1.280,0.192];
var buttons=['ac3','ac3video','av','aac','tone','buffer','resume','stop'].map(el),focusIndex=0;
function clock(){return window.performance&&performance.now?performance.now():Date.now();}
function ms(x){return Math.round(x*1000)+' ms';}
function status(s){$status.textContent=s;}
function supports(mime){try{return window.MediaSource&&MediaSource.isTypeSupported(mime)?'JA':'NEJ';}catch(e){return 'FEL';}}
el('caps').textContent='MSE: '+(window.MediaSource?'JA':'NEJ')+' | AC3: '+supports(B9_MEDIA.ac3.mime)+' | H.264+AC3: '+supports(B9_MEDIA.av.mime)+' | AAC: '+supports(B9_MEDIA.aac.mime);
function stopped(s){return active!==s||s.failed;}
function stop(){
 var s=active;active=null;
 if(flashTimer!==null){clearTimeout(flashTimer);flashTimer=null;}
 $flash.className='';$flash.textContent='Knappsignal';
 if(s){
   if(s.timer!==null)clearInterval(s.timer);
   try{s.media.pause();s.media.removeAttribute('src');s.media.load();}catch(e){}
   if(s.url)URL.revokeObjectURL(s.url);
 }
 el('media').textContent='';$detail.textContent='';$marker.textContent='';status('Stoppat.');
}
function fail(s,msg){
 if(stopped(s))return;
 s.failed=true;
 if(s.timer!==null){clearInterval(s.timer);s.timer=null;}
 status('FEL: '+msg);
}
function play(s){
 if(stopped(s))return;
 try{
   var p=s.media.play();
   if(p&&typeof p.catch==='function')p.catch(function(e){
     if(!stopped(s))status('Spela nekades: '+e.message+' – tryck Spela / fortsätt.');
   });
 }catch(e){status('Spela: '+e.message);}
}
function start(mode,tag){
 stop();
 if(!window.MediaSource){status('MediaSource saknas.');return;}
 var d=B9_MEDIA[mode],m=document.createElement(tag),s={media:m,mode:mode,d:d,tag:tag,ms:new MediaSource(),url:null,sb:null,next:0,pending:0,lastMarker:null,timer:null,failed:false,opened:false,initDone:false,waiting:0,started:clock()};
 active=s;
 m.autoplay=false;m.preload='auto';m.setAttribute('playsinline','');
 if(tag==='audio')m.controls=false;
 el('media').appendChild(m);
 ['playing','waiting','stalled','pause'].forEach(function(ev){m.addEventListener(ev,function(){
  if(stopped(s))return;
  if(ev==='waiting'||ev==='stalled')s.waiting++;
  status(s.tag+' / '+s.mode+' – '+(ev==='playing'?'spelar':ev));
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
 s.timer=setInterval(function(){tick(s);},20);
 play(s);
}
function pump(s){
 if(stopped(s)||!s.sb||!s.initDone||s.sb.updating||s.ms.readyState!=='open')return;
 var m=s.media,d=s.d,ct=m.currentTime||0;
 // Only one append in flight. Bound submitted future timeline even if
 // playback stalls; never keep feeding into a hung native player.
 if(s.next*d.seconds-ct>=targets[bufIndex]-0.0001)return;
 try{
  // Discard played history, retaining 3 seconds. No removal in front of playhead.
  if(s.sb.buffered.length&&ct-s.sb.buffered.start(0)>8){
    s.sb.remove(s.sb.buffered.start(0),ct-3);return;
  }
  var isTone=s.pending>0,idx=s.next;
  if(isTone&&s.pending===s.markerCount&&s.lastMarker){
    s.lastMarker.pts=idx*d.seconds;s.lastMarker.sent=clock();
  }
  s.sb.appendBuffer(B9_FRAG.fragment(d.chunks[isTone?'tone':'quiet'],idx));
  s.next++;
  if(isTone)s.pending--;
 }catch(e){fail(s,'append/remove: '+e.name+' '+e.message);}
}
function tick(s){
 if(stopped(s))return;
 var m=s.media,t=m.currentTime||0,marker=s.lastMarker;
 var ahead=0;
 try{if(m.buffered.length)ahead=Math.max(0,m.buffered.end(m.buffered.length-1)-t);}catch(e){}
 $detail.textContent='Medietid '+t.toFixed(2)+' s | buffert '+ms(ahead)+' | skickat '+s.next+' fragment | väntat '+s.waiting+' gånger | '+(s.mime||'öppnar');
 if(marker&&typeof marker.pts==='number'){
  if(marker.crossed===null&&t>=marker.pts)marker.crossed=clock()-marker.click;
  $marker.textContent='Testton: skickad efter '+Math.round(marker.sent-marker.click)+' ms, medieklocka '+(marker.crossed===null?'väntar':Math.round(marker.crossed)+' ms')+' (ej högtalarlatens).';
 }
 if(!s.opened&&clock()-s.started>6000){fail(s,'MediaSource öppnades inte inom 6 s');return;}
 pump(s);
}
function tone(){
 var s=active;if(!s||s.failed||!s.sb||!s.initDone){status('Starta en MSE-ström först.');return;}
 if(s.pending){status('Vänta tills förra testtonen skickats.');return;}
 if(s.media.currentTime<0.08){status('Strömmen har inte börjat rulla – testa större målbuffert eller Spela / fortsätt.');return;}
 s.lastMarker={click:clock(),crossed:null};s.markerCount=s.d.audio?2:1;s.pending=s.markerCount;
 $marker.textContent='Testton begärd ...';
 if(flashTimer!==null)clearTimeout(flashTimer);
 $flash.className='on';$flash.textContent='NU!';
 flashTimer=setTimeout(function(){$flash.className='';$flash.textContent='Knappsignal';flashTimer=null;},180);
 pump(s);
}
el('ac3').onclick=function(){start('ac3','audio');};
el('ac3video').onclick=function(){start('ac3','video');};
el('av').onclick=function(){start('av','video');};
el('aac').onclick=function(){start('aac','audio');};
el('tone').onclick=tone;
el('buffer').onclick=function(){bufIndex=(bufIndex+1)%targets.length;this.textContent='Målbuffert: '+ms(targets[bufIndex]);if(active)pump(active);};
el('resume').onclick=function(){if(active)play(active);};
el('stop').onclick=stop;
buttons.forEach(function(b,i){b.onfocus=function(){focusIndex=i;};});
document.addEventListener('keydown',function(e){
 var k=e.keyCode;
 if(k===37||k===39)focusIndex=(focusIndex+(k===37?7:1))%8;
 else if(k===38||k===40)focusIndex=(focusIndex+4)%8;
 else if(k===13){if(!e.repeat)buttons[focusIndex].click();e.preventDefault();return;}
 else if(k===413){stop();e.preventDefault();return;}else return;
 buttons[focusIndex].focus();e.preventDefault();
});
window.addEventListener('pagehide',stop);
buttons[0].focus();
})();
