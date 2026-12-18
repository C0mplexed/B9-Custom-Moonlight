/* Adaptive queue target. Observe media-clock progress, not the ambiguous
 * stalled event; the physical audio path is not measurable here. ES5. */
(function(root){
'use strict';
function Controller(now){
 this.target=640;this.floor=256;this.max=1280;this.stalls=0;
 this.started=false;this.lastMedia=0;this.lastProgress=now;this.inStall=false;this.lastRecovery=now;
 this.nextDown=now+1800;this.nextStartup=now+2500;this.manual=null;
}
Controller.prototype.setManual=function(value,now){
 this.manual=value;
 if(value!==null)this.target=value;
 else{this.target=640;this.floor=256;this.nextDown=now+1800;this.nextStartup=now+2500;this.lastProgress=now;this.inStall=false;}
};
Controller.prototype.observe=function(media,now,running){
 if(media>this.lastMedia+0.001){
  this.lastMedia=media;this.lastProgress=now;this.inStall=false;
  if(!this.started){this.started=true;this.nextDown=now+1800;}
 }
 if(!running){this.lastProgress=now;return;}
 if(!this.started){
  if(this.manual===null&&now>=this.nextStartup){this.target=Math.min(this.max,this.target+128);this.nextStartup=now+2500;}
  return;
 }
 if(now-this.lastProgress>=350){
  if(!this.inStall){
    this.inStall=true;this.stalls++;
    if(this.manual===null){
      this.floor=Math.min(768,Math.max(this.floor,this.target+32));
      this.target=Math.min(this.max,Math.max(this.floor,this.target+128));
    }
    this.lastRecovery=now;
  }else if(this.manual===null&&now-this.lastRecovery>=1000){
    this.target=Math.min(this.max,this.target+128);this.lastRecovery=now;
  }
  this.nextDown=now+5000;return;
 }
 if(this.manual===null&&now>=this.nextDown&&now-this.lastProgress<200&&this.target>this.floor){
   this.target=Math.max(this.floor,this.target-32);this.nextDown=now+1000;
 }
};
if(typeof module==='object'&&module.exports)module.exports=Controller;else root.B9Buffer=Controller;
})(this);
