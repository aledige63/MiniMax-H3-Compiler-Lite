import assert from 'node:assert/strict';
import test from 'node:test';
import {createServerControl} from '../app/static/server-control.js';
import {setUiLanguage} from '../app/static/i18n.js';

function fixture(){
 const nodes=new Map(),calls=[],timers=[],order=[];
 const $=id=>{if(!nodes.has(id))nodes.set(id,{textContent:'',disabled:false,hidden:false,open:false,events:{},
   addEventListener(k,fn){this.events[k]=fn;},showModal(){this.open=true;},close(){this.open=false;}});return nodes.get(id);};
 const f={calls,timers,order,$,reloads:0,approved:true,saveError:null,
 state:{instance_id:'first',available:true,busy:false,restarting:false}};
 f.request=async(path,options)=>{calls.push({path,body:options?.body&&JSON.parse(options.body)});
  if(path.endsWith('/restart')){assert.equal($('restart-progress').open,true);order.push('restart');return {...f.state,restarting:true};}
  return f.state;};
 f.api=createServerControl({getElementById:$},{request:(...args)=>f.request(...args),commandId:()=> 'command',
  prepare:async()=>{order.push('save');if(f.saveError)throw new Error(f.saveError);},confirm:async()=>{order.push('confirm');return f.approved;},
  freeze:v=>order.push(v?'freeze':'unfreeze'),reload:()=>f.reloads++,schedule:fn=>timers.push(fn)});
 return f;
}

test('loading is read-only; cancelling and save errors never post a restart',async()=>{
 const f=fixture();await f.api.load();assert.deepEqual(f.calls.map(c=>c.path),['/api/server/status']);
 f.approved=false;await f.api.restart();assert.deepEqual(f.order,['confirm']);
 f.approved=true;f.saveError='Save conflict';await f.api.restart();
 assert.equal(f.calls.filter(c=>c.path.endsWith('/restart')).length,0);
 assert.equal(f.$('restart-status').textContent,'Save conflict');assert.equal(f.$('restart-progress').open,false);
});

test('save and editor freeze precede restart; reconnect requires a new instance',async()=>{
 const f=fixture();await f.api.load();await f.api.restart();
 assert.deepEqual(f.order,['confirm','save','freeze','restart']);
 const post=f.calls.find(c=>c.path.endsWith('/restart'));
 assert.deepEqual(post.body,{command_id:'command',instance_id:'first',confirmed:true});
 await f.timers.shift()();assert.equal(f.reloads,0);
 f.state={...f.state,instance_id:'second'};await f.timers.shift()();assert.equal(f.reloads,1);
});

test('lost response never repeats restart; offline polling recovers',async()=>{
 const f=fixture();const request=f.request;let offline=false;
 f.request=async(path,options)=>{if(options){await request(path,options);offline=true;throw new Error('lost');}if(offline)throw new Error('offline');return request(path,options);};
 await f.api.restart();await f.timers.shift()();assert.equal(f.reloads,0);
 offline=false;f.state={...f.state,instance_id:'second'};await f.timers.shift()();assert.equal(f.reloads,1);
 assert.equal(f.calls.filter(c=>c.path.endsWith('/restart')).length,1);
});

test('definitive rejection releases editor; no cancellation or retry POST during restart',async()=>{
 const f=fixture();const request=f.request;
 f.request=async(path,options)=>{if(options)throw Object.assign(new Error('Jobs active'),{status:409});return request(path,options);};
 await f.api.restart();assert.equal(f.$('restart-progress').open,false);assert.equal(f.$('restart-status').textContent,'Jobs active');
 f.request=request;await f.api.restart();let prevented=false;
 f.$('restart-progress').events.cancel({preventDefault(){prevented=true;}});assert.equal(prevented,true);
 await f.api.restart();assert.equal(f.calls.filter(c=>c.path.endsWith('/restart')).length,1);
});

test('busy and unsupported runtimes cannot restart; timeout offers retry and close',async()=>{
 for(const extra of [{busy:true},{available:false},{restarting:true}]){
  const f=fixture();f.state={...f.state,...extra};await f.api.load();await f.api.restart();
  assert.equal(f.calls.filter(c=>c.path.endsWith('/restart')).length,0);assert.equal(f.$('server-restart').disabled,true);
 }
 const f=fixture();await f.api.restart();for(let i=0;i<60;i++)await f.timers.shift()();
 assert.equal(f.$('restart-reconnect').hidden,false);assert.equal(f.$('restart-close').hidden,false);
 assert.match(f.$('restart-progress-text').textContent,/indirizzo IP/);
 await f.$('restart-reconnect').onclick();assert.equal(f.calls.filter(c=>c.path.endsWith('/restart')).length,1);
 f.$('restart-close').onclick();assert.equal(f.$('restart-progress').open,false);
});

test('English restart help is available',async()=>{
 const f=fixture();setUiLanguage('en');try{await f.api.load();assert.match(f.$('restart-help').textContent,/Restart/);}finally{setUiLanguage('it');}
});

test('closing a timed-out attempt prevents a late poll from reloading new edits',async()=>{
 const f=fixture();await f.api.restart();for(let i=0;i<60;i++)await f.timers.shift()();
 let resolve;f.request=()=>new Promise(r=>resolve=r);
 const pending=f.$('restart-reconnect').onclick();
 f.$('restart-close').onclick();resolve({...f.state,instance_id:'second'});await pending;
 assert.equal(f.reloads,0);
});
