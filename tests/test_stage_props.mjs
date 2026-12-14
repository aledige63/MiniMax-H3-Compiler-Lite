import assert from 'node:assert/strict';
import test from 'node:test';
import {stageProps,environmentPictures,propPictureIds,createPropsEditor,setEnvironmentLayout} from '../app/static/stage-props.js';
import {visibleReferenceTokens} from '../app/static/reference-menu.js';

const declaration="The white box represents a sofa in the final scene (about 1.8 m long, 0.80 m wide and 0.44 m tall). Replace it with the intended sofa, consistent with the scene's visual style; do not reproduce the white box.";
test('legacy prop metadata is recovered only for imported references without changing the guide',()=>{
  const ref={id:'g',guidance:{prompt_en:declaration+'\nThe sofa represented by the white box is additional to the environment supplied by separate references.'}};
  const before=structuredClone(ref);assert.deepEqual(stageProps(ref,{stage_imports:[]}),[]);
  const props=stageProps(ref,{stage_imports:[{references:{a:{reference_id:'g'}}}]});
  assert.equal(props[0].name,'sofa');assert.equal(props[0].relation,'additional');assert.deepEqual(ref,before);
});
test('one photo has one layout choice across props, without affecting other backgrounds',()=>{
  const props=[{relation:'existing',source_picture_id:'room'},{relation:'existing',source_picture_id:'room'},{relation:'existing',source_picture_id:'other'}];
  setEnvironmentLayout(props,'room','adapt_to_stage');
  assert.equal(props[0].environment_layout,'adapt_to_stage');assert.equal(props[1].environment_layout,'adapt_to_stage');assert.equal(props[2].environment_layout,undefined);
  setEnvironmentLayout(props,'room','');assert.equal(Object.hasOwn(props[0],'environment_layout'),false);
});
test('popup adaptation stays private until Apply and changing the background clears it',()=>{
  const props=[{name:'sofa',shape:'the box',relation:'existing',source_picture_id:'room'}],controls=[];
  const input={pictures:[{id:'room',name:'Room',slot:4,role:'environment'}]};
  const editor=createPropsEditor({props,input,el:(...a)=>new Node(...a),field:()=>new Node('field'),selectField:(label,value,choices,change)=>{controls.push({label,change});return new Node('select');}});
  controls.find(c=>c.label==='Disposizione dello sfondo').change('adapt_to_stage');
  assert.equal(editor.value()[0].environment_layout,'adapt_to_stage');assert.equal(props[0].environment_layout,undefined);
  controls.findLast(c=>c.label==='Immagine di sfondo del prop').change('');
  assert.equal(Object.hasOwn(editor.value()[0],'environment_layout'),false);
});
test('background choices exclude identity images and excluded environments',()=>{
  const input={pictures:[{id:'room',role:'environment'},{id:'face',role:'identity'},{id:'hidden',role:'environment',excluded:true}]};
  assert.deepEqual(environmentPictures(input).map(p=>p.id),['room']);
});
test('a background used by props needs no Subject association in the reference menu',()=>{
  const room={id:'room',slot:4,name:'Room',role:'environment',confirmed:true,linked_to_h3:true,description_en:'A room.'};
  const guide={id:'g',slot:3,role:'initial_composition',guidance:{enabled:true,scene_props:[{source_picture_id:'room'}]}};
  const input={pictures:[room,guide],active_units:[],dialogues:[]};
  assert.deepEqual([...propPictureIds(input)],['room']);
  assert.equal(visibleReferenceTokens([{kind:'picture',id:'room',token:'<Picture 4>'}],input)[0].requiresAssociation,false);
  guide.guidance.enabled=false;assert.equal(propPictureIds(input).size,0);
});
class Node {constructor(tag,cls='',text=''){Object.assign(this,{tag,children:[],textContent:text});}append(...nodes){this.children.push(...nodes);}replaceChildren(...nodes){this.children=nodes;}}
test('the props editor changes a private copy and never creates a Subject or changes the original',()=>{
  const props=[{name:'sofa',shape:'the white box',relation:'additional',locator_en:''}];
  const input={pictures:[{id:'room',name:'Room',slot:4,role:'environment'}],active_units:[]},controls=[];
  const editor=createPropsEditor({props,input,el:(...args)=>new Node(...args),field:(label,value,change)=>{const n=new Node('field');controls.push({label,change});return n;},selectField:(label,value,choices,change)=>{const n=new Node('select');controls.push({label,change,choices});return n;}});
  controls.find(c=>c.label==='Natura del prop').change('existing');
  controls.find(c=>c.label==='Immagine di sfondo del prop').change('room');
  assert.equal(editor.value()[0].source_picture_id,'room');assert.equal(props[0].relation,'additional');assert.equal(input.active_units.length,0);
});
