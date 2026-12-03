import {t} from './i18n.js';

export function createUpdates(document, {request, commandId, prepare, confirm, busy=()=>false,
  freeze=()=>{}, reload=()=>location.reload(), schedule=(fn,ms)=>setTimeout(fn,ms)}) {
  const $=id=>document.getElementById(id);
  let state=null, working=false, watching=false, ticks=0, expected=null;
  const progress=$('update-progress');
  progress.addEventListener('cancel',event=>{if(watching)event.preventDefault();});
  const post=(path,body)=>request(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  function render(){
    if(!state)return;
    $('update-version').textContent=t('Versione installata: ')+state.current_version;
    $('update-check').disabled=working||state.busy||!state.local||busy();
    $('update-install').hidden=!state.offer;
    $('update-install').disabled=working||state.busy||!state.can_install||busy();
    $('update-install').textContent=t('Aggiorna alla versione ')+(state.offer?.version||'');
    $('update-notes').hidden=!state.offer;
    $('update-notes-text').textContent=state.offer?.notes||'';
    $('update-status').textContent=state.error?t(state.error):t(state.message||'');
    $('update-status').classList.toggle('error',Boolean(state.error));
    $('update-help').textContent=!state.local?t('Cerca e installa aggiornamenti dal computer che ospita il Compiler.')
      :!state.managed?t('Per aggiornare automaticamente avvia il pacchetto con Avvia o start.py. I sorgenti di sviluppo restano separati.')
      :t('Il programma verifica il pacchetto, crea un backup e prova la nuova versione su una copia dei dati.');
  }
  async function load(){state=await request('/api/updates/status');render();return state;}
  async function check(){
    if(working||busy())return;
    working=true;render();$('update-status').textContent=t('Ricerca degli aggiornamenti in corso…');
    try{state=await post('/api/updates/check',{command_id:commandId()});}
    catch(error){state={...state,error:error.message};}
    finally{working=false;render();}
  }
  function showProgress(){
    freeze(true);watching=true;ticks=0;
    $('update-reconnect').hidden=true;
    $('update-progress-text').textContent=t('Preparazione e riavvio in corso. Lascia aperte questa pagina e la finestra di Avvia.');
    if(!progress.open)progress.showModal();
  }
  async function poll(){
    if(!watching)return;
    ticks++;
    try{
      state=await request('/api/updates/status');render();
      if(!state.busy&&['complete','failed'].includes(state.phase)){
        // Local fields were saved before admission. Reload also replaces old JS after recovery.
        watching=false;reload();return;
      }
      if(state.current_version===expected&&!state.busy){watching=false;reload();return;}
      if(state.message)$('update-progress-text').textContent=t(state.message);
    }catch{
      $('update-progress-text').textContent=t('Preparazione e riavvio in corso. Lascia aperte questa pagina e la finestra di Avvia.');
    }
    if(ticks>=900){
      $('update-progress-text').textContent=t('Il collegamento non è ancora tornato. Lascia aperta la finestra di Avvia e riprova il collegamento.');
      $('update-reconnect').hidden=false;return;
    }
    schedule(poll,1000);
  }
  async function install(){
    if(working||busy()||!state?.offer||!state.can_install)return;
    const offer={...state.offer};
    working=true;render();
    try{
      if(!await confirm(offer.version))return;
      await prepare(); // Saving is explicit and must finish before the server enters maintenance.
      expected=offer.version;
      showProgress(); // Block edits before sending a command that may immediately stop the server.
      const command={command_id:commandId(),offer_id:offer.offer_id,version:offer.version};
      try{state=await post('/api/updates/install',command);}
      catch(error){
        // A lost response must not trigger a second install or release editable fields during restart.
        try{state=await request('/api/updates/status');}
        catch{schedule(poll,1000);return;}
        if(!state.busy&&state.phase!=='complete')throw error;
      }
      schedule(poll,1000);
    }catch(error){
      state={...state,error:error.message};watching=false;
      if(progress.open)progress.close();
      freeze(false);
    }finally{working=false;if(!watching)render();}
  }
  $('update-check').onclick=check;$('update-install').onclick=install;
  $('update-reconnect').onclick=()=>{ticks=0;$('update-reconnect').hidden=true;poll();};
  return {load,check,install,render};
}
