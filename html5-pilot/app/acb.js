/* Only the current app's unique, foreground audio media pipeline may be
 * targeted; the service may reject unsigned web-app requests. */
(function(root){
'use strict';
var appId='com.b9custom.html5probe.pilot';
function select(pipelines){
 if(!Array.isArray(pipelines))throw Error('Oväntat pipelinesvar');
 var p=pipelines.filter(function(x){
  return x&&x.type==='media'&&x.is_foreground===true&&
         (x.currentAppId===appId||x.appId===appId)&&
         Array.isArray(x.resource)&&x.resource.some(function(r){return r&&r.resource==='ADEC';});
 });
 if(p.length!==1)throw Error('Aktiva egna ljudpipelines: '+p.length);
 if(!/^[A-Za-z0-9_-]+$/.test(p[0].id))throw Error('Ogiltigt pipeline-ID');
 return p[0].id;
}
function request(uri,payload,callback){
 if(typeof PalmServiceBridge!=='function'){callback(Error('PalmServiceBridge saknas'));return;}
 var bridge,done=false,timer;
 function complete(err,res){
  if(done)return;done=true;clearTimeout(timer);
  try{if(bridge&&typeof bridge.cancel==='function')bridge.cancel();}catch(e){}
  callback(err,res);
 }
 try{
  bridge=new PalmServiceBridge();
  bridge.onservicecallback=function(raw){try{complete(null,JSON.parse(raw));}catch(e){complete(e);}};
  timer=setTimeout(function(){complete(Error('Luna-anrop timeout'));},4000);
  bridge.call(uri,JSON.stringify(payload));
 }catch(e){complete(e);}
}
function apply(on,stillCurrent,cb){
 request('luna://com.webos.media/getActivePipelines',{},function(e,result){
  if(e){cb(e);return;}
  if(!stillCurrent()){cb(Error('Testströmmen byttes'));return;}
  var id;try{id=select(result);}catch(e2){cb(e2);return;}
  request('luna://com.webos.service.acb/setLowDelayMode',{appId:appId,pipelineId:id,lowDelayMode:!!on,forced:false},function(err,reply){
   if(err){cb(err);return;}
   if(!reply||reply.returnValue!==true){cb(Error(JSON.stringify(reply)),id);return;}
   cb(null,id,reply);
  });
 });
}
var api={appId:appId,select:select,apply:apply};
if(typeof module==='object'&&module.exports)module.exports=api;else root.B9Acb=api;
})(this);
