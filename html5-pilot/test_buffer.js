const assert=require('assert'),C=require('./app/buffer');
let c=new C(0),time=0,now=0;
function advance(duration){
  const end=now+duration;
  while(now<end){now+=20;time+=0.020;c.observe(time,now,true);}
}
assert.equal(c.target,640);advance(16000);assert.equal(c.target,256);assert.equal(c.stalls,0);
for(let i=0;i<30;i++){now+=20;c.observe(time,now,true);}
assert.equal(c.stalls,1);assert.equal(c.floor,288);assert.equal(c.target,384);
advance(12000);assert.equal(c.target,288);assert.equal(c.stalls,1);
c.setManual(192,now);
for(let i=0;i<30;i++){now+=20;c.observe(time,now,true);}
assert.equal(c.target,192);assert.equal(c.stalls,2);
advance(3000);assert.equal(c.target,192);
c.setManual(null,now);assert.equal(c.target,640);
let start=new C(0);start.observe(0,2600,true);assert.equal(start.target,768);
start.observe(0,5200,true);assert.equal(start.target,896);
console.log('Adaptive buffer ramp, clock-stall recovery, floor and manual mode passed');
