import assert from 'node:assert/strict';
import test from 'node:test';
import {createStageDialog,initialStageChoices} from '../app/static/stage-import.js';
import {setUiLanguage} from '../app/static/i18n.js';

class Node {
  constructor(tag,cls='',text=''){this.tag=tag;this.textContent=text;this.children=[];this.events={};this.hidden=false;this.disabled=false;}
  append(...children){this.children.push(...children);}
  replaceChildren(...children){this.children=children;}
  addEventListener(event,fn){this.events[event]=fn;}
  setAttribute(){}
}
const walk=node=>[node,...node.children.flatMap(walk)];
test('approximation warning remains visible once even with media only or excluded base camera',async()=>{
  const f=fixture(),message='Changing screen position is approximate.';
  const warning={code:'camera_subject_relation_approximate',section:'camera',figure_id:'a',blocking:false,text_en:message};
  f.preview.description_warnings=[warning];
  f.preview.description={completeness:'approximate',includes_camera:true,limitations:[warning],parts:[{kind:'text',section:'camera',text:'The camera moves.'}]};
  await f.upload();const count=()=>walk(f.api.content).filter(n=>n.textContent===message).length;
  assert.equal(count(),1);
  const base=checkByText(f,'Prepara anche la richiesta di base');base.checked=false;base.events.change();
  assert.equal(count(),1);assert.equal(f.submit.disabled,false);
});
test('invalid optional semantic map warns without preventing media review',async()=>{
  const f=fixture();f.preview.semantic_map_error='Unsupported map version.';
  const before=structuredClone(f.snapshot);await f.upload();
  assert.ok(walk(f.api.content).some(n=>n.textContent==='Ottimizzazione semantica non disponibile: Unsupported map version.'));
  assert.equal(f.submit.disabled,false);assert.equal(await f.api.submit(),false);
  assert.deepEqual(f.snapshot,before);
});
test('group motion warning stays visible once in media-only, base and description previews',async()=>{
  const f=fixture('Keep current request.'),message='A piece moves: dimensions refer to time 0 only.';
  f.preview.group_warnings=[{code:'group_part_moves',blocking:false,object_id:'sofa',text_en:message}];
  f.preview.description={completeness:'approximate',includes_camera:false,limitations:[{code:'group_part_moves',section:'composition',blocking:false,object_id:'sofa',text_en:message}],parts:[{kind:'text',section:'composition',text:'A person sits on the sofa.'}]};
  const before=structuredClone(f.snapshot);await f.upload();
  const count=()=>walk(f.api.content).filter(n=>n.textContent===message).length;
  assert.equal(count(),1);assert.equal(f.submit.disabled,false);
  const base=checkByText(f,'Prepara anche la richiesta di base');base.checked=false;base.events.change();
  assert.equal(count(),1);
  const text=checkByText(f,'Importa solo descrizione della scena e dell’azione');text.checked=true;text.events.change();
  assert.equal(count(),1);assert.deepEqual(f.snapshot,before);
});
test('media-only plan review displays the nonblocking group warning without an acknowledgement field',async()=>{
  const f=fixture(),message='Moving group: initial dimensions only.';
  f.preview.group_warnings=[{code:'group_part_moves',blocking:false,object_id:'sofa',text_en:message}];
  const original=f.request;f.request=async(path,options)=>{const value=await original(path,options);if(path.endsWith('/plan'))value.warnings=[message];return value;};
  await f.upload();assert.equal(await f.api.submit(),false);
  assert.equal(walk(f.api.content).filter(n=>n.textContent===message).length,2);
  assert.equal(f.submit.disabled,false);assert.equal(await f.api.submit(),true);
});
function fixture(requestText,cursor){
  const snapshot={cutId:'cut',revision:4,input:{active_units:[{subject:1,name:'Alice'},{subject:12,name:'Bob'}],pictures:[],videos:[],declared_duration_s:null},savedInput:{pictures:[]}};
  if(requestText!==undefined)snapshot.input.request=requestText;
  snapshot.cursor=cursor;
  const preview={id:'preview',manifest:{origin:{project_name:'Stage test'},producer:{version:'0.10.50'},timeline:{duration_s:5,fps:{numerator:24,denominator:1},frame_count:120},figures:[{id:'a',name:'Anna',guide_label:'red mannequin',initial_state:{presence:'in_frame'}},{id:'b',name:'Marco',guide_label:'blue mannequin',initial_state:{presence:'in_frame'}}]},
    suggested_mappings:{},scene_objects:[],guides:[{index:0,asset:{kind:'video',id:'video'},guide:{role:'camera_and_subject_motion',figure_ids:['a','b']},prompt_en:'Original guide.'}]};
  const f={snapshot,preview,calls:[],busy:[],applied:[],ids:0};
  f.request=async(path,options)=>{
    f.calls.push({path,options});
    if(path.endsWith('/preview'))return preview;
    if(path.endsWith('/plan'))return {plan_hash:'p',blockers:[],warnings:[],changes:[],duration_before:null,duration_after:5};
    if(path.endsWith('/apply'))return {id:'cut',revision:5};
    return {dismissed:true};
  };
  f.api=createStageDialog({snapshot:structuredClone(snapshot),getSnapshot:()=>snapshot,request:(...args)=>f.request(...args),newCommandId:()=>`id-${++f.ids}`,
    el:(...args)=>new Node(...args),button:()=>{},onApply:value=>f.applied.push(value),onBusy:value=>f.busy.push(value)});
  f.submit=new Node('button');f.cancel=new Node('button');f.api.bindFooter(f.submit,f.cancel);
  f.file=walk(f.api.content).find(node=>node.type==='file');
  f.upload=async()=>{f.file.files=[{size:100}];await f.file.events.change();};
  return f;
}

