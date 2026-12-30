import {useState} from 'react'
import {Save} from './case-file'
import {orders,source} from './orders'
import {num} from './shared'

const products=Array.from(new Set(orders.map(r=>r.product)))
const forReview=orders.filter(x=>!x.checked)
export function OrderHistory(){
  const [product,choose]=useState('BOXN wagon wheels · forged')
  const rows=orders.filter(r=>r.checked && r.product===product)
  const basis=rows[0].basis
  const rate=(v:number)=>(basis==='USD'?'US$':'₹')+num(v)
  const tax=basis==='USD'?'Tax treatment unspecified':basis==='GST extra'?'Rate excludes 18% GST':'All inclusive'
  const max=Math.max(...rows.map(x=>x.rate))
  const min=Math.min(...rows.map(x=>x.rate))
  const spread=((max/min-1)*100).toFixed(1)
  const context='Indian Railway Board · RS(WTA) · '+product+' · '+tax
  return <section className="invest">
    <div className="flex flex-wrap items-center justify-between gap-2">
      <h2>Purchase order prices</h2>
      <a target="_blank" rel="noreferrer" href={source}>Indian Railway Board ↗</a>
    </div>
    <p>{orders.length} selected orders · {orders.length-forReview.length} totals reconcile · {forReview.length} under review. Published contract rates from one buyer, separate from the state tender data and imported bids.</p>
    <label>Product and finish
      <select value={product} onChange={e=>choose(e.target.value)}>{products.map(p=><option key={p}>{p}</option>)}</select>
    </label>
    <div className="readerPanel">
      <strong>{rate(min)}{min!==max?' – '+rate(max):''} per piece</strong>
      <p>{rows.length} orders · {tax}{rows.length>1?' · '+spread+'% from lowest to highest':''}</p>
      {rows.map(r=><details key={r.ref}>
        <summary>
          <span>{r.date} · {r.supplier} · {num(r.quantity)} pieces · {rate(r.rate)} each</span>
          <span className="orderBar"><span style={{width:100*r.rate/max+'%'}}/></span>
        </summary>
        <p>Order <a href={source+'#:~:text='+encodeURIComponent(r.ref)} target="_blank" rel="noreferrer">{r.ref} ↗</a></p>
        <p>{num(r.quantity)} × {rate(r.rate)}{basis==='GST extra'?' × 1.18':''} = {rate(r.total)} published total</p>
      </details>)}
    </div>
    <small>Rates are nominal. Dates, quantities, freight and delivery terms may differ. These orders alone cannot establish an anomaly or a market price.</small>
    <Save title={'Order history · '+product} text={[context,source,...rows.map(r=>[r.ref,r.date,r.supplier,num(r.quantity)+' pieces at '+rate(r.rate),'Published total '+rate(r.total)].join(' · '))].join('\n')}/>
    {forReview.map(r=><details key={r.ref}>
      <summary>Excluded · total needs review · {r.ref}</summary>
      <p>{r.product} · {r.date} · {r.supplier}</p>
      <p>{num(r.quantity)} × ₹{num(r.rate)} × 1.18 = ₹{num(r.expected)}. The <a href={source+'#:~:text='+r.ref} target="_blank" rel="noreferrer">source order</a> lists ₹{num(r.total)}. Verify the order and tax basis before comparing.</p>
    </details>)}
  </section>
}
