import assert from 'node:assert/strict';
import test from 'node:test';
import {stageProps,environmentPictures,propPictureIds,createPropsEditor,setEnvironmentLayout,stageGroupWarnings,stageWarnings} from '../app/static/stage-props.js';
import {visibleReferenceTokens} from '../app/static/reference-menu.js';

const declaration="The white box represents a sofa in the final scene (about 1.8 m long, 0.80 m wide and 0.44 m tall). Replace it with the intended sofa, consistent with the scene's visual style; do not reproduce the white box.";
test('all nonblocking Stage warnings follow their own binding after partial reimport',()=>{
  const warning={code:'camera_subject_relation_approximate',section:'camera',figure_id:'anna',blocking:false,text_en:'Screen position is approximate.'};
  const old={producer:{name:'Stage'},references:{v:{reference_id:'v',description_warnings:[warning]},p:{reference_id:'p',description_warnings:[warning]}}};
  const current={producer:{name:'Stage'},references:{v:structuredClone(old.references.v),p:{reference_id:'p'}}};
  const input={stage_imports:[old,current]},before=structuredClone(input);
  assert.deepEqual(stageWarnings({id:'p'},input),[]);
  const warnings=stageWarnings({id:'v'},input);assert.deepEqual(warnings,[warning]);warnings[0].text_en='local edit';
  assert.deepEqual(input,before);assert.deepEqual(stageWarnings({id:'missing'},input),[]);
});
test('group and description warning snapshots display one copy of each scoped warning',()=>{
  const group={code:'group_part_moves',object_id:'sofa',blocking:false,text_en:'Opening dimensions only.'};
  const warning={code:'camera_subject_relation_approximate',figure_id:'anna',blocking:false,text_en:'Approximate relation.'};
  const input={stage_imports:[{producer:{name:'Stage'},references:{v:{reference_id:'v',group_warnings:[group],description_warnings:[group,warning,{...warning,figure_id:'marco'}]}}}]};
  assert.deepEqual(stageWarnings({id:'v'},input),[group,warning,{...warning,figure_id:'marco'}]);
});
test('moving group warnings follow each reference snapshot across partial reimport without changing receipts',()=>{
  const warning={code:'group_part_moves',blocking:false,object_id:'sofa',name:'sofa',text_en:'Initial dimensions only.'};
  const old={producer:{name:'Stage'},references:{v:{reference_id:'v',group_warnings:[warning]},p:{reference_id:'p',group_warnings:[warning]}}};
  const current={producer:{name:'Stage'},references:{v:{reference_id:'v'},p:structuredClone(old.references.p)}};
  const input={stage_imports:[old,current]},before=structuredClone(input);
  assert.deepEqual(stageGroupWarnings({id:'v'},input),[]);
  const items=stageGroupWarnings({id:'p'},input);assert.deepEqual(items,[warning]);items[0].text_en='edited locally';
  assert.deepEqual(input,before);assert.deepEqual(stageGroupWarnings({id:'unknown'},input),[]);
});
test('imported group shapes recover one prop and preserve saved metadata and manual mapping',()=>{
  for(const shape of ['gray blocks','simple 3D blocks']){
    const source=`The ${shape} represent a sofa in the final scene (about 2.0 m long, 0.80 m wide and 0.82 m tall). Replace them with the intended sofa, consistent with the scene's visual style; do not reproduce the ${shape}.`;
    const ref={id:'g',guidance:{prompt_en:source+`\nThe sofa represented by the ${shape} corresponds to the sofa under the window in the separately supplied environment; do not add a duplicate.`}};
    const input={stage_imports:[{references:{a:{reference_id:'g'}}}]},before=structuredClone(ref);
    const props=stageProps(ref,input);
    assert.equal(props.length,1);assert.equal(props[0].name,'sofa');assert.equal(props[0].relation,'existing');
    assert.equal(props[0].locator_en,'the sofa under the window');assert.deepEqual(ref,before);
    ref.guidance.scene_props=props;const copy=stageProps(ref,input);copy[0].relation='additional';assert.equal(props[0].relation,'existing');
  }
});
test('unknown group prose is never guessed as a saved prop',()=>{
  const ref={id:'g',guidance:{prompt_en:declaration.replace('represents','might represent')}};
  assert.deepEqual(stageProps(ref,{stage_imports:[{references:{a:{reference_id:'g'}}}]}),[]);
});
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