test('slot proposals reserve local and saved positions without inferring names as mappings',()=>{
  const f=fixture();f.snapshot.input.pictures=[{id:'local',slot:2}];f.snapshot.savedInput.pictures=[{id:'removed',slot:1}];
  f.preview.guides=[{index:0,asset:{kind:'image'},guide:{reference_phase:'opening'}},{index:1,asset:{kind:'image'},guide:{reference_phase:'closing'}}];
  assert.deepEqual(initialStageChoices(f.preview,f.snapshot).map(c=>c.slot),[3,4]);
  assert.deepEqual(f.preview.suggested_mappings,{});
});

test('upload and first confirmation only preview; second confirmation alone applies',async()=>{
  const f=fixture(),original=structuredClone(f.snapshot.input);await f.upload();
  assert.equal(f.calls.length,1);assert.equal(f.submit.disabled,false);
  assert.equal(await f.api.submit(),false);assert.equal(f.applied.length,0);
  assert.equal(f.calls.at(-1).path.endsWith('/plan'),true);
  assert.equal(await f.api.submit(),true);assert.equal(f.applied.length,1);
  assert.deepEqual(f.snapshot.input,original);assert.deepEqual(f.busy,[true,false]);
  assert.equal(JSON.parse(f.calls.at(-1).options.body).confirmed,true);
});

test('stale draft after review blocks applying a previous plan',async()=>{
  const f=fixture();await f.upload();await f.api.submit();f.snapshot.input.request='New local text';
  await assert.rejects(f.api.submit(),/bozza è cambiata/);
  assert.equal(f.calls.some(c=>c.path.endsWith('/apply')),false);
});

test('editing a reviewed guide requires a new plan',async()=>{
  const f=fixture();await f.upload();await f.api.submit();
  const name=walk(f.api.content).find(n=>n.tag==='input'&&n.maxLength===120);
  name.value='Edited name';name.events.input();
  assert.equal(await f.api.submit(),false);assert.equal(f.calls.filter(c=>c.path.endsWith('/plan')).length,2);
  assert.equal(f.calls.filter(c=>c.path.endsWith('/apply')).length,0);
});

test('cancellation discards staging and a late upload response cannot apply or reopen',async()=>{
  const f=fixture();let resolve;
  f.request=(path,options)=>{f.calls.push({path,options});return path.endsWith('/preview')&&options.method==='POST'?new Promise(r=>resolve=r):Promise.resolve({dismissed:true});};
  const pending=f.upload();await f.api.close();resolve(f.preview);await pending;
  assert.equal(f.applied.length,0);assert.equal(f.calls.at(-1).options.method,'DELETE');
});

