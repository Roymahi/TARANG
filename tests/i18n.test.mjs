import test from 'node:test';
import assert from 'node:assert/strict';
import {translate,WORDS,languageDirection} from '../dist/i18n.js';
test('Hindi and Marathi cover the primary role and scenario workflows',()=>{
 for(const label of ['Dashboard','Producer dashboard','Warehouse dashboard','Transporter dashboard','Buyer dashboard','Scenario lab','Road closure','Extreme weather','Run disruption check →','Save transport link','Messages','Requests']){
  assert.notEqual(translate(label,'hi'),label);assert.notEqual(translate(label,'mr'),label);
 }
});
test('language changes preserve business and user content without a dictionary match',()=>{
 for(const lang of ['hi','mr','ur','en'])assert.equal(translate('Godavari Hardware | SKU-B7',lang),'Godavari Hardware | SKU-B7');
 assert.equal(translate('Dashboard','en'),'Dashboard');
 assert.equal(translate('Dashboard','unknown'),'Dashboard');
});
test('translations preserve action arrows and surrounding whitespace',()=>{
 assert.equal(translate('  Sign in →  ','hi'),'  साइन इन →  ');
});
test('all translations have Hindi, Marathi and Urdu variants',()=>{
 for(const [key,values] of Object.entries(WORDS)){assert.equal(values.length,3,key);assert.ok(values.every(v=>typeof v==='string'&&v.length>0),key);}
});

test('Urdu covers every existing label and handles dynamic quantities',()=>{
 for(const key of Object.keys(WORDS))assert.notEqual(translate(key,'ur'),key,key);
 assert.equal(translate('3 goods listed','ur'),'3 اشیاء درج ہیں');
 assert.equal(translate('  Sign in  ','ur'),'  سائن ان  ');
 assert.equal(translate('Sign in →','ur'),'سائن ان ←');
});
test('switching away from Urdu restores left-to-right direction',()=>{
 assert.equal(languageDirection('ur'),'rtl');
 for(const lang of ['en','hi','mr'])assert.equal(languageDirection(lang),'ltr');
});
