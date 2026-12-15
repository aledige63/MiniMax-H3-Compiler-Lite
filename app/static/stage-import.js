import {t} from './i18n.js';
import {environmentPictures,environmentLayoutChoices,environmentLayoutHelp,setEnvironmentLayout} from './stage-props.js?v=4';

export const stageSnapshotKey = value => JSON.stringify([value?.cutId,value?.revision,value?.input]);

// Unsaved removals do not free slots still reserved in the saved draft.
export function initialStageChoices(preview, snapshot) {
  const used={image:new Set(),video:new Set()};
  for(const input of [snapshot.input,snapshot.savedInput||{}]) {
    for(const picture of input.pictures||[])used.image.add(picture.slot);
    for(const video of input.videos||[])used.video.add(video.slot);
  }
  return preview.guides.map(item=>{
    const kind=item.asset.kind,key=kind==='image'?'pictures':'videos';
    const old=(snapshot.input[key]||[]).find(r=>r.id===item.previous?.reference_id);
    const limit=kind==='image'?9:3;
    const slot=old?.slot||Array.from({length:limit},(_,i)=>i+1).find(n=>!used[kind].has(n))||0;
    if(slot)used[kind].add(slot);
    const phase=item.guide.reference_phase==='opening'?t('Apertura'):item.guide.reference_phase==='closing'?t('Chiusura'):t('Video');
    return {index:item.index,selected:true,slot,name:old?.name||`Stage · ${preview.manifest.origin.project_name} · ${phase} ${item.index+1}`.slice(0,120)};
  });
}