test('lost apply response retries the exact command and cannot close during submission',async()=>{
  const f=fixture();await f.upload();await f.api.submit();const original=f.request;let attempt=0;
  f.request=async(path,options)=>{
    const value=await original(path,options);
    if(path.endsWith('/apply')){assert.equal(f.api.canClose(),false);assert.equal(f.cancel.disabled,true);if(++attempt===1)throw Object.assign(new Error('lost'),{code:'network'});}
    return value;
  };
  await assert.rejects(f.api.submit(),/lost/);assert.equal(f.api.canClose(),true);
  assert.equal(await f.api.submit(),true);
  const commands=f.calls.filter(c=>c.path.endsWith('/apply')).map(c=>c.options.body);
  assert.equal(commands.length,2);assert.equal(commands[0],commands[1]);assert.equal(f.applied.length,1);
});

test('an already imported package cannot apply without explicit replacement consent',async()=>{
  const f=fixture();f.preview.already_imported=true;await f.upload();
  assert.equal(f.submit.disabled,true);assert.equal(await f.api.submit(),false);
  assert.equal(f.calls.some(c=>c.path.endsWith('/plan')),false);
});

test('the same package can be reimported after explicit consent and a fresh review',async()=>{
  const f=fixture();f.preview.already_imported=true;f.preview.previous={references:{}};await f.upload();
  assert.equal(f.submit.disabled,true);
  const consent=checkByText(f,'Sostituisci le guide precedentemente importate da questa ripresa');
  assert.equal(consent.checked,false);consent.checked=true;consent.events.change();
  assert.equal(f.submit.disabled,false);await f.api.submit();
  const body=JSON.parse(f.calls.at(-1).options.body);assert.equal(body.replace_previous,true);assert.equal(body.replace_edited,false);
  consent.checked=false;consent.events.change();assert.equal(f.submit.disabled,true);assert.equal(await f.api.submit(),false);
  consent.checked=true;consent.events.change();await f.api.submit();assert.equal(await f.api.submit(),true);
});

test('manual overwrite consent and before/after details remain visible for same-package imports',async()=>{
  const f=fixture();f.preview.already_imported=true;f.preview.previous={references:{}};
  const original=f.request;f.request=async(path,options)=>{
    const value=await original(path,options);
    if(path.endsWith('/plan'))value.changes=[{kind:'video',action:'replace',manually_edited:true,
      previous:{name:'Edited guide',slot:1,role:'subject_motion',description_en:'My description',guidance:{prompt_en:'My correction',mappings:[{figure:'red figure',subject:1}]}},
      reference:{name:'New guide',slot:1,role:'camera_and_subject_motion',description_en:'Imported description',guidance:{prompt_en:'Original guide',mappings:[{figure:'red figure',subject:12}]}}}];
    return value;
  };
  await f.upload();const consent=checkByText(f,'Sostituisci le guide precedentemente importate da questa ripresa');consent.checked=true;consent.events.change();
  const edits=checkByText(f,'Autorizzo anche la sostituzione delle modifiche manuali alle guide selezionate, dopo il confronto');
  assert.equal(edits.checked,false);edits.checked=true;edits.events.change();await f.api.submit();
  const body=JSON.parse(f.calls.at(-1).options.body);assert.equal(body.replace_edited,true);
  const texts=walk(f.api.content).map(n=>n.textContent).join('\n');
  for(const value of ['My correction','Original guide','My description','Imported description','Alice · Subject 1','Bob · Subject 12'])assert.ok(texts.includes(value),value);
});

test('English preview and confirmation controls are available',async()=>{
  setUiLanguage('en');
  try{
    const f=fixture();assert.equal(f.submit.textContent,'Review import');await f.upload();
    assert.ok(walk(f.api.content).some(node=>node.textContent==='Map figures to Subjects'));
    await f.api.submit();assert.equal(f.submit.textContent,'Apply import');
  }finally{setUiLanguage('it');}
});

function descriptionFixture(){
  const f=fixture('A😀B',3);
  f.preview.description={completeness:'complete',limitations:[],parts:[
    {kind:'figure',section:'action',figure_id:'a'},{kind:'text',section:'action',text:' moves left.\n'},
    {kind:'text',section:'camera',text:'The camera follows '},{kind:'figure',section:'camera',figure_id:'b'},{kind:'text',section:'camera',text:'.'}]};
  return f;
}
function checkByText(f,text){return walk(f.api.content).find(n=>n.children.some(c=>c.textContent===text))?.children.find(n=>n.type==='checkbox');}
function selectByText(f,text){return walk(f.api.content).find(n=>n.tag==='label'&&n.children.some(c=>c.textContent===text))?.children.find(n=>n.tag==='select');}

