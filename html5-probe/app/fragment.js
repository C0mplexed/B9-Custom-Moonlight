/* MP4 fragment retiming, ES5; usable in browser and in Node validation. */
(function(root){
  'use strict';
  function bytes(s) {
    var raw=typeof atob==='function'?atob(s):Buffer.from(s,'base64').toString('binary');
    var out=new Uint8Array(raw.length);
    for(var i=0;i<raw.length;i++)out[i]=raw.charCodeAt(i);
    return out;
  }
  function fragment(chunk,index) {
    if(index<0||index>=4294967294||Math.floor(index)!==index)throw Error('invalid fragment index');
    var out=bytes(chunk.data),view=new DataView(out.buffer);
    view.setUint32(chunk.seq,index+1);
    chunk.times.forEach(function(t){
      var v=index*t.step;
      if(t.width===8){
        view.setUint32(t.offset,Math.floor(v/4294967296));
        view.setUint32(t.offset+4,v%4294967296);
      }else{
        if(v>=4294967296)throw Error('32-bit timestamp overflow');
        view.setUint32(t.offset,v);
      }
    });
    return out;
  }
  var api={bytes:bytes,fragment:fragment};
  if(typeof module==='object'&&module.exports)module.exports=api;else root.B9_FRAG=api;
})(this);
