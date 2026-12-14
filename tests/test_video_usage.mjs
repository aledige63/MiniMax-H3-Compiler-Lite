import assert from 'node:assert/strict';
import test from 'node:test';
import {videoCutUsage,setVideoCutUsage} from '../app/static/video-usage.js';
import {visibleReferenceTokens} from '../app/static/reference-menu.js';
import {diagnostic,setUiLanguage} from '../app/static/i18n.js';

test('legacy positive activation is use; inactive never becomes exclusion',()=>{
  const ref={id:'v1',guidance:{enabled:false}};const before=structuredClone(ref);
  assert.equal(videoCutUsage(ref),'');assert.deepEqual(ref,before);
  ref.guidance.enabled=true;assert.equal(videoCutUsage(ref),'use');
  ref.cut_usage='exclude';assert.equal(videoCutUsage(ref),'exclude');
  assert.equal(videoCutUsage({id:'v2'},{video_id:'v2'}),'use');
});

test('use/exclude/undecided update guide state and require reconfirmation',()=>{
  const ref={id:'v1',role:'camera',confirmed:true,guidance:{enabled:false,prompt_en:'Keep this note.'}};
  const draft={videos:[ref],continuity:{video_id:null}};
  setVideoCutUsage(draft,ref,'use');assert.equal(ref.guidance.enabled,true);assert.equal(ref.confirmed,false);
  setVideoCutUsage(draft,ref,'exclude');assert.equal(ref.guidance.enabled,false);assert.equal(videoCutUsage(ref),'exclude');
  setVideoCutUsage(draft,ref,'');assert.equal(videoCutUsage(ref),'');assert.equal(ref.guidance.prompt_en,'Keep this note.');
});

test('excluding a continuation source clears its selection and excludes its token',()=>{
  const ref={id:'v1',slot:1,role:'continuation',file_exists:true,confirmed:true,linked_to_h3:true};
  const draft={videos:[ref],continuity:{mode:'video_reference',video_id:'v1'}};
  setVideoCutUsage(draft,ref,'exclude');assert.equal(draft.continuity.video_id,null);
  assert.deepEqual(visibleReferenceTokens([{kind:'video',id:'v1',token:'<Video 1>'}],draft),[]);
});

test('missing-choice diagnostics are translated for the English UI',()=>{
  setUiLanguage('en');
  try {assert.equal(diagnostic('Video 1 · Guide — scegli «Usa nel cut» oppure «Escludi dal cut».'),'Video 1 · Guide — choose “Use in this cut” or “Exclude from this cut”.');}
  finally {setUiLanguage('it');}
});
