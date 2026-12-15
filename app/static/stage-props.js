import {t} from './i18n.js';

export const environmentPictures = input => (input.pictures||[]).filter(p=>p.role==='environment'&&!p.excluded);
export const environmentLayoutChoices = () => [['',t('Mantieni disposizione della foto')],['adapt_to_stage',t('Adatta disposizione alla guida Stage')]];
export const environmentLayoutHelp = () => t('Mantieni la foto se prospettiva e posizione dei mobili coincidono con Stage. Adatta conserva arredi, materiali e luce, ma permette di ricomporli secondo la guida. La resa va verificata. La scelta vale per tutti i props di questa foto nella guida.');
export function setEnvironmentLayout(props,pictureId,layout){
  for(const prop of props.filter(p=>p.relation==='existing'&&p.source_picture_id===pictureId)){
    if(layout)prop.environment_layout=layout;else delete prop.environment_layout;
  }
}
export const propPictureIds = input => new Set([...(input.pictures||[]),...(input.videos||[])].filter(r=>!r.excluded&&r.guidance?.enabled).flatMap(r=>(r.guidance.scene_props||[]).map(p=>p.source_picture_id).filter(Boolean)));

export function stageGroupWarnings(ref,input){
  for(const receipt of [...(input.stage_imports||[])].reverse()){
    if(receipt.producer?.name!=='Stage')continue;
    const binding=Object.values(receipt.references||{}).find(b=>b.reference_id===ref.id);
    if(binding)return structuredClone((binding.group_warnings||[]).filter(w=>w.code==='group_part_moves'&&w.blocking===false));
  }
  return [];
}

export function stageWarnings(ref,input){
  for(const receipt of [...(input.stage_imports||[])].reverse()){
    if(receipt.producer?.name!=='Stage')continue;
    const binding=Object.values(receipt.references||{}).find(b=>b.reference_id===ref.id);
    if(!binding)continue;
    const warnings=[...(binding.group_warnings||[]),...(binding.description_warnings||[])].filter(w=>w.blocking===false);
    return structuredClone(warnings.filter((w,index)=>!warnings.slice(0,index).some(prior=>prior.code===w.code&&prior.figure_id===w.figure_id&&prior.object_id===w.object_id)));
  }
  return [];
}

// Old receipts did not carry prop names. Recover only the exact Stage declaration,
// without writing defaults into the draft until the user applies the editor.
export function stageProps(ref,input){
  if(ref.guidance?.scene_props?.length)return structuredClone(ref.guidance.scene_props);
  if(!(input.stage_imports||[]).some(r=>Object.values(r.references||{}).some(b=>b.reference_id===ref.id)))return [];
  const result=[];
  for(const line of (ref.guidance?.prompt_en||'').split('\n')){
    const m=line.match(/^The (.+?) represents (?:a|an) (.+?) in the final scene(?: \(about [^\n]+?\))?\. Replace it with the intended \2, consistent with the scene's visual style; do not reproduce the \1\.$/)
      ||line.match(/^The ((?:gray|simple 3D) blocks) represent (?:a|an) (.+?) in the final scene(?: \(about [^\n]+?\))?\. Replace them with the intended \2, consistent with the scene's visual style; do not reproduce the \1\.$/);
    if(!m)continue;
    const name=m[2],shape='the '+m[1],prefix=`The ${name} represented by ${shape} `;
    const existing=(ref.guidance.prompt_en||'').split('\n').find(v=>v.startsWith(prefix+'corresponds to ')&&v.endsWith(' in the separately supplied environment; do not add a duplicate.'));
    result.push({name,shape,relation:existing?'existing':ref.guidance.prompt_en.includes(prefix+'is additional ')?'additional':'no_environment_reference',
      source_picture_id:null,locator_en:existing?existing.slice((prefix+'corresponds to ').length,-' in the separately supplied environment; do not add a duplicate.'.length):''});
  }
  return result;
}

export function createPropsEditor({props,input,el,field,selectField}){
  const value=structuredClone(props),content=el('div');
  const help=el('p','field-help',t('Un prop è un oggetto della scena: può essere già nello sfondo o aggiuntivo. Non serve creare un Subject per ogni mobile.'));content.append(help);
  function render(){
    content.replaceChildren(help);
    for(const prop of value){
      const card=el('section');card.append(el('h3','',prop.name));
      card.append(selectField(t('Natura del prop'),prop.relation,[['existing',t('Già presente nello sfondo')],['additional',t('Oggetto aggiuntivo')],['no_environment_reference',t('Scena senza immagine di sfondo')]],v=>{prop.relation=v;if(v!=='existing'){prop.source_picture_id=null;delete prop.environment_layout;}render();},{draft:false}));
      if(prop.relation==='existing'){
        card.append(selectField(t('Immagine di sfondo del prop'),prop.source_picture_id||'',[['',t('Solo identificazione testuale')],...environmentPictures(input).map(p=>[p.id,`${p.name} · Picture ${p.slot}`])],v=>{prop.source_picture_id=v||null;delete prop.environment_layout;render();},{draft:false}));
        if(prop.source_picture_id){
          card.append(selectField(t('Disposizione dello sfondo'),prop.environment_layout||'',environmentLayoutChoices(),v=>{setEnvironmentLayout(value,prop.source_picture_id,v);render();},{draft:false}));
          card.append(el('p','field-help',environmentLayoutHelp()));
        }
        card.append(field(t('Quale oggetto · precisazione in inglese'),prop.locator_en||'',v=>prop.locator_en=v,{multiline:true,rows:2,draft:false}));
      }
      content.append(card);
    }
  }
  render();
  return {content,value:()=>structuredClone(value),validate:()=>{
    if(value.some(p=>p.relation==='existing'&&!p.source_picture_id&&!p.locator_en?.trim()))throw new Error(t('Scegli un’immagine di sfondo oppure identifica in inglese l’oggetto già presente.'));
  }};
}
