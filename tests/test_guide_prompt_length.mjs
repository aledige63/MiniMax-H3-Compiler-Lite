import {stageProps} from '../app/static/stage-props.js';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
import test from 'node:test';
import {diagnostic,setUiLanguage,t,tr} from '../app/static/i18n.js';

const source=readFileSync(new URL('../app/static/app.js',import.meta.url),'utf8');
const directionOptions=JSON.parse(readFileSync(new URL('../app/static/direction-options.json',import.meta.url),'utf8'));
const controls=source.slice(source.indexOf('function guideControls('),source.indexOf('function finalizedScene('));
const field=source.slice(source.indexOf('function field('),source.indexOf('function selectField('));
class Node {
  constructor(tag,className='',text=''){Object.assign(this,{tag,className,textContent:text,children:[],attributes:{},events:{}});}
  append(...nodes){this.children.push(...nodes);}
  setAttribute(key,value){this.attributes[key]=value;}
  addEventListener(key,callback){this.events[key]=callback;}
  querySelector(tag){return this.children.find(n=>n.tag===tag)||this.children.map(n=>n.querySelector(tag)).find(Boolean);}
}
function render(prompt,kind='video'){
  const ref={slot:1,role:kind==='video'?'camera':'style',guidance:{enabled:true,mappings:[],prompt_en:prompt}};
  const calls={invalidated:0,dirty:0};
  const context={ref,kind,t,tr,Array,directionOptions,stageProps,draft:{stage_imports:[]},el:(...args)=>new Node(...args),document:{createElement:tag=>new Node(tag)},
    checkbox:()=>new Node('label'),invalidate:()=>calls.invalidated++,markDraft:()=>calls.dirty++,renderTokens(){}};
  const body=vm.runInNewContext(field+controls+';guideControls(ref,kind,invalidate)',context);
  return {ref,calls,input:body.querySelector('textarea'),counter:body.children.find(n=>n.className.includes('guide-prompt-counter'))};
}
test('a saved oversized Video or Picture guide stays intact and its warning clears while editing',()=>{
  for(const kind of ['video','picture']){
    const text='x'.repeat(10012),view=render(text,kind);
    assert.match(view.counter.textContent,/10012 \/ 10000 caratteri · limite del Compiler/);
    assert.match(view.counter.textContent,/Limite superato/);
    assert.equal(view.input.attributes['aria-invalid'],'true');
    assert.equal(view.input.value,text);assert.equal(view.ref.guidance.prompt_en,text);
    assert.equal(view.calls.dirty,0);
    view.input.value='Opening: the mapped subject enters later.\nKeep this line exactly.';
    view.input.events.input();
    assert.equal(view.ref.guidance.prompt_en,view.input.value);
    assert.equal(view.input.attributes['aria-invalid'],'false');
    assert.doesNotMatch(view.counter.textContent,/Limite superato/);
    assert.equal(view.calls.invalidated,1);assert.equal(view.calls.dirty,1);
  }
});
test('the counter uses Unicode characters like the backend and has English diagnostics',()=>{
  setUiLanguage('en');
  try{
    const view=render('x'.repeat(9999)+'😀');
    assert.equal(view.counter.textContent,'10000 / 10000 characters · Compiler limit');
    assert.equal(view.input.attributes['aria-invalid'],'false');
    view.input.value+='😀';view.input.events.input();
    assert.match(view.counter.textContent,/10001 \/ 10000 characters/);
    assert.match(view.counter.textContent,/Limit exceeded/);
    assert.equal(diagnostic('Video 1 · New guide.mp4 — «Prompt guida · inglese» può contenere al massimo 10000 caratteri.'),
      'Video 1 · New guide.mp4 — “Guide prompt · English” can contain at most 10000 characters.');
  }finally{setUiLanguage('it');}
});
