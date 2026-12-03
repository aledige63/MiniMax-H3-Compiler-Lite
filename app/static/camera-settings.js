// Scelte locali del popup: nessuna modifica della bozza prima di Inserisci/Applica.
export function cameraFocusSubjects(camera) {
  const focus=camera?.focus||{};
  return ['target','from_target','to_target'].map(key=>focus[key]?.subject).filter(Number.isInteger);
}

export function hasCameraExtras(camera) {
  const o=camera?.optics||{},f=camera?.focus||{};
  return Boolean(o.lens||o.character||o.look||o.focal_mm||o.aperture||o.camera_model?.trim()||o.reset_fields?.length||f.depth||f.mode);
}

export function normalizeCameraSettings(camera) {
  if(camera.optics&&!hasCameraExtras({optics:camera.optics}))delete camera.optics;
  if(camera.focus&&!camera.focus.depth&&!camera.focus.mode)delete camera.focus;
  return camera;
}

export function cameraExtraLabels(camera,options,t=x=>x) {
  const labels=[],o=camera?.optics||{},f=camera?.focus||{};
  const label=(group,value)=>(options[group]||[]).find(item=>item.value===value)?.label;
  for(const [key,group] of [['lens','optics_lens'],['character','optics_character'],['look','camera_look']]) {
    if(o[key]==='reset')labels.push(t('Rimuovi indicazione')+' · '+t({lens:'Ottica',character:'Carattere ottico',look:'Resa dell’immagine'}[key]));
    else if(label(group,o[key]))labels.push(t(label(group,o[key])));
  }
  if(o.focal_mm)labels.push(`${o.focal_mm} mm`);
  if(o.aperture)labels.push(`f/${o.aperture}`);
  if(o.camera_model?.trim())labels.push(o.camera_model.trim());
  for(const field of o.reset_fields||[])labels.push(t('Rimuovi indicazione')+' · '+t({focal_mm:'Focale',aperture:'Diaframma',camera_model:'Camera / obiettivo di riferimento'}[field]));
  if(f.depth)labels.push(t('Profondità di campo')+' · '+(f.depth==='reset'?t('Rimuovi indicazione'):t(label('depth_of_field',f.depth)||f.depth)));
  const target=value=>value?.subject?`Subject ${value.subject}`+(value.detail&&value.detail!=='subject'?' · '+t(label('focus_detail',value.detail)||value.detail):''):t('Scegli il Subject');
  if(f.mode==='rack')labels.push(t('Cambio di fuoco')+' · '+target(f.from_target)+' → '+target(f.to_target)+(f.duration_s?' · '+f.duration_s+' s':f.speed?' · '+t(label('focus_speed',f.speed)||f.speed):''));
  else if(f.mode==='reset')labels.push(t('Fuoco')+' · '+t('Rimuovi indicazione'));
  else if(f.mode)labels.push(t(label('focus_mode',f.mode)||f.mode)+' · '+target(f.target));
  return labels;
}

