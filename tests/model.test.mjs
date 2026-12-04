import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { collectModels, comparison, exactMatch, history, pooledRate, readSmart } from '../web/model.mjs';
const { quarters } = JSON.parse(fs.readFileSync(new URL('../web/data/cohorts.json', import.meta.url)));
const models = collectModels(quarters);
const doc = { json_format_version: [1,0], model_name: 'ST12000NM0007', serial_number: 'private', temperature: { current: 29 } };

test('published comparison includes both sample sizes and denominators', () => {
  const [q1,q2] = history(quarters, doc.model_name);
  assert.deepEqual([q1.row.afr,q1.row.drives,q1.row.days,q1.row.failures], [9.47,1038,92483,24]);
  assert.deepEqual([q2.row.afr,q2.row.drives,q2.row.days,q2.row.failures], [3.58,1014,91801,9]);
});

test('combined AFR pools exposure, includes zero failures and skips gaps', () => {
  const result = pooledRate([{row:{failures:1,days:1000}}, {}, {row:{failures:0,days:9000}}]);
  assert.deepEqual(result, {quarters:2, failures:1, days:10000, afr:3.65});
  assert.equal(pooledRate([]).afr, null);
});

test('matches exact models and preserves distinct suffixes', () => {
  assert.equal(exactMatch('  tosHIBA  mg08aca16tey  ',models).model,'MG08ACA16TEY');
  assert.equal(exactMatch('MG08ACA16TE',models).model,'MG08ACA16TE');
  assert.equal(exactMatch('ST12000NM0007-1',models), undefined);
  assert.ok(history(quarters, 'HMS5C4040ALE640').some(p => !p.row));
});

test('private file comparison requires consistent identities and chronological order', () => {
  const a = readSmart(doc), b = readSmart({...doc, temperature:{current:31}});
  assert.equal(b.readings.get('temp').value - a.readings.get('temp').value,2);
  assert.equal(comparison(a,b,models).ready,true);
  assert.equal(comparison(a,{...b,serial:'different'},models).ready,false);
  assert.equal(comparison(a,{...b,model:'other'},models).ready,false);
  assert.equal(comparison({...a,time:'2025-02'}, {...b,time:'2025-01'},models).ready,false);
  assert.match(comparison(a,{...b,serial:''},models).note,/omits/);
  assert.throws(() => readSmart({model_name:'something'}));
});

import {directory,filterDirectory} from '../web/model.mjs';
test('raw labels retain distinct counts and never extend the published rate series',()=>{
  const input=[{model:'TOSHIBA MG08ACA16TE',days:3},{model:'MG08ACA16TE',days:4},
    {model:'TOSHIBA MG08ACA16TE-X',bytes:16000900000000}];
  const items=directory(quarters,input);
  assert.equal(exactMatch('MG08ACA16TE',items).raw.length,2);
  assert.equal(exactMatch('MG08ACA16TE-X',items).published,false);
  assert.equal(filterDirectory(items,'mg08','16','extra').length,1);
  assert.equal(filterDirectory(items,'mg08','16','published').length,models.filter(m=>m.model.startsWith('MG08') && m.tb===16).length);
  assert.equal(items.length,models.length+1);
});
