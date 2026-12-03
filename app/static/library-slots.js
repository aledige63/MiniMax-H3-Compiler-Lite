// Il riuso aggiorna il server prima della fusione con la bozza locale.
// Uno slot liberato solo localmente non è ancora libero per quel comando.
export const SAVE_SLOT_CHANGES='La disposizione locale delle immagini è diversa da quella salvata. Salva prima le modifiche agli slot, poi riapri la libreria.';
export const NO_LIBRARY_SLOTS='Gli slot liberi non bastano. Salva le eventuali rimozioni locali o libera altri slot prima del riuso.';

export function planLibrarySlots(localPictures,serverPictures,requiredIds,preferred={}) {
  const local=new Map(localPictures.map(p=>[p.id,p])),server=new Map(serverPictures.map(p=>[p.id,p]));
  const localSlots=new Map(localPictures.map(p=>[p.slot,p.id]));
  const occupied=new Set([...localPictures,...serverPictures].map(p=>p.slot));
  const available=Array.from({length:9},(_,i)=>i+1).filter(slot=>!occupied.has(slot));
  const slots={},allocate=[],restored=[],reserved=new Set();
  const error=message=>({error:message,slots:{},allocate:[],restored:[],available:[]});
  if(localSlots.size!==localPictures.length)return error('La bozza contiene slot immagine duplicati. Assegna uno slot diverso a ciascuna immagine prima del riuso.');
  for(const id of new Set(requiredIds)) {
    const here=local.get(id),saved=server.get(id);
    if(saved) {
      if(!here) {
        if(preferred[id]!==undefined&&preferred[id]!==saved.slot)return error('Uno slot scelto non è più libero o è duplicato. Riapri la libreria e rivedi gli slot.');
        if(localSlots.has(saved.slot)&&localSlots.get(saved.slot)!==id)return error(SAVE_SLOT_CHANGES);
        slots[id]=saved.slot;restored.push(id);
      }
      continue;
    }
    if(here) {
      if(serverPictures.some(p=>p.slot===here.slot&&p.id!==id))return error(SAVE_SLOT_CHANGES);
      slots[id]=here.slot;reserved.add(here.slot);continue;
    }
    allocate.push(id);
  }
  for(const id of allocate) {
    const slot=preferred[id]??available.find(value=>!reserved.has(value));
    if(!Number.isInteger(slot)||!available.includes(slot)||reserved.has(slot))return error(
      preferred[id]!==undefined?'Uno slot scelto non è più libero o è duplicato. Riapri la libreria e rivedi gli slot.':NO_LIBRARY_SLOTS);
    slots[id]=slot;reserved.add(slot);
  }
  return {error:'',slots,allocate,restored,available};
}
