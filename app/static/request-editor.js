// Editor locale: testo canonico e blocchi atomici, senza HTML proveniente dall'esterno.
import {cameraFocusSubjects} from './camera-settings.js?v=optics-focus-v2';
export const cameraMarker = id => `[[regia:${id}]]`;
export function cameraMarkers(text) { return [...text.matchAll(/\[\[regia:(c[1-9][0-9]*)\]\]/g)]; }
export function nextCameraId(blocks) {
  const ids = new Set(blocks.map(block => block.id));
  let n = 1; while (ids.has(`c${n}`)) n++;
  return `c${n}`;
}

export function createRequestEditor(root, {getBlocks, setBlocks, getKey, blockLabel, editBlock, getCamera=()=>null, setCamera=()=>{}, getScope=()=>null, clipboardIssue=()=>{}, translate = value => value}) {
  const doc = root.ownerDocument;
  let text = '', disabled = false, key = null, remembered = {start:0,end:0};
  let history = [], historyAt = -1, composing = false;
  const clone = value => structuredClone(value);
  const registry = () => getBlocks() || [];
  function serial(node) {
    if (node.nodeType === 3) return node.data;
    if (node.dataset?.cameraId) return cameraMarker(node.dataset.cameraId);
    if (node.nodeName === 'BR') return '\n';
    const content = [...node.childNodes].map(serial).join('');
    return node !== root && ['DIV','P'].includes(node.nodeName) ? content+'\n' : content;
  }
  function pointOffset(node, offset) {
    let total = 0, found = false;
    function visit(current) {
      if (found) return;
      if (current === node) {
        if (current.nodeType === 3) total += offset;
        else total += [...current.childNodes].slice(0, offset).map(serial).join('').length;
        found = true; return;
      }
      if (current.nodeType === 3 || current.dataset?.cameraId || current.nodeName === 'BR') total += serial(current).length;
      else {
        for (const child of current.childNodes) visit(child);
        if (!found && current!==root && ['DIV','P'].includes(current.nodeName)) total++;
      }
    }
    visit(root); return Math.min(total,text.length);
  }
  function selection() {
    const sel = doc.getSelection();
    if (sel?.rangeCount && root.contains(sel.anchorNode) && root.contains(sel.focusNode)) {
      const range = sel.getRangeAt(0);
      remembered = {start:pointOffset(range.startContainer,range.startOffset),end:pointOffset(range.endContainer,range.endOffset)};
    }
    return {...remembered};
  }
  function domPoint(offset) {
    let remaining = Math.max(0,Math.min(offset,text.length));
    const nodes = [...root.childNodes];
    for(let i=0;i<nodes.length;i++) {
      const node=nodes[i], size=serial(node).length;
      if(remaining<=size) {
        if(node.nodeType===3)return [node,remaining];
        return [root,i+(remaining>0?1:0)];
      }
      remaining-=size;
    }
    return [root,nodes.length];
  }
  function select(start,end=start) {
    remembered={start:Math.max(0,Math.min(start,text.length)),end:Math.max(0,Math.min(end,text.length))};
    const range=doc.createRange();
    range.setStart(...domPoint(remembered.start));range.setEnd(...domPoint(remembered.end));
    const sel=doc.getSelection();sel.removeAllRanges();sel.addRange(range);
  }
  function paint() {
    const nodes=[], blocks=new Map(registry().map(block=>[block.id,block]));let previous=0;
    for(const match of cameraMarkers(text)) {
      nodes.push(doc.createTextNode(text.slice(previous,match.index)));
      const chip=doc.createElement('span');chip.contentEditable='false';chip.dataset.cameraId=match[1];
      chip.className='request-camera-block'+(blocks.has(match[1])?'':' unresolved');
      chip.setAttribute('role','button');chip.setAttribute('tabindex',disabled?'-1':'0');
      chip.setAttribute('aria-disabled',String(disabled));
      chip.textContent=blocks.has(match[1])?blockLabel(blocks.get(match[1]).camera):translate('Regia non disponibile');
      chip.setAttribute('aria-label',translate('Modifica blocco Regia')+': '+chip.textContent);
      nodes.push(chip);previous=match.index+match[0].length;
    }
    nodes.push(doc.createTextNode(text.slice(previous)));
    root.replaceChildren(...nodes);
  }
  function snapshot() { return {text,blocks:clone(registry()),camera:clone(getCamera()),selection:{...remembered}}; }
  function syncCamera() {
    if(historyAt>=0&&JSON.stringify(history[historyAt].camera)!==JSON.stringify(getCamera())) {
      // I controlli generali hanno una propria modifica: annullare il testo non
      // deve annullare incidentalmente una scelta effettuata fuori dall'editor.
      for(const state of history)state.camera=clone(getCamera());
    }
  }
  function record() {
    const current=snapshot();
    if(historyAt>=0&&JSON.stringify([history[historyAt].text,history[historyAt].blocks,history[historyAt].camera])===JSON.stringify([text,current.blocks,current.camera]))return;
    history=history.slice(0,historyAt+1);history.push(current);
    // Cronologia dell'editor del cut corrente, mai condivisa con altri cut.
    if(history.length>150)history.shift();historyAt=history.length-1;
  }
  function prune() {
    const used=new Set(cameraMarkers(text).map(match=>match[1]));
    setBlocks(registry().filter(block=>used.has(block.id)));
  }
  function notify() { root.dispatchEvent(new Event('input',{bubbles:true})); }
  function load(value) {
    const nextKey=getKey();
    if(nextKey!==key) {key=nextKey;history=[];historyAt=-1;remembered={start:0,end:0};}
    if(text!==value || !history.length) {
      text=value;remembered={start:Math.min(remembered.start,text.length),end:Math.min(remembered.end,text.length)};
      paint();
      if(!history.length)record();
      else {history=[];historyAt=-1;record();}
    } else {
      const keep=doc.activeElement===root;const pos=selection();paint();if(keep)select(pos.start,pos.end);
      if(JSON.stringify(history[historyAt]?.blocks)!==JSON.stringify(registry())){history=[];historyAt=-1;record();}
    }
  }
  function replace(replacement,start,end,notifyChange=false,blocks=null,programmatic=false) {
    if(disabled&&!programmatic)return;
    const was=selection();if(historyAt>=0)history[historyAt].selection=was;
    text=text.slice(0,start)+replacement+text.slice(end);
    if(blocks)setBlocks(clone(blocks));prune();paint();root.focus();select(start+replacement.length);
    record();if(notifyChange)notify();
  }
  function travel(delta) {
    const next=historyAt+delta;if(next<0||next>=history.length||disabled)return;
    historyAt=next;const state=history[next];text=state.text;setBlocks(clone(state.blocks));setCamera(clone(state.camera));paint();root.focus();
    select(state.selection.start,state.selection.end);notify();
  }
  Object.defineProperties(root,{
    value:{get:()=>text,set:value=>load(String(value))},
    selectionStart:{get:()=>selection().start},selectionEnd:{get:()=>selection().end},
    disabled:{get:()=>disabled,set:value=>{disabled=Boolean(value);root.contentEditable=String(!disabled);root.setAttribute('aria-disabled',String(disabled));root.querySelectorAll('[data-camera-id]').forEach(el=>{el.tabIndex=disabled?-1:0;el.setAttribute('aria-disabled',String(disabled));});}}
  });
  root.setSelectionRange=(start,end)=>select(start,end);
  root.setRangeText=(replacement,start,end)=>replace(replacement,start,end,false,null,true);
  root.addEventListener('compositionstart',()=>{composing=true;});
  root.addEventListener('compositionend',()=>{composing=false;acceptInput();notify();});
  function acceptInput() {
    if(composing)return;
    const value=serial(root);if(value===text)return;
    text=value;selection();prune();record();
  }
  root.addEventListener('input',acceptInput);
  root.addEventListener('beforeinput',event=>{
    if(disabled){event.preventDefault();return;}
    if(event.inputType.startsWith('format')||['insertOrderedList','insertUnorderedList','insertLink'].includes(event.inputType))event.preventDefault();
    if(['insertParagraph','insertLineBreak'].includes(event.inputType)){
      event.preventDefault();const pos=selection();replace('\n',pos.start,pos.end,true);
    }
    if(event.inputType==='historyUndo'||event.inputType==='historyRedo'){event.preventDefault();travel(event.inputType==='historyUndo'?-1:1);}
  });
  root.addEventListener('keydown',event=>{
    if((event.ctrlKey||event.metaKey)&&!event.altKey&&['z','y'].includes(event.key.toLowerCase())){
      event.preventDefault();travel(event.key.toLowerCase()==='y'||event.shiftKey?1:-1);return;
    }
    const chip=event.target.closest('[data-camera-id]');
    if(chip&&['Backspace','Delete'].includes(event.key)&&!disabled){
      event.preventDefault();const match=cameraMarkers(text).find(match=>match[1]===chip.dataset.cameraId);
      if(match)replace('',match.index,match.index+match[0].length,true);return;
    }
    if(chip&&['Enter',' '].includes(event.key)){event.preventDefault();if(!disabled)editBlock(chip.dataset.cameraId);}
  });
  root.addEventListener('click',event=>{const chip=event.target.closest('[data-camera-id]');if(chip&&!disabled&&doc.getSelection()?.isCollapsed)editBlock(chip.dataset.cameraId);});
  function copy(event,cut=false) {
    const pos=selection();if(pos.start===pos.end)return;
    event.preventDefault();const selected=text.slice(pos.start,pos.end);
    const ids=new Set(cameraMarkers(selected).map(match=>match[1]));
    event.clipboardData.setData('text/plain',selected);
    event.clipboardData.setData('application/x-minimax-regia',JSON.stringify({text:selected,blocks:registry().filter(block=>ids.has(block.id)),scope:getScope()}));
    if(cut&&!disabled)replace('',pos.start,pos.end,true);
  }
  root.addEventListener('copy',event=>copy(event));root.addEventListener('cut',event=>copy(event,true));
  root.addEventListener('paste',event=>{
    event.preventDefault();if(disabled)return;
    let value=event.clipboardData.getData('text/plain');const blocks=clone(registry());
    try {
      const data=JSON.parse(event.clipboardData.getData('application/x-minimax-regia'));
      if(data.text===value&&Array.isArray(data.blocks)){
        const scope=getScope();
        const foreign=data.blocks.some(block=>{
          const camera=block.camera||{};
          return ((camera.subject||cameraFocusSubjects(camera).length||/<Subject [1-9]/.test(camera.notes||''))&&(!scope?.sceneId||scope.sceneId!==data.scope?.sceneId))
            || (/<(?:Picture|Video|Audio) [1-9]/.test(camera.notes||'')&&(!scope?.cutId||scope.cutId!==data.scope?.cutId));
        });
        if(foreign){clipboardIssue();return;}
        const remap=new Map();
        for(const block of data.blocks){if(!/^c[1-9][0-9]*$/.test(block.id)||!block.camera)continue;const id=nextCameraId(blocks);blocks.push({id,camera:clone(block.camera)});remap.set(block.id,id);}
        value=value.replace(/\[\[regia:(c[1-9][0-9]*)\]\]/g,(all,id)=>remap.has(id)?cameraMarker(remap.get(id)):all);
      }
    } catch { /* Il testo esterno rimane testo: mai importare HTML eseguibile. */ }
    const pos=selection();replace(value,pos.start,pos.end,true,blocks);
  });
  root.addEventListener('dragover',event=>event.preventDefault());
  root.addEventListener('drop',event=>{
    event.preventDefault();if(disabled)return;
    const range=doc.caretRangeFromPoint?.(event.clientX,event.clientY);
    if(range&&root.contains(range.startContainer)){const offset=pointOffset(range.startContainer,range.startOffset);select(offset);}
    const pos=selection();replace(event.dataTransfer?.getData('text/plain')||'',pos.start,pos.end,true);
  });
  return {
    selection, syncCamera,
    refresh(){const pos=selection();const focused=doc.activeElement===root;paint();if(focused)select(pos.start,pos.end);},
    applyBlock(block,position,editing=false) {
      if(disabled)return;
      const blocks=clone(registry());const index=blocks.findIndex(item=>item.id===block.id);
      if(index>=0)blocks[index]=clone(block);else blocks.push(clone(block));
      if(editing){const match=cameraMarkers(text).find(match=>match[1]===block.id);setBlocks(blocks);paint();root.focus();if(match)select(match.index+match[0].length);record();notify();}
      else {const before=position.start&&!/\s$/.test(text.slice(0,position.start))?' ':'';
        const after=position.end<text.length&&!/^\s/.test(text.slice(position.end))?' ':'';
        replace(before+cameraMarker(block.id)+after,position.start,position.end,true,blocks);}
    },
    removeBlock(id){const match=cameraMarkers(text).find(match=>match[1]===id);if(match)replace('',match.index,match.index+match[0].length,true);},
  };
}
