import {t} from './i18n.js';

export function createServerControl(document, {request, commandId, prepare, confirm, busy=()=>false,
  freeze=()=>{}, reload=()=>location.reload(), schedule=(fn,ms)=>setTimeout(fn,ms)}) {
  const $=id=>document.getElementById(id), progress=$('restart-progress');
  let state=null, working=false, watching=false, ticks=0, previous=null;
  function render(){
    $('server-restart').disabled=working||watching||busy()||!state?.available||state?.busy||state?.restarting;
    $('restart-help').textContent=t(!state?.available
      ? 'Riavvio non disponibile con questo avvio. Usa Avvia, start.py o scripts.serve.'
      : state.restarting ? 'Riavvio già in corso. Attendi il collegamento.'
      : state.busy ? 'Attendi la fine di compilazioni, analisi, verifiche e aggiornamenti prima di riavviare.'
      : 'Riavvia soltanto il Compiler. Il collegamento sarà interrotto per tutti i dispositivi connessi.');
  }
  async function load(){state=await request('/api/server/status');render();return state;}
  function finish(){watching=false;if(progress.open)progress.close();freeze(false);render();}
  async function poll(){
    if(!watching)return;
    ticks++;
    try{
      state=await request('/api/server/status');
      if(!watching)return;
      // An old process can still answer while draining. A different instance
      // is required, even when the POST response was lost.
      if(state.instance_id!==previous&&!state.restarting){watching=false;reload();return;}
    }catch{}
    if(!watching)return;
    if(ticks>=60){
      $('restart-progress-text').textContent=t('Il collegamento non è ancora tornato. Se l’indirizzo IP è cambiato, usa il nome del computer o verifica gli indirizzi sul server.');
      $('restart-reconnect').hidden=false;$('restart-close').hidden=false;return;
    }
    schedule(poll,1000);
  }
  async function restart(){
    if(working||watching||busy())return;
    working=true;render();$('restart-status').textContent='';
    try{
      await load();
      if(!state.available||state.busy||state.restarting)throw new Error(t($('restart-help').textContent));
      previous=state.instance_id;
      if(!await confirm())return;
      await prepare();
      freeze(true);watching=true;ticks=0;
      $('restart-reconnect').hidden=true;$('restart-close').hidden=true;
      $('restart-progress-text').textContent=t('Riavvio in corso… La pagina si ricollegherà automaticamente.');
      progress.showModal();
      try{
        state=await request('/api/server/restart',{method:'POST',headers:{'Content-Type':'application/json'},
          body:JSON.stringify({command_id:commandId(),instance_id:previous,confirmed:true})});
      }catch(error){
        // Only a definitive server rejection releases the editor. Network
        // uncertainty is reconciled by polling, never by repeating the POST.
        if((error.status>=400&&error.status<500) || error.status===503)throw error;
      }
      schedule(poll,1000);
    }catch(error){finish();$('restart-status').textContent=error.message;}
    finally{working=false;render();}
  }
  progress.addEventListener('cancel',event=>{if(watching)event.preventDefault();});
  $('server-restart').onclick=restart;
  $('restart-reconnect').onclick=()=>{ticks=0;$('restart-reconnect').hidden=true;$('restart-close').hidden=true;poll();};
  $('restart-close').onclick=finish;
  return {load,restart,render};
}