test('environment layout is explicit in the media import and omitted from description-only import',async()=>{
  const f=descriptionFixture();
  f.snapshot.input.pictures=[{id:'room',slot:4,name:'Room',role:'environment'}];
  // The dialog owns its initial snapshot, so build it again with this background.
  f.api=createStageDialog({snapshot:structuredClone(f.snapshot),getSnapshot:()=>f.snapshot,request:(...args)=>f.request(...args),newCommandId:()=>`id-${++f.ids}`,
    el:(...args)=>new Node(...args),button:()=>{},onApply:value=>f.applied.push(value),onBusy:value=>f.busy.push(value)});
  f.api.bindFooter(f.submit,f.cancel);f.file=walk(f.api.content).find(node=>node.type==='file');
  f.preview.scene_objects=[{id:'sofa',name:'sofa',guide_shape:'the white box'}];
  f.preview.description.parts.push({kind:'scene_object',section:'action',object_id:'sofa',text_en:'the sofa'});
  await f.upload();
  let relation=walk(f.api.content).find(n=>n.tag==='select'&&n.children.some(o=>o.value==='existing'));
  relation.value='existing';relation.events.change();
  let background=selectByText(f,'Immagine di sfondo del prop');background.value='room';background.events.change();
  let layout=selectByText(f,'Disposizione dello sfondo');assert.equal(layout.value,'');
  layout.value='adapt_to_stage';layout.events.change();
  await f.api.submit();assert.equal(JSON.parse(f.calls.at(-1).options.body).scene_objects.sofa.environment_layout,'adapt_to_stage');
  let flag=checkByText(f,'Importa solo descrizione della scena e dell’azione');flag.checked=true;flag.events.change();
  assert.equal(selectByText(f,'Disposizione dello sfondo'),undefined);
  await f.api.submit();assert.equal(Object.hasOwn(JSON.parse(f.calls.at(-1).options.body).scene_objects.sofa,'environment_layout'),false);
});

test('text flag starts off, camera exclusion limits mappings and sends no guides or slots',async()=>{
  const f=descriptionFixture();await f.upload();
  const flag=checkByText(f,'Importa solo descrizione della scena e dell’azione');assert.equal(flag.checked,false);
  flag.checked=true;flag.events.change();
  const camera=checkByText(f,'Includi le istruzioni camera di Stage');camera.checked=false;camera.events.change();
  assert.equal(walk(f.api.content).some(n=>n.tag==='video'),false);
  await f.api.submit();const body=JSON.parse(f.calls.at(-1).options.body);
  assert.equal(body.mode,'description');assert.deepEqual(body.guides,[]);assert.equal(body.include_camera,false);assert.equal(body.insert_at,2);
});

test('text editing invalidates review and reload resets the optional mode',async()=>{
  const f=descriptionFixture();await f.upload();let flag=checkByText(f,'Importa solo descrizione della scena e dell’azione');flag.checked=true;flag.events.change();
  await f.api.submit();const area=walk(f.api.content).find(n=>n.tag==='textarea'&&n.rows===12);area.value='Edited proposal.';area.events.input();
  await f.api.submit();assert.equal(JSON.parse(f.calls.at(-1).options.body).description_text,'Edited proposal.');
  await f.upload();flag=checkByText(f,'Importa solo descrizione della scena e dell’azione');assert.equal(flag.checked,false);
});

test('an existing media import still allows a distinct description import',async()=>{
  const f=descriptionFixture();f.preview.already_imported=true;await f.upload();assert.equal(f.submit.disabled,true);
  const flag=checkByText(f,'Importa solo descrizione della scena e dell’azione');flag.checked=true;flag.events.change();assert.equal(f.submit.disabled,false);
});

function baseFixture(){
  const f=descriptionFixture(),original=f.request;
  f.request=async(path,options)=>{
    if(path.endsWith('/request-source')){
      f.calls.push({path,options});
      const body=JSON.parse(options.body),subject=body.mappings.a||1;
      return {text:`<Subject ${subject}> sits, then stands from 2s to 3s.`+(body.base_include_camera?' The camera trucks left.':''),source_hash:(body.base_include_camera?'b':'a').repeat(64)};
    }
    const value=await original(path,options);
    if(path.endsWith('/plan'))Object.assign(value,{request_before:f.snapshot.input.request,request_after:f.snapshot.input.request+'\n\n'+JSON.parse(options.body).base_request_text,request_include_camera:Boolean(JSON.parse(options.body).base_include_camera)});
    return value;
  };
  f.generate=()=>walk(f.api.content).find(n=>n.tag==='button'&&(/Prepara richiesta di base|Rigenera base/.test(n.textContent)));
  return f;
}