export function cameraSettingsError(camera,subjects) {
  const o=camera?.optics||{},f=camera?.focus||{};
  if(o.focal_mm&&o.lens&&o.lens!=='reset') {
    const family=o.focal_mm<40?'wide':o.focal_mm>70?'tele':'normal';
    if(family!==o.lens)return 'La focale equivalente non corrisponde alla categoria dell’ottica. Rivedi Ottica e resa.';
  }
  if(f.mode==='rack') {
    if(!f.from_target?.subject||!f.to_target?.subject)return 'Scegli partenza e destinazione del cambio di fuoco.';
    if(f.from_target.subject===f.to_target.subject&&(f.from_target.detail||'subject')===(f.to_target.detail||'subject'))return 'Partenza e destinazione del cambio di fuoco devono essere distinte.';
    if(f.duration_s!==null&&f.duration_s!==undefined&&(!Number.isFinite(f.duration_s)||f.duration_s<=0||f.duration_s>15))return 'La durata del cambio di fuoco deve essere maggiore di zero e al massimo 15 secondi.';
  }else if(['subject','plane'].includes(f.mode)&&!f.target?.subject)return 'Scegli il bersaglio del fuoco.';
  for(const key of ['target','from_target','to_target']) {
    const target=f[key];if(!target?.subject)continue;
    const unit=subjects.find(unit=>unit.subject===target.subject&&!unit.excluded);
    if(!unit)return 'Il bersaglio del fuoco deve essere un Subject attivo.';
    if(['face','eyes'].includes(target.detail)&&unit.role!=='character')return 'Volto e occhi richiedono un Subject Personaggio. Scegli un altro dettaglio per questo bersaglio.';
  }
  if(o.camera_model&&(/[<>{}\r\n]/.test(o.camera_model)||/\[Shot|\[\[|\b\w+_\w+\s*:|\bsummary\s*:/.test(o.camera_model)))return 'Il riferimento camera/obiettivo deve essere un nome su una riga, senza tag o sezioni.';
  return '';
}

export function renderCameraSettings(host,camera,options,subjects,{t=x=>x,tab='ripresa',onTab=()=>{},onChange=()=>{}}={}) {
  const doc=host.ownerDocument;
  const ui={tab,advanced:false,notes:Boolean(camera.notes?.trim()),transition:camera.focus?.duration_s!==null&&camera.focus?.duration_s!==undefined?'duration':camera.focus?.speed?'speed':'request'};
  let sequence=0;
  const el=(tag,cls,text)=>{const node=doc.createElement(tag);if(cls)node.className=cls;if(text)node.textContent=text;return node;};
  const optics=()=>camera.optics||={};
  const focus=()=>camera.focus||={};
  const error=()=>cameraSettingsError(camera,subjects)||(ui.transition==='duration'&&camera.focus?.mode==='rack'&&camera.focus.duration_s==null?'Scegli la durata del cambio di fuoco.':'');
  function changed(redraw=true) {if(redraw)render();onChange(error());}
  function select(parent,label,value,choices,key,callback) {
    const wrapper=el('label','field'),caption=el('span','',t(label)),control=el('select');
    control.id='camera-setting-'+(++sequence);control.dataset.cameraField=key;
    for(const [value,text] of choices){const option=el('option','',text);option.value=String(value);control.append(option);}
    control.value=String(value??'');wrapper.append(caption,control);parent.append(wrapper);
    control.onchange=()=>callback(control.value);return control;
  }
  function input(parent,label,value,key,callback,{type='text',maxLength=200,min, max,step}={}) {
    const wrapper=el('label','field'),control=el('input');control.type=type;control.value=value??'';control.dataset.cameraField=key;
    if(type==='text')control.maxLength=maxLength;
    for(const [name,value] of Object.entries({min,max,step}))if(value!==undefined)control[name]=value;
    wrapper.append(el('span','',t(label)),control);parent.append(wrapper);
    control.oninput=()=>{callback(control.value);changed(false);};return control;
  }
  const choices=group=>(options[group]||[]).map(item=>[item.value,t(item.label)]);
  const inherit=[['',t('Non modificare')]],reset=[['reset',t('Non specificare da qui')]];
  const help=(parent,text)=>parent.append(el('p','field-help',t(text)));
  function extraSelect(parent,label,key,group,obj) {
    select(parent,label,obj[key]||'',[...inherit,...choices(group),...reset],key,value=>{obj[key]=value||null;changed();});
  }
  function targetFields(parent,key,label) {
    const f=focus(),current=f[key]||{};
    select(parent,label,current.subject||'',[['',t('Scegli il Subject')],...subjects.filter(unit=>!unit.excluded||unit.subject===current.subject).map(unit=>[unit.subject,`${unit.name} · Subject ${unit.subject}${unit.excluded?' · '+t('escluso'):''}`])],key+'.subject',value=>{
      if(!value)f[key]=null;
      else {const unit=subjects.find(unit=>unit.subject===Number(value));f[key]={subject:Number(value),detail:unit?.role==='character'?current.detail||'subject':'subject'};}
      changed();
    });
    const unit=subjects.find(unit=>unit.subject===current.subject);
    const details=choices('focus_detail').filter(([key])=>unit?.role==='character'||!['face','eyes'].includes(key));
    select(parent,key==='from_target'?'Dettaglio di partenza':key==='to_target'?'Dettaglio di arrivo':'Dettaglio',current.detail||'subject',details,key+'.detail',value=>{
      if(f[key])f[key].detail=value;changed();
    }).disabled=!current.subject;
  }
  function render() {
    const focused=host.contains(doc.activeElement)?doc.activeElement.dataset.cameraField:null;
    const priorAdvanced=host.querySelector('.camera-advanced'),priorNotes=host.querySelector('.camera-notes');
    if(priorAdvanced)ui.advanced=priorAdvanced.open;
    if(priorNotes)ui.notes=priorNotes.open;
    sequence=0;host.replaceChildren();
    const tabs=el('div','camera-tabs');tabs.setAttribute('role','tablist');tabs.setAttribute('aria-label',t('Impostazioni della regia'));
    for(const [key,label] of [['ripresa','Ripresa'],['ottica','Ottica e resa'],['fuoco','Fuoco']]) {
      const button=el('button','button camera-tab',t(label));button.type='button';button.id='camera-tab-'+key;
      button.setAttribute('role','tab');button.setAttribute('aria-selected',String(ui.tab===key));button.setAttribute('aria-controls','camera-settings-panel');
      button.onclick=()=>{ui.tab=key;onTab(key);render();host.querySelector('#camera-tab-'+key)?.focus();};tabs.append(button);
    }
    tabs.onkeydown=event=>{
      if(!['ArrowLeft','ArrowRight','Home','End'].includes(event.key))return;
      event.preventDefault();const keys=['ripresa','ottica','fuoco'];let index=keys.indexOf(ui.tab);
      index=event.key==='Home'?0:event.key==='End'?2:(index+(event.key==='ArrowRight'?1:2))%3;
      tabs.querySelector('#camera-tab-'+keys[index]).click();
    };
    host.append(tabs);
    const panel=el('div','camera-tab-panel');panel.id='camera-settings-panel';panel.setAttribute('role','tabpanel');panel.setAttribute('aria-labelledby','camera-tab-'+ui.tab);host.append(panel);
    const grid=el('div','two-fields');panel.append(grid);
    if(ui.tab==='ripresa') {
      for(const [key,label] of [['framing','Inquadratura'],['angle','Angolazione / punto di vista'],['movement','Movimento camera']])select(grid,label,camera[key]||'',[...inherit,...choices(key)],key,value=>{
        camera[key]=value||null;if(key==='movement'&&(!value||value==='static')){camera.amplitude=null;camera.speed=null;}changed();
      });
      select(grid,'Soggetto della ripresa / del movimento',camera.subject||'',[['',t('Come nella richiesta')],...subjects.filter(unit=>!unit.excluded||unit.subject===camera.subject).map(unit=>[unit.subject,`${unit.name} · Subject ${unit.subject}`])],'subject',value=>{camera.subject=value?Number(value):null;changed();});
      if(camera.movement&&camera.movement!=='static')for(const [key,label] of [['amplitude','Ampiezza del movimento'],['speed','Velocità del movimento']])select(grid,label,camera[key]||'',[['',t('Non specificata')],...choices(key)],key,value=>{camera[key]=value||null;changed();});
      help(panel,'Il blocco continua lo Shot. Tempi e inizio delle azioni restano nella richiesta.');
      const details=el('details','camera-notes');details.open=ui.notes;details.append(el('summary','',t('Note di regia')));
      const wrapper=el('label','field'),textarea=el('textarea');textarea.rows=2;textarea.maxLength=1200;textarea.value=camera.notes||'';textarea.dataset.cameraField='notes';
      wrapper.append(el('span','',t('Note di regia · facoltative, in italiano')),textarea);details.append(wrapper);panel.append(details);
      textarea.oninput=()=>{camera.notes=textarea.value;changed(false);};
    }else if(ui.tab==='ottica') {
      const o=optics();
      extraSelect(grid,'Ottica','lens','optics_lens',o);extraSelect(grid,'Carattere ottico','character','optics_character',o);extraSelect(grid,'Resa dell’immagine','look','camera_look',o);
      help(panel,'Ottica e resa restano attive fino alla modifica successiva.');
      const details=el('details','camera-advanced');details.open=ui.advanced||Boolean(cameraSettingsError(camera,subjects)&&o.focal_mm);details.append(el('summary','',t('Opzioni avanzate')));
      const advanced=el('div','two-fields');details.append(advanced);panel.append(details);
      const advancedSelect=(label,key,values)=>select(advanced,label,o.reset_fields?.includes(key)?'reset':o[key]??'',[...inherit,...values,...reset],key,value=>{
        o.reset_fields=(o.reset_fields||[]).filter(field=>field!==key);
        if(value==='reset'){o[key]=null;o.reset_fields.push(key);}else o[key]=value?Number(value):null;
        changed();
      });
      advancedSelect('Focale iniziale · equivalente 35 mm','focal_mm',[24,35,50,85,135].map(value=>[value,value+' mm']));
      advancedSelect('Diaframma · facoltativo','aperture',[1.4,2.8,4,8].map(value=>[value,'f/'+value]));
      const modelWrap=el('div','camera-model-field');details.append(modelWrap);
      input(modelWrap,'Camera / obiettivo di riferimento · facoltativo',o.camera_model||'','camera_model',value=>{o.camera_model=value;o.reset_fields=(o.reset_fields||[]).filter(field=>field!=='camera_model');const resetBox=host.querySelector('.camera-model-reset input');if(resetBox)resetBox.checked=false;});
      const remove=el('label','check camera-model-reset'),check=el('input');check.type='checkbox';check.checked=!!o.reset_fields?.includes('camera_model');remove.append(check,doc.createTextNode(t('Non specificare il riferimento camera da qui')));details.append(remove);
      check.onchange=()=>{o.reset_fields=(o.reset_fields||[]).filter(field=>field!=='camera_model');if(check.checked){o.camera_model='';o.reset_fields.push('camera_model');}changed();};
      help(details,'Riferimenti di resa visiva; il risultato va verificato nella generazione.');
    }else {
      const f=focus();extraSelect(grid,'Profondità di campo','depth','depth_of_field',f);
      select(grid,'Gestione del fuoco',f.mode||'',[...inherit,...choices('focus_mode'),...reset],'focus.mode',value=>{
        const target=f.target;f.mode=value||null;f.target=['subject','plane'].includes(value)?target||null:null;
        f.from_target=null;f.to_target=null;f.duration_s=null;f.speed=null;ui.transition='request';changed();
      });
      if(['subject','plane'].includes(f.mode)) {
        targetFields(grid,'target',f.mode==='plane'?'Bersaglio iniziale del piano':'Soggetto a fuoco');
        help(panel,f.mode==='plane'?'Il piano resta fermo: un soggetto che si allontana può uscire dal fuoco.':'Segue il soggetto mantenendolo a fuoco, anche se si muove.');
      }else if(f.mode==='rack') {
        const rack=el('div','two-fields camera-rack');panel.append(rack);targetFields(rack,'from_target','Da');targetFields(rack,'to_target','A');
        const targetControls=[...rack.children];rack.append(targetControls[0],targetControls[2],targetControls[1],targetControls[3]);
        select(rack,'Transizione',ui.transition,[['request',t('Come nella richiesta')],['duration',t('Durata esplicita')],['speed',t('Velocità indicativa')]],'transition',value=>{ui.transition=value;f.duration_s=null;f.speed=null;changed();});
        if(ui.transition==='duration')input(rack,'Durata · secondi',f.duration_s??'','duration_s',value=>{f.duration_s=value===''?null:Number(value);},{type:'number',min:0.1,max:15,step:0.1});
        else if(ui.transition==='speed')select(rack,'Velocità del cambio di fuoco',f.speed||'',[['',t('Non specificata')],...choices('focus_speed')],'focus.speed',value=>{f.speed=value||null;changed();});
        help(panel,'Al termine mantiene a fuoco la destinazione. Il cambio non introduce uno stacco.');
      }
    }
    if(focused)host.querySelector(`[data-camera-field="${focused}"]`)?.focus();
  }
  render();return {render,error};
}