export function createStageDialog({snapshot,getSnapshot,request,newCommandId,el,button,onApply,onBusy=()=>{}}) {
  const key=stageSnapshotKey(snapshot),content=el('div','stage-import-content');
  let preview=null,choices=[],mappings={},objects={},plan=null,retryBody=null,closed=false,busy=false,applying=false;
  let submitButton=null,cancelButton=null,useDuration=false,replacePrevious=false,replaceEdited=false;
  let textOnly=false,includeCamera=true,descriptionText=null,placement='',replaceRequest=false,modeConfirmed=false,resolutions={};
  let prepareRequest=false,baseIncludeCamera=false,baseText=null,baseHash=null,basePlacement='append',replaceBase=false;
  const withBase=()=>!textOnly&&prepareRequest;
  function baseChanged(){baseHash=null;}
  const isImported=()=>textOnly?preview?.description_already_imported:preview?.already_imported;
  const needsReimportConsent=()=>isImported()&&!replacePrevious;
  const current=()=>!closed&&stageSnapshotKey(getSnapshot())===key;
  const status=el('p','field-help',t('Scegli un pacchetto Stage. L’anteprima non salva la bozza e non avvia modelli.'));
  status.setAttribute('role','status');status.setAttribute('aria-live','polite');
  const uploadLabel=el('label','field');uploadLabel.append(el('span','',t('Pacchetto Stage · ZIP')));
  const file=el('input');file.type='file';file.accept='.zip,application/zip';uploadLabel.append(file);
  const body=el('div','stage-import-body'),review=el('section','stage-import-review');review.hidden=true;
  content.append(uploadLabel,status,body,review);
  function invalidate(){plan=null;retryBody=null;review.hidden=true;renderFooter();}
  function renderFooter(){
    if(submitButton){submitButton.textContent=t(plan?'Applica importazione':'Verifica importazione');submitButton.disabled=Boolean(busy||!current()||!preview||needsReimportConsent());}
    if(cancelButton)cancelButton.disabled=applying;
    content.querySelectorAll?.('input,select,textarea,button').forEach(node=>node.disabled=busy);
    file.disabled=busy;
  }
  function field(label,value,change,{select=null,required=false,multiline=false,maximum=600,rows=2}={}){
    const wrap=el('label','field');wrap.append(el('span','',label));
    const input=el(select?'select':multiline?'textarea':'input');
    if(select)for(const [id,title] of select){const option=el('option','',title);option.value=String(id);input.append(option);}
    input.value=String(value??'');input.required=required;
    if(!select)input.maxLength=multiline?maximum:120;
    if(multiline)input.rows=rows;
    input.addEventListener(select?'change':'input',()=>{change(input.value);invalidate();});
    wrap.append(input);return wrap;
  }
  function check(label,value,change){
    const wrap=el('label','check-label'),input=el('input');input.type='checkbox';input.checked=value;
    input.addEventListener('change',()=>{change(input.checked);invalidate();});wrap.append(input,el('span','',label));return wrap;
  }
  const selectedGuides=()=>choices.filter(c=>c.selected).map(c=>preview.guides.find(g=>g.index===c.index));
  const descriptionParts=()=>preview?.description?.parts.filter(p=>includeCamera||p.section!=='camera')||[];
  const baseParts=()=>preview?.description?.parts.filter(p=>baseIncludeCamera||p.section!=='camera')||[];
  const selectedObjects=()=>textOnly?preview.scene_objects.filter(o=>descriptionParts().some(p=>p.kind==='scene_object'&&p.object_id===o.id)):
    preview.scene_objects.filter(o=>selectedGuides().some(g=>g.asset.kind==='image'||g.guide.role!=='camera')||(withBase()&&baseParts().some(p=>p.kind==='scene_object'&&p.object_id===o.id)));
  const requiredFigures=()=>new Set(textOnly?descriptionParts().filter(p=>p.kind==='figure').map(p=>p.figure_id):
    [...selectedGuides().flatMap(g=>g.guide.figure_ids),...(withBase()?baseParts().filter(p=>p.kind==='figure').map(p=>p.figure_id):[])]);
  const needsObjects=()=>selectedObjects().length>0;
  const composed=()=>descriptionParts().map(p=>p.kind==='text'?p.text:p.kind==='scene_object'?p.text_en:mappings[p.figure_id]?`<Subject ${mappings[p.figure_id]}>`:`«${preview.manifest.figures.find(f=>f.id===p.figure_id)?.name||p.figure_id}»`).join('').replace(/\n+$/,'');
  const payload=()=>({expected_revision:snapshot.revision,input:snapshot.input,
    mode:textOnly?'description':'media',include_camera:includeCamera,description_text:textOnly?descriptionText:null,
    placement:textOnly?(placement||null):withBase()?basePlacement:null,insert_at:(textOnly||withBase())?Array.from((snapshot.input.request||'').slice(0,snapshot.cursor??0)).length:null,
    prepare_request:withBase(),base_include_camera:withBase()&&baseIncludeCamera,base_request_text:withBase()?baseText:null,base_source_hash:withBase()?baseHash:null,replace_base_request:withBase()&&replaceBase,
    replace_request:replaceRequest,mode_change_confirmed:modeConfirmed,resolutions:(textOnly||withBase())?resolutions:{},
    guides:textOnly?[]:choices.filter(c=>c.selected).map(({index,slot,name})=>({index,slot,name})),
    mappings:Object.fromEntries([...requiredFigures()].filter(id=>mappings[id]).map(id=>[id,Number(mappings[id])])),
    scene_objects:needsObjects()?Object.fromEntries(selectedObjects().filter(o=>objects[o.id]).map(o=>{const choice={...objects[o.id]};if(textOnly)delete choice.environment_layout;return [o.id,choice];})):{},use_duration:useDuration&&(textOnly||selectedGuides().some(g=>g.asset.kind==='video')),
    replace_previous:replacePrevious,replace_edited:replaceEdited});
  function renderPreview(){
    body.replaceChildren();review.hidden=true;
    const manifest=preview.manifest;
    body.append(el('p','',`${manifest.origin.project_name} · Stage ${manifest.producer.version}`));
    if(manifest.timeline)body.append(el('p','field-help',`${manifest.timeline.duration_s} s · ${manifest.timeline.fps.denominator===1?manifest.timeline.fps.numerator:manifest.timeline.fps.numerator+'/'+manifest.timeline.fps.denominator} fps · ${manifest.timeline.frame_count} ${t('fotogrammi')}`));
    for(const warning of preview.group_warnings||[])body.append(el('p','field-help',warning.text_en));
    for(const warning of preview.description_warnings||[])if(warning.code!=='group_part_moves'||!(preview.group_warnings||[]).some(w=>w.object_id===warning.object_id))body.append(el('p','field-help',warning.text_en));
    if(preview.semantic_map_error)body.append(el('p','field-help',t('Ottimizzazione semantica non disponibile:')+' '+preview.semantic_map_error));
    if(preview.description)body.append(check(t('Importa solo descrizione della scena e dell’azione'),textOnly,value=>{textOnly=value;replacePrevious=false;replaceEdited=false;modeConfirmed=false;useDuration=false;resolutions={};renderPreview();}));
    else if(preview.description_error)body.append(el('p','field-help error',t('Descrizione autonoma non disponibile:')+' '+preview.description_error));
    if(isImported())body.append(el('p','action-feedback',t('Questo pacchetto è già stato importato. Per ripristinarlo o sovrascriverlo, seleziona la sostituzione qui sotto e verifica il riepilogo.')));
    if((preview.imported_modes||[]).some(mode=>mode!==(textOnly?'description':'media')))body.append(
      el('p','field-help',t('Questa ripresa è già stata importata nell’altra modalità. I contenuti esistenti restano conservati.')),
      check(t('Confermo l’importazione in una modalità diversa, dopo il confronto'),modeConfirmed,value=>modeConfirmed=value));
    const previous=textOnly?(preview.description_previous||preview.request_previous):preview.previous;
    if(previous){
      if(textOnly)body.append(check(t('Sostituisci la descrizione precedentemente importata da questa ripresa'),replacePrevious,v=>replacePrevious=v),
        check(t('Autorizzo la sostituzione del testo importato modificato a mano, dopo il confronto'),replaceEdited,v=>replaceEdited=v));
      else
      body.append(el('p','field-help',t('Esiste un’importazione della stessa ripresa. Le guide non selezionate resteranno conservate.')),
        check(t('Sostituisci le guide precedentemente importate da questa ripresa'),replacePrevious,v=>replacePrevious=v),
        check(t('Autorizzo anche la sostituzione delle modifiche manuali alle guide selezionate, dopo il confronto'),replaceEdited,v=>replaceEdited=v));
    }
    if(!textOnly){
    const guideList=el('section','stage-import-guides');guideList.append(el('h3','',t('Guide da importare')));
    for(const item of preview.guides){
      const choice=choices.find(c=>c.index===item.index),card=el('section','stage-guide-card');
      const phase=item.guide.reference_phase?t(item.guide.reference_phase==='opening'?'Apertura':item.guide.reference_phase==='closing'?'Chiusura':'Composizione'):t('Video');
      const roleLabel={camera:t('Solo camera'),subject_motion:t('Movimento dei Subject'),camera_and_subject_motion:t('Camera e movimento dei Subject'),initial_composition:t('Composizione iniziale'),composition_previz:t('Composizione'),frame_anchor:t('Frame anchor')}[item.guide.role];
      card.append(check(`${phase} · ${roleLabel}`,choice.selected,value=>{choice.selected=value;baseChanged();renderPreview();}));
      if(choice.selected){
        const media=el(item.asset.kind==='video'?'video':'img');
        media.src=`/api/cuts/${snapshot.cutId}/stage/${preview.id}/assets/${encodeURIComponent(item.asset.id)}`;
        if(item.asset.kind==='video'){media.controls=true;media.preload='metadata';}else media.alt=phase;
        card.append(media);
        const fields=el('div','stage-guide-fields');
        fields.append(field(t('Nome della guida'),choice.name,v=>choice.name=v,{required:true}),
          field(t('Slot H3'),choice.slot||'',v=>choice.slot=Number(v),{select:[['',t('Scegli lo slot')],...Array.from({length:item.asset.kind==='video'?3:9},(_,i)=>[i+1,`${item.asset.kind==='video'?'Video':'Picture'} ${i+1}`])],required:true}));
        card.append(fields);
        const details=el('details');details.append(el('summary','',t('Testo originale della guida')),el('pre','stage-guide-text',item.prompt_en));card.append(details);
      }
      guideList.append(card);
    }
    body.append(guideList);
    }else{
      body.append(el('p','field-help',t('Nessuna immagine o Video Stage verrà aggiunto. Il testo diventerà parte della richiesta, mantenendo i Subject associati.')),
        check(t('Includi le istruzioni camera di Stage'),includeCamera,value=>{includeCamera=value;descriptionText=null;resolutions={};renderPreview();}));
      body.append(el('p','field-help',t('Completezza dichiarata da Stage:')+' '+t({complete:'Completa',approximate:'Approssimata',incomplete:'Incompleta'}[preview.description.completeness])));
      preview.description.limitations.forEach((item,index)=>{
        if(!item.blocking&&(preview.description_warnings||[]).some(w=>w.text_en===item.text_en))return;
        if(item.code==='group_part_moves'&&(preview.group_warnings||[]).some(w=>w.object_id===item.object_id))return;
        if(!includeCamera&&item.section==='camera')return;
        body.append(el('p',item.blocking?'field-help error':'field-help',item.text_en));
        if(item.blocking)body.append(field(t('Completa in inglese l’informazione mancante'),resolutions[index]||'',value=>resolutions[index]=value,{multiline:true,maximum:10000}));
      });
    }
    const mapping=el('section');mapping.append(el('h3','',t('Associa le figure ai Subject')));
    const units=snapshot.input.active_units.filter(u=>!u.excluded);
    const required=requiredFigures();
    if(required.size&&!units.length)mapping.append(el('p','action-feedback error',t('Aggiungi i Subject al cut o dalla libreria, poi riapri l’importazione Stage.')));
    for(const figure of manifest.figures.filter(f=>required.has(f.id))){
      mapping.append(field(`${figure.name||figure.id} · ${figure.guide_label}`,mappings[figure.id]||'',value=>{mappings[figure.id]=value;baseChanged();if(textOnly)descriptionText=null;renderPreview();},
        {select:[['',t('Scegli il Subject')],...units.map(u=>[u.subject,`${u.name} · Subject ${u.subject}`])],required:true}));
      for(const [name,state] of [[t('Apertura'),figure.initial_state],[t('Chiusura'),figure.final_state]])if(state){
        const presence={in_frame:t('Interamente in campo'),partially_in_frame:t('Parzialmente in campo'),out_of_frame:t('Fuori campo'),unknown:t('Presenza non determinabile')}[state.presence];
        mapping.append(el('p','field-help',`${name}: ${presence}${state.pose?.description_en?' · '+state.pose.description_en:''}`));
      }
      if(figure.initial_state?.first_visible_time_s!=null)mapping.append(el('p','field-help',`${t('Primo ingresso nel Video')}: ${figure.initial_state.first_visible_time_s} s`));
    }
    if(required.size)body.append(mapping);
    if(needsObjects()&&preview.scene_objects.length){
      const objectSection=el('section');objectSection.append(el('h3','',t('Oggetti di scena e ambiente')),
        el('p','field-help',t('Indica se ogni oggetto è aggiuntivo oppure corrisponde a un elemento già presente nei riferimenti dell’ambiente. La scelta comparirà anche nel testo finale della guida.')));
      for(const obj of selectedObjects()){
        const selected=objects[obj.id]||{relation:'',locator_en:''};
        objectSection.append(field(`${obj.name} · ${obj.guide_shape}`,selected.relation,value=>{objects[obj.id]={...selected,relation:value,source_picture_id:value==='existing'?selected.source_picture_id||null:null};if(value!=='existing')delete objects[obj.id].environment_layout;baseChanged();renderPreview();},
          {select:[['',t('Chiarisci il rapporto con l’ambiente')],['additional',t('È un oggetto aggiuntivo')],['existing',t('È già presente nell’ambiente')],['no_environment_reference',t('Non fornisco riferimenti separati dell’ambiente')]],required:true}));
        if(selected.relation==='existing'){
          objectSection.append(field(t('Immagine di sfondo del prop'),selected.source_picture_id||'',value=>{objects[obj.id]={...objects[obj.id],source_picture_id:value||null};delete objects[obj.id].environment_layout;renderPreview();},{select:[['',t('Solo identificazione testuale')],...environmentPictures(snapshot.input).map(p=>[p.id,`${p.name} · Picture ${p.slot}`])]}));
          if(!textOnly&&selected.source_picture_id){
            objectSection.append(field(t('Disposizione dello sfondo'),selected.environment_layout||'',value=>{setEnvironmentLayout(Object.values(objects),selected.source_picture_id,value);renderPreview();},{select:environmentLayoutChoices()}));
            objectSection.append(el('p','field-help',environmentLayoutHelp()));
          }
          objectSection.append(field(t('Quale oggetto · precisazione in inglese'),selected.locator_en,value=>{objects[obj.id]={...objects[obj.id],locator_en:value};},{multiline:true}));
          objectSection.append(el('p','field-help',t('Scegli lo sfondo oppure identifica l’oggetto in inglese. La precisazione aiuta se ci sono più oggetti simili. Nessun Subject aggiuntivo.')));
        }
      }
      body.append(objectSection);
    }
    if(textOnly){
      const comparison=el('div','stage-description-comparison');
      const original=el('section');original.append(el('h3','',t('Richiesta attuale')),el('pre','stage-guide-text',snapshot.input.request||''));
      const proposal=el('section');proposal.append(field(t('Proposta modificabile'),descriptionText??composed(),value=>descriptionText=value,{multiline:true,maximum:10000,rows:12}));
      comparison.append(original,proposal);body.append(comparison);
      body.append(field(t('Dove applicare il testo'),placement,value=>{placement=value;renderPreview();},{select:[['',t('Scegli come applicare')],['insert',t('Inserisci al cursore')],['append',t('Aggiungi in fondo')],['replace',t('Sostituisci la richiesta')]],required:true}));
      if(placement==='replace')body.append(check(t('Confermo la sostituzione della richiesta attuale dopo il confronto'),replaceRequest,value=>replaceRequest=value));
      body.append(el('p','field-help',t('Dialoghi, blocchi Regia e testo manuale restano protetti. Cambiare associazioni o esclusione camera rigenera la proposta.')));
    }
    if(!textOnly&&preview.description){
      const base=el('section');base.append(el('h3','',t('Richiesta di base da Stage')),
        check(t('Prepara anche la richiesta di base'),prepareRequest,value=>{prepareRequest=value;resolutions={};renderPreview();}));
      base.append(el('p','field-help',t('Usa composizione, azioni e tempi della descrizione Stage. Puoi includere anche le istruzioni camera nella richiesta. Nessun modello viene avviato.')));
      if(prepareRequest){
        if(preview.description.parts.some(p=>p.section==='camera')){
          base.append(check(t('Includi anche le istruzioni camera nella richiesta'),baseIncludeCamera,value=>{
            baseIncludeCamera=value;baseChanged();
            if(!value)for(const [index,item] of preview.description.limitations.entries())if(item.section==='camera')delete resolutions[index];
            renderPreview();
          }),el('p','field-help',t('Aggiunge al testo movimenti, framing, ottica e tempi già descritti da Stage. Il ruolo e l’attivazione della guida Video non cambiano. Rivedi la compatibilità con + Regia.')));
        }else base.append(el('p','field-help',t('La descrizione Stage non contiene istruzioni camera da aggiungere alla richiesta.')));
        base.append(el('p','field-help',t('Completezza dichiarata da Stage:')+' '+t({complete:'Completa',approximate:'Approssimata',incomplete:'Incompleta'}[preview.description.completeness])));
        preview.description.limitations.forEach((item,index)=>{
          if(!item.blocking&&(preview.description_warnings||[]).some(w=>w.text_en===item.text_en))return;
          if(item.code==='group_part_moves'&&(preview.group_warnings||[]).some(w=>w.object_id===item.object_id))return;
          if(!baseIncludeCamera&&item.section==='camera')return;
          base.append(el('p',item.blocking?'field-help error':'field-help',item.text_en));
          if(item.blocking)base.append(field(t('Completa in inglese l’informazione mancante'),resolutions[index]||'',value=>resolutions[index]=value,{multiline:true,maximum:10000}));
        });
        const generate=el('button','secondary',t(baseText===null?'Prepara richiesta di base':'Rigenera base · sostituisce questa anteprima'));generate.type='button';
        generate.disabled=busy;
        generate.addEventListener('click',async()=>{
          if(busy||!current())return;
          busy=true;invalidate();renderFooter();generate.disabled=true;
          try{
            const value=await post(`/api/cuts/${snapshot.cutId}/stage/${preview.id}/request-source`,payload());
            if(!current())return;
            baseText=value.text;baseHash=value.source_hash;renderPreview();
            status.textContent=t('Richiesta di base pronta. Puoi arricchire l’anteprima prima di verificare l’importazione.');
          }catch(error){if(!closed)status.textContent=error.message;}
          finally{busy=false;if(!closed){generate.disabled=false;renderFooter();}}
        });
        base.append(generate);
        if(baseText!==null){
          const comparison=el('div','stage-description-comparison');
          const original=el('section');original.append(el('h3','',t('Richiesta attuale')),el('pre','stage-guide-text',snapshot.input.request||''));
          const proposal=el('section');proposal.append(field(t('Base modificabile · aggiungi i tuoi dettagli'),baseText,value=>baseText=value,{multiline:true,maximum:10000,rows:10}));
          comparison.append(original,proposal);base.append(comparison);
          if(!baseHash)base.append(el('p','field-help error',t('Associazioni, guide o inclusione camera cambiate: rigenera la base. Il testo dell’anteprima resta visibile fino alla rigenerazione.')));
        }
        if(preview.request_previous){
          base.append(check(t('Sostituisci solo il tratto Stage già importato nella richiesta'),replaceBase,value=>replaceBase=value),
            el('p','field-help',t('La sostituzione è consentita solo se il tratto precedente è ancora riconoscibile e invariato. Gli arricchimenti esterni e + Regia restano conservati.')));
        }else base.append(field(t('Dove aggiungere la base'),basePlacement,value=>basePlacement=value,{select:[['append',t('Aggiungi in fondo')],['insert',t('Inserisci al cursore')]]}));
        base.append(el('p','field-help',t('Il testo attuale non viene sostituito. Controlla che azioni e tempi aggiunti siano compatibili con la guida e + Regia.')));
      }
      body.append(base);
    }
    if(textOnly||selectedGuides().some(g=>g.asset.kind==='video'))body.append(check(t(textOnly?'Adotta la durata della descrizione Stage per il cut':'Adotta la durata del Video Stage per il cut'),useDuration,value=>useDuration=value));
    if(!textOnly)body.append(el('p','field-help',t('Applica importazione salva la bozza con i campi locali attuali e le sole aggiunte confermate alla richiesta. Dialoghi e regia sono conservati. Il testo manuale resta separato. Le guide arrivano inattive e da confermare.')));
    renderFooter();
  }
  const post=(path,value)=>request(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(value)});
  file.addEventListener('change',async()=>{
    const chosen=file.files?.[0];if(!chosen||busy||closed)return;
    if(chosen.size>1024**3){status.textContent=t('Il pacchetto Stage supera 1 GiB.');return;}
    busy=true;invalidate();renderFooter();status.textContent=t('Verifica del pacchetto e dei media in corso…');
    const previous=preview;preview=null;body.replaceChildren();
    try{
      if(previous)await request(`/api/cuts/${snapshot.cutId}/stage/${previous.id}`,{method:'DELETE'});
      const value=await request(`/api/cuts/${snapshot.cutId}/stage/preview`,{method:'POST',headers:{'Content-Type':'application/zip','X-Cut-Revision':String(snapshot.revision)},body:chosen});
      if(!current()){
        await request(`/api/cuts/${snapshot.cutId}/stage/${value.id}`,{method:'DELETE'});
        if(!closed)throw new Error(t('La bozza è cambiata. Chiudi questa finestra e riaprila prima di applicare.'));
        return;
      }
      preview=value;choices=initialStageChoices(preview,snapshot);mappings={...preview.suggested_mappings};objects={};
      textOnly=false;includeCamera=true;descriptionText=null;placement='';replaceRequest=false;modeConfirmed=false;resolutions={};
      prepareRequest=Boolean(preview.description&&!preview.previous&&!preview.request_previous);baseIncludeCamera=false;baseText=null;baseHash=null;basePlacement='append';replaceBase=false;
      useDuration=snapshot.input.declared_duration_s==null;replacePrevious=false;replaceEdited=false;
      status.textContent=t('Pacchetto verificato. Scegli guide, slot e associazioni, poi verifica l’importazione.');renderPreview();
    }catch(error){if(!closed)status.textContent=error.message;}
    finally{busy=false;if(!closed)renderFooter();}
  });
  function renderPlan(value){
    review.replaceChildren();review.hidden=false;
    review.append(el('h3','',t('Riepilogo da confermare')));
    if(value.request_before!==undefined){
      if(value.request_include_camera!==undefined)review.append(el('p','field-help',t(value.request_include_camera?'Camera Stage inclusa nella richiesta preparata.':'Camera Stage esclusa dalla richiesta preparata.')));
      review.append(el('strong','',t('Prima')),el('pre','stage-guide-text',value.request_before),el('strong','',t('Dopo')),el('pre','stage-guide-text',value.request_after));
    }
    for(const change of value.changes){
      const item=el('details');item.append(el('summary','',`${t(change.restoring?'Ripristino':change.action==='replace'?'Sostituzione':'Aggiunta')} · ${change.reference.name} · ${change.kind==='image'?'Picture':'Video'} ${change.reference.slot}`));
      if(change.manually_edited)item.append(el('p','field-help error',t('Le modifiche manuali di questa guida saranno sostituite con i valori mostrati sotto.')));
      if(change.previous){item.append(el('strong','',t('Prima')));referenceSummary(item,change.previous,change.kind);}
      item.append(el('strong','',t('Dopo')));referenceSummary(item,change.reference,change.kind);review.append(item);
    }
    review.append(el('p','',`${t('Durata del cut')}: ${value.duration_before??'—'} → ${value.duration_after??'—'} s`));
    for(const warning of value.warnings)review.append(el('p','field-help',t(warning)));
    review.scrollIntoView?.({block:'nearest'});
  }
  function referenceSummary(item,ref,kind){
    const role={camera:'Solo camera',subject_motion:'Movimento dei Subject',camera_and_subject_motion:'Camera e movimento dei Subject',initial_composition:'Composizione iniziale',composition_previz:'Composizione',frame_anchor:'Frame anchor'}[ref.role]||'Guida';
    item.append(el('p','',`${ref.name} · ${kind==='image'?'Picture':'Video'} ${ref.slot} · ${t(role)}`));
    if(ref.description_en)item.append(el('pre','stage-guide-text',ref.description_en));
    for(const mapping of ref.guidance?.mappings||[]){
      const unit=snapshot.input.active_units.find(u=>u.subject===mapping.subject);
      const target=mapping.subject==null?t('Segno camera'):`${unit?.name?unit.name+' · ':''}Subject ${mapping.subject}`;
      item.append(el('p','field-help',`${mapping.figure} → ${target}`));
    }
    for(const prop of ref.guidance?.scene_props||[]){
      const picture=(snapshot.input.pictures||[]).find(p=>p.id===prop.source_picture_id);
      const role={existing:'Già presente nello sfondo',additional:'Oggetto aggiuntivo',no_environment_reference:'Scena senza immagine di sfondo'}[prop.relation];
      const layout=picture?t(prop.environment_layout?'Adatta disposizione alla guida Stage':'Mantieni disposizione della foto'):'';
      item.append(el('p','field-help',`${prop.name} · ${t(role||prop.relation)}${picture?' · '+picture.name+' · Picture '+picture.slot+' · '+layout:''}${prop.locator_en?' · '+prop.locator_en:''}`));
    }
    item.append(el('pre','stage-guide-text',ref.guidance?.prompt_en||''));
  }
  return {
    content,
    bindFooter(submit,cancel){submitButton=submit;cancelButton=cancel;renderFooter();},
    refresh:renderFooter,
    canClose:()=>!applying,
    async submit(){
      if(!current())throw new Error(t('La bozza è cambiata. Chiudi questa finestra e riaprila prima di applicare.'));
      if(busy||!preview||needsReimportConsent())return false;
      if(!plan){
        busy=true;renderFooter();
        try{
          const value=await post(`/api/cuts/${snapshot.cutId}/stage/${preview.id}/plan`,payload());
          if(!current())throw new Error(t('La bozza è cambiata. Chiudi questa finestra e riaprila prima di applicare.'));
          if(value.blockers.length)throw new Error(value.blockers.map(t).join('\n'));
          if(value.already_imported)throw new Error(t('Questo pacchetto Stage è già importato. Nessun duplicato creato.'));
          plan=value;renderPlan(value);status.textContent=t('Rivedi il riepilogo. Solo Applica importazione salva la bozza.');
          return false;
        }finally{busy=false;renderFooter();}
      }
      busy=true;applying=true;onBusy(true);renderFooter();
      try{
        retryBody??={...payload(),command_id:newCommandId(),plan_hash:plan.plan_hash,confirmed:true};
        const view=await post(`/api/cuts/${snapshot.cutId}/stage/${preview.id}/apply`,retryBody);
        if(!current())throw new Error(t('Il contesto è cambiato. Controlla la bozza salvata prima di ripetere l’importazione.'));
        await onApply(view);return true;
      }catch(error){
        if(error.code==='network')status.textContent=t('Risposta non ricevuta. Riprova Applica importazione con lo stesso comando, oppure controlla la bozza salvata sul Mac.');
        else invalidate();
        throw error;
      }finally{applying=false;busy=false;onBusy(false);if(!closed)renderFooter();}
    },
    async close(){closed=true;if(preview)await request(`/api/cuts/${snapshot.cutId}/stage/${preview.id}`,{method:'DELETE'});},
  };
}