test('media request base is editable, excludes camera and preserves the existing request snapshot',async()=>{
  const f=baseFixture(),before=structuredClone(f.snapshot);await f.upload();
  assert.equal(checkByText(f,'Prepara anche la richiesta di base').checked,true);
  assert.equal(checkByText(f,'Includi anche le istruzioni camera nella richiesta').checked,false);
  const mapping=selectByText(f,'Anna · red mannequin');mapping.value='1';mapping.events.change();
  await f.generate().events.click();
  const area=walk(f.api.content).find(n=>n.tag==='textarea'&&n.rows===10);
  assert.equal(area.value,'<Subject 1> sits, then stands from 2s to 3s.');
  area.value+=' She looks calm.';area.events.input();await f.api.submit();
  let body=JSON.parse(f.calls.at(-1).options.body);
  assert.equal(body.prepare_request,true);assert.equal(body.placement,'append');assert.equal(body.base_source_hash,'a'.repeat(64));
  assert.equal(body.base_include_camera,false);
  assert.ok(body.base_request_text.endsWith('She looks calm.'));assert.equal(body.input.request,'A😀B');
  assert.equal(walk(f.api.content).some(n=>n.textContent==='Dopo'),true);
  assert.deepEqual(f.snapshot,before);
  area.value+=' Breathing naturally.';area.events.input();await f.api.submit();
  assert.equal(f.calls.filter(c=>c.path.endsWith('/apply')).length,0);
  assert.equal(await f.api.submit(),true);
});

test('mapping changes keep base edits visible but require regeneration; disabling base preserves media import',async()=>{
  const f=baseFixture();await f.upload();await f.generate().events.click();
  let area=walk(f.api.content).find(n=>n.tag==='textarea'&&n.rows===10);area.value+=' Extra detail.';area.events.input();
  const mapping=selectByText(f,'Anna · red mannequin');mapping.value='12';mapping.events.change();
  area=walk(f.api.content).find(n=>n.tag==='textarea'&&n.rows===10);assert.ok(area.value.endsWith('Extra detail.'));
  await f.api.submit();assert.equal(JSON.parse(f.calls.at(-1).options.body).base_source_hash,null);
  const flag=checkByText(f,'Prepara anche la richiesta di base');flag.checked=false;flag.events.change();await f.api.submit();
  const body=JSON.parse(f.calls.at(-1).options.body);assert.equal(body.prepare_request,false);assert.equal(body.base_request_text,null);
  assert.equal(body.guides.length,1);
});

test('reimport leaves request-base changes off until explicitly selected and separately confirmed',async()=>{
  const f=baseFixture();f.preview.previous={references:{}};f.preview.request_previous={inserted_text:'Old base.'};await f.upload();
  let flag=checkByText(f,'Prepara anche la richiesta di base');assert.equal(flag.checked,false);
  flag.checked=true;flag.events.change();await f.generate().events.click();
  const replacement=checkByText(f,'Sostituisci solo il tratto Stage già importato nella richiesta');assert.equal(replacement.checked,false);
  replacement.checked=true;replacement.events.change();await f.api.submit();
  assert.equal(JSON.parse(f.calls.at(-1).options.body).replace_base_request,true);
  assert.equal(selectByText(f,'Dove aggiungere la base'),undefined);
});

test('base source failures and cancellation cannot apply a late proposal',async()=>{
  const f=baseFixture();await f.upload();let resolve;
  f.request=async(path)=>path.endsWith('/request-source')?new Promise(r=>resolve=r):{dismissed:true};
  const pending=f.generate().events.click();const close=f.api.close();resolve({text:'Late',source_hash:'b'.repeat(64)});await pending;
  assert.equal(walk(f.api.content).some(n=>n.value==='Late'),false);
  await close;
});

