import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {openingState, opening, pairAt, pairLink, scale} from '../web/matchup-model.mjs';

const {quarters} = JSON.parse(readFileSync(new URL('../web/data/cohorts.json',import.meta.url)));
const state = search => openingState(quarters,new URLSearchParams(search));

test('two 12 TB Seagate groups have nearly equal counts and very different rates',()=>{
  const {selected,view} = state('');
  assert.equal(view,'count');
  assert.deepEqual(selected.count,[24,26]);
  assert.deepEqual(selected.time,[92483,1186197]);
  assert.deepEqual(selected.rate.map(r=>r.toFixed(2)),['25.95','2.19']);
  assert.equal(selected.factor.toFixed(1),'11.8');
  assert.deepEqual(selected.rows.map(r=>r.ageMonths),[64,49.4]);
  assert.equal(pairLink(selected,'rate'),'?pair=2025-Q1&view=rate#matchup');
});

test('seven fixed quarters reverse the order and preserve ages and sources',()=>{
  const shared=quarters.filter(q=>q.id<='2026-Q3').map(q=>pairAt(q,opening));
  assert.equal(shared.length,7);
  assert.ok(shared.every(p=>p.flipped && p.counts === -1 && p.rates === 1));
  assert.ok(shared.every(p=>p.rows[0].ageMonths > p.rows[1].ageMonths));
  assert.deepEqual(shared.at(-1).count,[20,30]);
  assert.deepEqual(shared.at(-1).time,[84955,1201746]);
  assert.match(shared.at(-1).quarter.source,/#tablepress-106$/);
});

test('custom link contains exact observed labels and survives reloading',()=>{
  const pair=pairAt(quarters[0],['HMS5C4040ALE640','HMS5C4040BLE640']);
  assert.deepEqual(pair.count,[0,3]);
  assert.equal(pair.factor,null);
  assert.equal(pair.flipped,false);
  const url=new URL(pairLink(pair,'time'),'https://example.test/');
  assert.equal(url.hash,'#matchup');
  assert.equal(state(url.search).view,'time');
  assert.deepEqual(state(url.search).selected,pair);
  assert.equal(pairAt(quarters[1],pair.rows.map(r=>r.model)),null);
  for(const bad of ['pair=2000-Q3','left=unknown','left=ST12000NM0007&right=ST12000NM0007']) {
    const {selected,fallback}=state(bad);
    assert.equal(fallback,true);
    assert.deepEqual(selected.rows.map(r=>r.model),opening);
  }
});

test('no divide by zero, false tie-breaking or invented rows',()=>{
  const sample=(a,b,c,d)=>pairAt({rows:[{model:'a',days:a,failures:b},{model:'b',days:c,failures:d}]},['a','b']);
  assert.equal(sample(0,0,100,3),null);
  assert.equal(sample(3,4,20,1),null);
  assert.equal(sample(3,1,6,null),null);
  const zeros=sample(12,0,56,0);
  assert.deepEqual(scale(zeros.rate),[0,0]);
  assert.equal(zeros.factor,null);
  assert.equal(zeros.rates,0);
  assert.equal(sample(10,1,20,2).flipped,false);
  assert.equal(sample(10,1,20,2).rates,0);
  assert.equal(sample(10,1,20,1).counts,0);
  assert.deepEqual(scale([240,360]),[100*240/360,100]);
});

test('another model in a new quarter can be linked without editing the interface',()=>{
  const q={id:'2030-Q1',rows:[{model:'FUTURE A',days:30,failures:1},{model:'B+',days:400,failures:2}]};
  const pair=pairAt(q,['FUTURE A','B+']);
  const query=new URL(pairLink(pair,'rate'),'https://example.test').searchParams;
  assert.deepEqual(openingState([...quarters,q],query).selected,pair);
});
