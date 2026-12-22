import test from 'node:test';
import assert from 'node:assert/strict';
import {simulate, plans, defaults} from '../dist/engine.js';
import {stockStory, planSteps} from '../dist/presentation.js';

test('stock ending on day five does not imply missed sales until day six', () => {
  assert.equal(stockStory(simulate(),10).firstMissedDay,6);
  assert.equal(stockStory(simulate({duration:5}),5).covered,true);
});
test('empty stock means missed sales on the first day', () => {
  assert.equal(stockStory(simulate({inventory:0}),10).firstMissedDay,1);
});
test('partial coverage reports the first partially unfilled day', () => {
  assert.equal(stockStory(simulate({inventory:100}),10).firstMissedDay,2);
});
test('a recovery message only claims coverage if every day is covered', () => {
  assert.equal(stockStory(simulate({},plans[3]),10).covered,true);
  assert.equal(stockStory(simulate({reserve:0},plans[3]),10).covered,false);
});
test('transfer instructions use available backup stock', () => {
  assert.match(planSteps(plans[3],{...defaults,reserve:40})[0],/40 items/);
  assert.equal(planSteps(plans[3],{...defaults,reserve:0}).length,1);
  assert.match(planSteps(plans[3],{...defaults,reserve:0})[0],/260 items/);
});
test('waiting describes supplier resumption after the chosen horizon', () => {
  assert.match(planSteps(plans[0],{...defaults,duration:14})[0],/after day 14/);
});
