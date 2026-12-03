import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import test from 'node:test';
import {cameraFocusSubjects,hasCameraExtras,normalizeCameraSettings,cameraSettingsError,cameraExtraLabels} from '../app/static/camera-settings.js';
import {hasCameraSelection} from '../app/static/direction.js';
const options=JSON.parse(await readFile(new URL('../app/static/direction-options.json',import.meta.url),'utf8'));
const subjects=[{subject:1,role:'character'},{subject:2,role:'character'},{subject:3,role:'object'}];

test('le nuove sezioni vuote non attivano un blocco né cancellano la ripresa',()=>{
  const camera={movement:'static',optics:{reset_fields:[],camera_model:''},focus:{mode:null,depth:null}};
  assert.equal(hasCameraExtras(camera),false);
  normalizeCameraSettings(camera);
  assert.deepEqual(camera,{movement:'static'});
  assert.equal(hasCameraSelection({optics:{},focus:{}}),false);
});
test('ottica, profondità e rimozione esplicita sono scelte valide anche senza movimento',()=>{
  for(const camera of [{optics:{focal_mm:50}},{focus:{depth:'shallow'}},{focus:{mode:'reset'}},{optics:{reset_fields:['camera_model']}}]){
    assert.equal(hasCameraSelection(camera),true);
    assert.equal(cameraSettingsError(camera,subjects),'');
  }
});
test('il controllo segnala un cambio di fuoco incompleto o con identica destinazione',()=>{
  const camera={focus:{mode:'rack',from_target:{subject:1,detail:'eyes'}}};
  assert.match(cameraSettingsError(camera,subjects),/partenza e destinazione/);
  camera.focus.to_target={subject:1,detail:'eyes'};
  assert.match(cameraSettingsError(camera,subjects),/distinte/);
  camera.focus.to_target={subject:1,detail:'face'};
  assert.equal(cameraSettingsError(camera,subjects),'');
});
test('bersagli del fuoco identificati separatamente per proteggere clipboard e riferimenti',()=>{
  assert.deepEqual(cameraFocusSubjects({subject:3,focus:{from_target:{subject:1},to_target:{subject:2}}}),[1,2]);
  assert.deepEqual(cameraFocusSubjects({focus:{target:{subject:2}}}),[2]);
  assert.deepEqual(cameraFocusSubjects({focus:{depth:'deep'}}),[]);
});
test('oggetti, esclusioni e riferimenti rimossi non diventano occhi o bersagli impliciti',()=>{
  for(const target of [{subject:999},{subject:3,detail:'eyes'}])assert.ok(cameraSettingsError({focus:{mode:'subject',target}},subjects));
  assert.ok(cameraSettingsError({focus:{mode:'plane',target:{subject:2}}},subjects.map(s=>s.subject===2?{...s,excluded:true}:s)));
  assert.equal(cameraSettingsError({focus:{mode:'plane',target:{subject:3}}},subjects),'');
});
test('tempi e focale incoerenti vengono segnalati nel popup prima di applicare',()=>{
  assert.ok(cameraSettingsError({optics:{lens:'wide',focal_mm:85}},subjects));
  for(const duration_s of [0,-1,16,NaN])assert.ok(cameraSettingsError({focus:{mode:'rack',from_target:{subject:1},to_target:{subject:2},duration_s}},subjects));
  assert.equal(cameraSettingsError({optics:{lens:'tele',focal_mm:85}},subjects),'');
});
test('riepilogo distingue fuoco, ottica e rimozioni senza sostituire i dettagli memorizzati',()=>{
  const camera={optics:{focal_mm:85,look:'film'},focus:{depth:'shallow',mode:'rack',from_target:{subject:1},to_target:{subject:2},duration_s:1}};
  const before=structuredClone(camera),labels=cameraExtraLabels(camera,options).join(' · ');
  assert.match(labels,/85 mm/);assert.match(labels,/grana fine/);assert.match(labels,/Subject 1 → Subject 2 · 1 s/);
  assert.deepEqual(camera,before);
  assert.match(cameraExtraLabels({focus:{depth:'reset'}},options).join(' '),/Rimuovi indicazione/);
});
