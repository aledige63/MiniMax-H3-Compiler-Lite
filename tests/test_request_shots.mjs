import assert from 'node:assert/strict';
import test from 'node:test';

import {requestShotSequence, insertRequestShot, requestTimecode} from '../app/static/request-shots.js';

test('aggiungere uno Shot a una richiesta esistente conserva il testo come Shot 1', () => {
  const source = 'Una stanza vuota.';
  const {text:request, cursor} = insertRequestShot(source, source.length, 2);
  assert.equal(request, '[Shot 1] Una stanza vuota.\n\n[Shot 2] At 00:02.000, ');
  assert.equal(cursor, request.length);
  assert.deepEqual(requestShotSequence(request).map(shot => shot.at_s), [0, 2]);
  assert.throws(() => insertRequestShot(request, request.length, 1), /dopo/);
  assert.throws(() => insertRequestShot(request, request.length, 10, '', 10), /fine/);
});

test('marcatori e inquadrature salvate contano come una sola sequenza', () => {
  let request = insertRequestShot('', 0, 0, 'full').text + 'Anna si siede.';
  request = insertRequestShot(request, request.length, 3.5, 'close').text + 'Usa la battuta d1.';
  request = insertRequestShot(request, request.length, 7).text + 'Anna si alza.';
  assert.deepEqual(requestShotSequence(request).map(shot => shot.at_s), [0, 3.5, 7]);
  assert.equal(requestShotSequence('#full su Anna. A 3,5 secondi passa a #close su Anna.').length, 2);
  assert.throws(() => requestShotSequence('[Shot 1] La stanza. [Shot 3] At 00:03.000, La porta.'), /senza salti/);
});

test('uno Shot al cursore lascia intatti riferimenti e azioni e rinumera gli Shot seguenti', () => {
  const source = '[Shot 1] La stanza è vuota. <Subject 1> entra qui.\n\n[Shot 2] At 00:07.000, #close Sorride.';
  const {text, cursor} = insertRequestShot(source, source.indexOf('<Subject 1>'), 3.5, 'wide');
  assert.equal(text.slice(cursor), '<Subject 1> entra qui.\n\n[Shot 3] At 00:07.000, #close Sorride.');
  assert.deepEqual(requestShotSequence(text).map(({at_s,tag})=>[at_s, tag]), [[0,undefined],[3.5,'wide'],[7,'close']]);
  assert.equal(requestTimecode(3.5, 8), '00:03.500');
  assert.throws(() => requestTimecode(8, 8), /fine/);
});