test('camera opt-in preserves preview edits until explicit regeneration and is shown in review',async()=>{
  const f=baseFixture(),before=structuredClone(f.snapshot);await f.upload();await f.generate().events.click();
  let area=walk(f.api.content).find(n=>n.tag==='textarea'&&n.rows===10);area.value+=' My extra detail.';area.events.input();
  const count=f.calls.length,flag=checkByText(f,'Includi anche le istruzioni camera nella richiesta');flag.checked=true;flag.events.change();
  assert.equal(f.calls.length,count);
  area=walk(f.api.content).find(n=>n.tag==='textarea'&&n.rows===10);assert.ok(area.value.endsWith('My extra detail.'));
  await f.api.submit();let body=JSON.parse(f.calls.at(-1).options.body);
  assert.equal(body.base_include_camera,true);assert.equal(body.base_source_hash,null);
  await f.generate().events.click();body=JSON.parse(f.calls.at(-1).options.body);assert.equal(body.base_include_camera,true);
  area=walk(f.api.content).find(n=>n.tag==='textarea'&&n.rows===10);assert.ok(area.value.endsWith('The camera trucks left.'));
  await f.api.submit();assert.ok(walk(f.api.content).some(n=>n.textContent==='Camera Stage inclusa nella richiesta preparata.'));
  assert.equal(await f.api.submit(),true);body=JSON.parse(f.calls.at(-1).options.body);
  assert.equal(body.base_include_camera,true);assert.equal(body.base_source_hash,'b'.repeat(64));
  assert.deepEqual(f.snapshot,before);
});

test('camera selection requires its description figures even with a camera-only guide',async()=>{
  const f=baseFixture();f.preview.guides[0].guide={role:'camera',figure_ids:[]};await f.upload();
  assert.ok(selectByText(f,'Anna · red mannequin'));assert.equal(selectByText(f,'Marco · blue mannequin'),undefined);
  let flag=checkByText(f,'Includi anche le istruzioni camera nella richiesta');flag.checked=true;flag.events.change();
  let mapping=selectByText(f,'Marco · blue mannequin');assert.ok(mapping);mapping.value='12';mapping.events.change();
  await f.generate().events.click();assert.equal(JSON.parse(f.calls.at(-1).options.body).mappings.b,12);
  flag=checkByText(f,'Includi anche le istruzioni camera nella richiesta');flag.checked=false;flag.events.change();
  assert.equal(selectByText(f,'Marco · blue mannequin'),undefined);
  await f.generate().events.click();assert.equal(Object.hasOwn(JSON.parse(f.calls.at(-1).options.body).mappings,'b'),false);
});

test('media camera opt-in is separate from text-only camera selection and resets for another package',async()=>{
  const f=baseFixture();await f.upload();let flag=checkByText(f,'Includi anche le istruzioni camera nella richiesta');flag.checked=true;flag.events.change();
  let mode=checkByText(f,'Importa solo descrizione della scena e dell’azione');mode.checked=true;mode.events.change();
  const textCamera=checkByText(f,'Includi le istruzioni camera di Stage');textCamera.checked=false;textCamera.events.change();
  await f.api.submit();let body=JSON.parse(f.calls.at(-1).options.body);
  assert.equal(body.base_include_camera,false);assert.equal(body.include_camera,false);
  mode=checkByText(f,'Importa solo descrizione della scena e dell’azione');mode.checked=false;mode.events.change();
  assert.equal(checkByText(f,'Includi anche le istruzioni camera nella richiesta').checked,true);
  await f.upload();assert.equal(checkByText(f,'Includi anche le istruzioni camera nella richiesta').checked,false);
  flag=checkByText(f,'Prepara anche la richiesta di base');flag.checked=false;flag.events.change();
  assert.equal(checkByText(f,'Includi anche le istruzioni camera nella richiesta'),undefined);
  await f.api.submit();body=JSON.parse(f.calls.at(-1).options.body);assert.equal(body.base_include_camera,false);
});

test('unavailable camera is explained and selected camera limitations are visible',async()=>{
  const f=baseFixture();f.preview.description.parts=f.preview.description.parts.filter(p=>p.section!=='camera');await f.upload();
  assert.equal(checkByText(f,'Includi anche le istruzioni camera nella richiesta'),undefined);
  assert.ok(walk(f.api.content).some(n=>n.textContent==='La descrizione Stage non contiene istruzioni camera da aggiungere alla richiesta.'));
  const g=baseFixture();g.preview.description.limitations=[{section:'camera',blocking:true,text_en:'Missing camera timing.'}];await g.upload();
  assert.equal(walk(g.api.content).some(n=>n.textContent==='Missing camera timing.'),false);
  const flag=checkByText(g,'Includi anche le istruzioni camera nella richiesta');flag.checked=true;flag.events.change();
  assert.ok(walk(g.api.content).some(n=>n.textContent==='Missing camera timing.'));
});
