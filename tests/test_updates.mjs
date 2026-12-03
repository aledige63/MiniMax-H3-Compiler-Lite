import assert from 'node:assert/strict';
import test from 'node:test';
import {createUpdates} from '../app/static/updates.js';
import {setUiLanguage} from '../app/static/i18n.js';

function fixture(){
 const nodes=new Map(),calls=[],timers=[],frozen=[],order=[];
 const $=id=>{if(!nodes.has(id))nodes.set(id,{textContent:'',disabled:false,hidden:false,open:false,events:{},
   classList:{toggle(){}},addEventListener(k,fn){this.events[k]=fn;},showModal(){this.open=true;},close(){this.open=false;}});return nodes.get(id);};
 const f={calls,timers,frozen,order,$,reloads:0,approved:true,saveError:null,
 state:{current_version:'1.5.0',managed:true,can_install:true,local:true,busy:false,phase:'idle',message:'idle',error:'',offer:null}};
 f.request=async(path,options)=>{calls.push({path,body:options?.body&&JSON.parse(options.body)});
  if(path.endsWith('/check'))return {...f.state,offer:{version:'1.5.1',offer_id:'offer',notes:'<script>plain notes</script>'}};
  if(path.endsWith('/install')){assert.equal($('update-progress').open,true);order.push('install');return {...f.state,busy:true,phase:'preparing'};}
  return f.state;};
 f.api=createUpdates({getElementById:$},{request:(...args)=>f.request(...args),commandId:()=> 'command',
  prepare:async()=>{order.push('save');if(f.saveError)throw new Error(f.saveError);},confirm:async()=>{order.push('confirm');return f.approved;},
  freeze:v=>frozen.push(v),reload:()=>f.reloads++,schedule:fn=>timers.push(fn)});
 return f;
}

test('loading updates reads status only; check is explicit and notes stay plain text',async()=>{
 const f=fixture();await f.api.load();assert.deepEqual(f.calls.map(c=>c.path),['/api/updates/status']);
 await f.api.check();assert.equal(f.calls[1].path,'/api/updates/check');assert.equal(f.$('update-install').hidden,false);
 assert.equal(f.$('update-notes-text').textContent,'<script>plain notes</script>');assert.equal(f.order.length,0);
});

test('cancelling never saves, downloads or restarts; failed saving aborts installation',async()=>{
 const f=fixture();await f.api.load();await f.api.check();f.approved=false;await f.api.install();
 assert.deepEqual(f.order,['confirm']);assert.equal(f.calls.filter(c=>c.path.endsWith('/install')).length,0);
 f.order.length=0;f.approved=true;f.saveError='Unresolved reference conflict';await f.api.install();
 assert.deepEqual(f.order,['confirm','save']);assert.equal(f.calls.filter(c=>c.path.endsWith('/install')).length,0);
 assert.equal(f.$('update-status').textContent,'Unresolved reference conflict');assert.equal(f.$('update-progress').open,false);
});

test('saving precedes install; progress prevents editing and reload waits for confirmed completion',async()=>{
 const f=fixture();await f.api.load();await f.api.check();await f.api.install();
 assert.deepEqual(f.order,['confirm','save','install']);assert.equal(f.$('update-progress').open,true);assert.equal(f.reloads,0);
 assert.deepEqual(f.frozen,[true]);let prevented=false;f.$('update-progress').events.cancel({preventDefault(){prevented=true;}});assert.equal(prevented,true);
 f.state={...f.state,current_version:'1.5.1',busy:false,phase:'complete'};await f.timers.shift()();assert.equal(f.reloads,1);
});

test('an offline restart is polled without repeating install; failed startup recovery reloads old version',async()=>{
 const f=fixture();await f.api.load();await f.api.check();await f.api.install();
 const request=f.request;f.request=async()=>{throw new Error('offline');};await f.timers.shift()();assert.equal(f.reloads,0);
 f.request=request;f.state={...f.state,phase:'failed',message:'update_failed'};await f.timers.shift()();assert.equal(f.reloads,1);
 assert.equal(f.calls.filter(c=>c.path.endsWith('/install')).length,1);
});

test('a lost install response is reconciled from status instead of sending a second command',async()=>{
 const f=fixture();await f.api.load();await f.api.check();const request=f.request;
 f.request=async(path,options)=>{if(path.endsWith('/install')){f.calls.push({path});f.state={...f.state,phase:'restart',busy:true};throw new Error('response lost');}return request(path,options);};
 await f.api.install();assert.equal(f.$('update-progress').open,true);assert.equal(f.calls.filter(c=>c.path.endsWith('/install')).length,1);
});

test('LAN and unmanaged sources explain the unavailable action and cannot send install',async()=>{
 for(const extra of [{local:false,can_install:false},{managed:false,can_install:false}]){
  const f=fixture();f.state={...f.state,...extra};await f.api.load();await f.api.check();await f.api.install();
  assert.equal(f.calls.filter(c=>c.path.endsWith('/install')).length,0);assert.equal(f.$('update-install').disabled,true);
  assert.ok(f.$('update-help').textContent.length>15);
 }
});

test('check errors remain visible; English renders the update controls',async()=>{
 const f=fixture();await f.api.load();f.request=async()=>{throw new Error('Network failed');};await f.api.check();
 assert.equal(f.$('update-status').textContent,'Network failed');assert.equal(f.$('update-check').disabled,false);
 setUiLanguage('en');try{f.api.render();assert.match(f.$('update-version').textContent,/Installed version/);}finally{setUiLanguage('it');}
});
