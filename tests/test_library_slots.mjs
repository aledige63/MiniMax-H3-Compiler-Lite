import assert from 'node:assert/strict';
import test from 'node:test';
import {planLibrarySlots,SAVE_SLOT_CHANGES,NO_LIBRARY_SLOTS} from '../app/static/library-slots.js';
const picture=(id,slot)=>({id,slot});

test('rimozione locale non salvata: il nuovo riferimento evita lo slot ancora occupato sul server',()=>{
  const local=[picture('identity-a',2)],server=[picture('blank',1),picture('identity-a',2)];
  const before=structuredClone({local,server});
  const plan=planLibrarySlots(local,server,['identity-b']);
  assert.equal(plan.error,'');assert.equal(plan.slots['identity-b'],3);
  assert.deepEqual(plan.available,[3,4,5,6,7,8,9]);assert.deepEqual({local,server},before);
});
test('spostamenti locali riservano sia il vecchio slot salvato sia il nuovo slot della bozza',()=>{
  const plan=planLibrarySlots([picture('a',1),picture('b',3)],[picture('a',1),picture('b',2)],['c']);
  assert.equal(plan.slots.c,4);
});
test('un’immagine rimossa solo localmente si ripristina nello slot già registrato senza nuove assegnazioni',()=>{
  const plan=planLibrarySlots([picture('a',1)],[picture('a',1),picture('b',2)],['b']);
  assert.equal(plan.error,'');assert.deepEqual(plan.slots,{b:2});assert.deepEqual(plan.allocate,[]);assert.deepEqual(plan.restored,['b']);
});
test('ripristino non sovrascrive un’altra immagine spostata localmente nello stesso slot',()=>{
  const plan=planLibrarySlots([picture('a',2)],[picture('a',1),picture('b',2)],['b']);
  assert.equal(plan.error,SAVE_SLOT_CHANGES);
});
test('riferimento già nella bozza ma non sul server conserva il proprio slot se libero',()=>{
  assert.deepEqual(planLibrarySlots([picture('a',1),picture('b',3)],[picture('a',1)],['b']).slots,{b:3});
  assert.equal(planLibrarySlots([picture('a',1),picture('b',2)],[picture('a',1),picture('c',2)],['b']).error,SAVE_SLOT_CHANGES);
});
test('nove slot salvati richiedono il salvataggio delle rimozioni, senza fingere che lo spazio sia già libero',()=>{
  const server=Array.from({length:9},(_,i)=>picture('p'+i,i+1));
  assert.equal(planLibrarySlots(server.slice(1),server,['new']).error,NO_LIBRARY_SLOTS);
  assert.equal(planLibrarySlots(server,server,['p1']).error,'');
});
test('scelta esplicita di slot resta tale e viene ricontrollata contro il server aggiornato',()=>{
  const local=[picture('a',1)];
  assert.equal(planLibrarySlots(local,local,['new'],{new:7}).slots.new,7);
  assert.ok(planLibrarySlots(local,[...local,picture('concurrent',7)],['new'],{new:7}).error);
  assert.ok(planLibrarySlots(local,[...local,picture('new',5)],['new'],{new:7}).error);
});
test('più dipendenze hanno slot distinti e gli slot scelti duplicati vengono rifiutati prima del comando',()=>{
  const local=[picture('a',1)],server=[...local,picture('b',2)];
  assert.deepEqual(planLibrarySlots(local,server,['c','d','c']).slots,{c:3,d:4});
  assert.ok(planLibrarySlots(local,server,['c','d'],{c:5,d:5}).error);
});
test('disposizioni locali duplicate vengono segnalate senza modificare i riferimenti',()=>{
  assert.match(planLibrarySlots([picture('a',1),picture('b',1)],[picture('a',1)],['c']).error,/duplicati/);
});
