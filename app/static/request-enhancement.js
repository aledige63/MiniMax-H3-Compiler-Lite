import {t} from './i18n.js';

export const enhancementLevels = [
  ['basso','Basso','Aggiunge pochi dettagli precisi già supportati dai riferimenti. Nessuna nuova azione.'],
  ['medio','Medio','Aggiunge dettagli compatibili di ambiente, luce e materiali. Mantiene lo svolgimento originale.'],
  ['alto','Alto','Sviluppa la scena con una breve progressione di gesti, espressioni o cambiamenti ambientali compatibili.'],
  ['massimo','Massimo','Propone una reinterpretazione creativa più estesa, ispirata anche alle immagini. Mantiene idea centrale e vincoli espliciti.'],
];

export const enhancementSnapshotKey = snapshot => JSON.stringify([snapshot.cutId,snapshot.revision,snapshot.input]);

export function createEnhancementDialog({snapshot,getSnapshot,getModel,request,newCommandId,el,button,cameraLabel,onApply,delay=ms=>new Promise(resolve=>setTimeout(resolve,ms))}) {
  const key=enhancementSnapshotKey(snapshot);
  const content=el('div','enhancement-content');
  let selected='medio',generated=null,job=null,busy=false,closed=false,applied=false,edited=false,applying=false;
  let submitButton=null,cancelButton=null,integratedParts=null,concept=null,warnings=[];
  const passageEditors=[];
  const levelSection=el('section','enhancement-levels');
  levelSection.append(el('strong','',t('Livello di arricchimento')));
  const controls=el('div','enhancement-level-row'),choices=el('div','enhancement-level-group');
  choices.setAttribute('role','group');choices.setAttribute('aria-label',t('Livello di arricchimento'));
  const levelButtons=enhancementLevels.map(([id,label])=>{
    const node=button(t(label),'enhancement-level',()=>{selected=id;render();});node.dataset.level=id;choices.append(node);return node;
  });
  const generate=button(t('Genera proposta'),'button primary small',()=>void generateProposal());
  generate.dataset.enhancementGenerate='true';controls.append(choices,generate);
  const description=el('p','field-help');
  levelSection.append(controls,description,el('p','field-help',t('Regia, identità e indicazioni esplicite restano vincolanti a ogni livello.')));
  content.append(levelSection);
  const tools=el('div','enhancement-tools');
  const mode=el('span','');const highlightWrap=el('label','check-label');
  const highlight=el('input');highlight.type='checkbox';highlight.checked=true;
  highlightWrap.append(highlight,el('span','',t('Evidenzia aggiunte')));tools.append(mode,highlightWrap);content.append(tools);
  function sourceView(text=snapshot.input.request){
    const view=el('div','enhancement-source');let previous=0;
    for(const match of text.matchAll(/\[\[regia:(c[1-9][0-9]*)\]\]/g)){
      view.append(document.createTextNode(text.slice(previous,match.index)));
      const block=(snapshot.input.camera_blocks||[]).find(block=>block.id===match[1]);
      const chip=el('span','request-camera-block',block?cameraLabel(block.camera):t('Regia non disponibile'));
      view.append(chip);previous=match.index+match[0].length;
    }
    view.append(document.createTextNode(text.slice(previous)));return view;
  }
  const columns=el('div','enhancement-columns');
  for(const [label,proposal] of [[t('Testo originale'),false],[t('Proposta'),true]]){
    const column=el('section','enhancement-column');column.append(el('h3','',label));
    const body=el('div','enhancement-textbox');body.append(sourceView());
    if(proposal)body.dataset.enhancementProposal='true';
    column.append(body);columns.append(column);
  }
  const proposalBox=columns.querySelector('[data-enhancement-proposal]');
  const proposalSource=proposalBox.querySelector('.enhancement-source');
  const conceptView=el('p','field-help enhancement-concept');conceptView.hidden=true;proposalBox.prepend(conceptView);
  const integratedBox=el('div','enhancement-integrated');integratedBox.hidden=true;proposalBox.append(integratedBox);
  function editedParts(){return integratedParts?.map((part,i)=>({...part,text:passageEditors[i]?.value??part.text}));}
  function proposalText(){return integratedParts?editedParts().filter(part=>part.kind!=='source').map(part=>part.text).join(' '):additions.value;}
  function showIntegrated(parts){
    integratedParts=parts;passageEditors.length=0;integratedBox.replaceChildren();
    parts.forEach((part,i)=>{
      if(part.kind==='source'){integratedBox.append(sourceView(part.text));return;}
      const field=el('label','field enhancement-additions');field.append(el('span','',t('Sviluppo creativo · modificabile')));
      const input=el('textarea');input.value=part.text;input.rows=Math.min(8,Math.max(3,Math.ceil(part.text.length/70)));input.maxLength=6000;
      input.setAttribute('aria-label',t('Sviluppo creativo modificabile')+' '+(i+1));
      input.addEventListener('input',()=>{edited=true;render();});field.append(input);passageEditors[i]=input;integratedBox.append(field);
    });
  }
  const placeholder=el('p','field-help',t('Genera una proposta con il livello scelto. Il testo originale resterà conservato.'));
  const additionLabel=el('label','field enhancement-additions');additionLabel.append(el('span','',t('Dettagli aggiunti · modificabili')));
  const additions=el('textarea');additions.rows=6;additions.maxLength=6000;additions.setAttribute('aria-label',t('Dettagli aggiunti modificabili'));
  additionLabel.append(additions);proposalBox.append(placeholder,additionLabel);content.append(columns);
  const status=el('p','enhancement-status');status.setAttribute('role','status');status.setAttribute('aria-live','polite');
  const error=el('p','action-feedback error');error.setAttribute('role','alert');
  const warning=el('p','action-feedback enhancement-warning');warning.setAttribute('role','status');warning.hidden=true;
  content.append(status,warning,error,el('p','field-help',t('Originale e blocchi restano protetti. In Massimo i nuovi sviluppi sono inseriti nella proposta completa. Puoi modificarli. Applica aggiorna solo la richiesta; salva o compila quando vuoi.')));
  const current=()=>!closed&&enhancementSnapshotKey(getSnapshot())===key;
  const command=extra=>({command_id:newCommandId(),expected_revision:snapshot.revision,...extra});
  const post=(path,body)=>request(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  const discard=async target=>{
    if(target)await post(`/api/cuts/${snapshot.cutId}/enhancement/${target.id}/dismiss`,command({}));
  };
  function render(){
    for(const [i,node] of levelButtons.entries()){node.setAttribute('aria-pressed',String(enhancementLevels[i][0]===selected));node.disabled=applying;}
    description.textContent=t(enhancementLevels.find(level=>level[0]===selected)[2]);
    generate.disabled=busy||applying||!current();generate.textContent=busy?t(job?.status==='running'?'Generazione in corso…':'In coda…'):t(generated?'Rigenera proposta':'Genera proposta');
    generate.classList.toggle('primary',!generated);generate.classList.toggle('secondary',Boolean(generated));
    mode.textContent=generated?t('Livello della proposta')+' · '+t(enhancementLevels.find(level=>level[0]===generated)[1]):t('Confronto della richiesta');
    placeholder.hidden=Boolean(generated);additionLabel.hidden=!generated||Boolean(integratedParts);highlight.disabled=!generated;
    warning.hidden=!generated||!warnings.length;warning.textContent=warnings.map(message=>t(message)).join(' ');
    conceptView.hidden=!generated||!concept;conceptView.textContent=concept?t('Idea proposta')+' · '+concept:'';
    proposalSource.hidden=Boolean(generated&&integratedParts);integratedBox.hidden=!generated||!integratedParts;
    for(const input of passageEditors)if(input)input.disabled=applying;
    content.classList.toggle('enhancement-highlight',highlight.checked);
    status.textContent=busy?t('La richiesta originale resta conservata durante la generazione.'):!current()?t('La bozza è cambiata. Chiudi questa finestra e riaprila prima di applicare.'):generated&&generated!==selected?t('Livello cambiato: rigenera la proposta prima di applicarla.'):generated?t(edited?'Proposta modificata da te. Rivedi le aggiunte prima di applicare.':'Proposta pronta da rivedere. Originale e blocchi conservati.'):t('Nessuna proposta generata.');
    additions.disabled=applying;
    if(submitButton)submitButton.disabled=busy||applying||!current()||!generated||generated!==selected||!proposalText().trim()||(integratedParts&&passageEditors.some(input=>input&&!input.value.trim()))||job?.status!=='succeeded';
    if(cancelButton)cancelButton.textContent=t(generated||busy?'Scarta':'Annulla');
  }
  async function generateProposal(){
    if(busy||applying||closed)return;
    error.textContent='';
    if(!current()){render();return;}
    const model=getModel();
    if(!model){error.textContent=t('Scegli un modello testo in Impostazioni utente prima di arricchire la richiesta.');return;}
    const level=selected,previous=job;job=null;generated=null;integratedParts=null;concept=null;warnings=[];busy=true;render();
    try{
      await discard(previous);
      if(closed)return;
      job=await post(`/api/cuts/${snapshot.cutId}/enhancement`,command({level,input:snapshot.input,model}));
      if(closed){await discard(job);return;}
      while(['queued','running'].includes(job.status)){
        render();await delay(600);if(closed)return;
        job=await request(`/api/assistance/jobs/${job.id}`);
      }
      if(closed)return;
      if(!current()||job.stale)throw new Error(t('La bozza è cambiata. Chiudi questa finestra e riaprila prima di applicare.'));
      if(job.status!=='succeeded'||job.result?.status!=='proposal')throw new Error([...(job.result?.issues||[t('Nessuna proposta utilizzabile. Riprova esplicitamente.')]).map(message=>t(message)),...(job.result?.enhancement_pose_review?.status==='conflict'&&job.result.enhancement_pose_review.note?[job.result.enhancement_pose_review.note]:[])].join(' '));
      concept=job.result.enhancement_concept||null;warnings=job.result.warnings||[];
      if(job.result.enhancement_mode==='integrated')showIntegrated(job.result.enhancement_parts);
      else additions.value=job.result.text;generated=level;edited=false;
    }catch(cause){if(!closed)error.textContent=cause.message;}
    finally{busy=false;if(!closed)render();}
  }
  additions.addEventListener('input',()=>{edited=true;render();});highlight.addEventListener('change',render);
  render();
  return {
    content,
    refresh:render,
    bindFooter(submit,cancel){submitButton=submit;cancelButton=cancel;render();},
    async apply(){
      if(!current()||busy||applying||!generated||generated!==selected||job?.status!=='succeeded')throw new Error(t('La proposta non è più applicabile. Generala di nuovo.'));
      applying=true;render();
      try{
        const response=await post(`/api/cuts/${snapshot.cutId}/enhancement/${job.id}/apply`,command({additions:proposalText(),...(integratedParts?{parts:editedParts()}: {})}));
        if(!current())throw new Error(t('La bozza è cambiata. Chiudi questa finestra e riaprila prima di applicare.'));
        onApply(response.request);applied=true;
      }finally{applying=false;if(!closed)render();}
    },
    async close(){closed=true;if(!applied)await discard(job);},
  };
}
