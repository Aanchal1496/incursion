import {useState} from 'react'
import {Button} from '../components/ui/button'
import {Row,num} from './shared'
import {Save} from './case-file'

const fields=['ref','buyer','item','spec','unit','region','year','tax','quantity','l1','url']
const header=fields.join('\t')
const price=(v:number)=>'₹'+v.toLocaleString('en-IN',{maximumFractionDigits:4})
export function Benchmark(){
  const [input,set]=useState('')
  const [rows,show]=useState<Row[]>([])
  const [message,say]=useState('')
  const [busy,wait]=useState(false)
  async function compare(){
    say('')
    show([])
    wait(true)
    try{
      const lines=input.trim().split(/\r?\n/)
      if(lines[0].toLowerCase()===header) lines.shift()
      const data=lines.map((line,i)=>{
        const cells=line.split('\t').map(x=>x.trim())
        if(cells.length!==fields.length || cells.some(x=>!x)) throw Error('Check row '+(i+1)+'. All 11 columns are required.')
        return Object.fromEntries(fields.map((field,j)=>[field,cells[j]]))
      })
      const res=await fetch('/api/benchmark',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)})
      if(!res.ok) throw Error(res.status===422?'Check unique references, quantities, INR totals, four-digit years and source URLs. Limit 250 purchases.':'Analysis unavailable. Check the data service.')
      show(await res.json())
    }catch(e){say(e.message)}
    finally{wait(false)}
  }
  return <section className="invest">
    <h2>Compare unit prices across departments</h2>
    <p>Paste public, single-item lowest bids from a spreadsheet. Check tax, freight and specifications first. The service processes these rows without adding them to the tender database.</p>
    <details>
      <summary>Import prices · tab-separated columns</summary>
      <p>One row per tender. Use a consistent unit and buyer name, numeric quantity and total L1 quote in rupees. Include a public source URL.</p>
      <a href={'data:text/tab-separated-values;charset=utf-8,'+encodeURIComponent(header+'\n')} download="unit-prices.tsv">Download column template</a>
      <label>{fields.join(' · ')}
      <textarea rows={4} disabled={busy} value={input} maxLength={300000} onChange={e=>{set(e.target.value);show([]);say('')}}/></label>
      <Button disabled={busy || !input.trim()} onClick={compare}>{busy?'Comparing…':'Compare quotes'}</Button>
    </details>
    <p role="status">{message}</p>
    {!!rows.length && <p>Imported quotes · {rows.length} records. Unit price = L1 total ÷ quantity. Peers match item, specification, unit, region, year and tax, within half to twice the quantity. At least five other records and a different buyer are required. A high quote exceeds Q3 + 1.5 × (Q3 − Q1).</p>}
    {rows.map(r=>{
      const peers=rows.filter(x=>r.peers.includes(x.ref))
      const group=[r,...peers]
      const high=Math.max(...group.map(x=>x.price))
      const context=[r.item,r.spec,r.unit,r.region,r.year,r.tax].join(' · ')
      const result=r.median==null ? r.reason : 'Peer median '+price(r.median)+' · '+((r.price/r.median-1)*100).toFixed(1)+'% vs median · '+(r.price>r.fence?'Above':'Within')+' upper limit '+price(r.fence)
      const evidence=[context,result,'Imported L1 quotes, INR. Quantity range 0.5–2×. Upper limit = Q3 + 1.5 × (Q3 − Q1).',
        ...group.map(x=>[x.ref,x.buyer,x.l1+' ÷ '+x.quantity+' = '+x.price,x.url].join(' · '))].join('\n')
      return <article key={r.ref}>
        <strong>{r.buyer} · {r.ref} · {price(r.price)} per {r.unit}</strong>
        <p>{context} · {peers.length} peers</p>
        <p>{result}</p>
        <details><summary>Inspect sources and quantities</summary>
          {group.map(x=><div className="compareRow" key={x.ref}>
            <a href={x.url} target="_blank" rel="noreferrer">{x.buyer} · {x.ref}</a>
            <meter min="0" max={high} value={x.price} aria-label={x.buyer}/>
            <span>{price(x.l1)} ÷ {num(x.quantity)} = {price(x.price)}</span>
          </div>)}
          <Save title={'Unit comparison · '+r.ref} text={evidence}/>
        </details>
      </article>
    })}
  </section>
}
