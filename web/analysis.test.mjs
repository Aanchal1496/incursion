import test from 'node:test'
import assert from 'node:assert/strict'
import {interpret,passages} from './app/analysis.ts'

test('filters preserve Indian amounts and search terms',()=>{
  assert.deepEqual(interpret('Show me Assam road contracts above ₹5 crore that received only one bid'),{state:'Assam',flag:'1',above:'50000000',q:'road'})
  assert.deepEqual(interpret('Himachal Pradesh short bidding windows'),{state:'Himachal Pradesh',flag:'0'})
  assert.deepEqual(interpret('buyer "health" over 2.5 lakh'),{buyer:'health',above:'250000'})
})
test('extracts adjacent evidence and ignores ordinary text',()=>{
  assert.deepEqual(passages(['Annual turnover','Rs 50 lakh','General information']),[{label:'Turnover requirement',quote:'Annual turnover Rs 50 lakh'}])
})


import { orders } from './app/orders.ts'
import { splitPage } from './app/analysis.ts'

test('railway totals, distinct references and known discrepancy',()=>{
  assert.equal(new Set(orders.map(r=>r.ref)).size,18)
  assert.deepEqual(orders.filter(r=>!r.checked).map(r=>r.ref),['WT202469100021'])
  assert.equal(orders.find(r=>r.ref==='WT202364100081').expected,708014862.10)
  assert.equal(orders.find(r=>r.ref==='WT202610100032').expected,1486301880)
  for(const r of orders) assert.ok(r.quantity>0 && r.rate>0)
})
test('page windows retain evidence and overlap without changing page',()=>{
  const text='the supplier shall deliver within three weeks. '.repeat(40)
  const chunks=splitPage(text,9)
  assert.ok(chunks.length>1)
  assert.ok(chunks.every(c=>c.page===9 && c.text.length<=420 && text.includes(c.text)))
  assert.ok(chunks.at(-1).text.endsWith('three weeks.'))
  assert.deepEqual(splitPage('',1),[])
})
