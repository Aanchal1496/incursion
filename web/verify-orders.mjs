// Optional live cross-check of the selected entries against the Railway Board table.
// Do not update the snapshot automatically when the table changes.
import { orders, source } from './app/orders.ts'
const res=await fetch(source,{signal:AbortSignal.timeout(30000)})
if(!res.ok) throw Error('Source unavailable: '+res.status)
const lines=Array.from((await res.text()).matchAll(/<tr\b[^>]*>([\s\S]*?)<\/tr>/gi),
  m=>m[1].split(/<\/td>/i).map(s=>s.replace(/<[^>]+>|&nbsp;/gi,' ').replace(/\s+/g,' ').trim()))
function amount(s){
  return Number(s?.replaceAll(',','').match(/\d+(?:\.\d+)?/)?.[0])
}
const changed=[]
for(const order of orders){
  const [year,month,day]=order.date.split('-')
  const matches=lines.filter(c=>c[0].includes(order.ref))
  const valid=matches.some(c=>c[0].replace(/[./]/g,'-').includes([day,month,year].join('-'))
    && amount(c[2])===order.quantity && amount(c[4])===order.rate && amount(c[5])===order.total
    && (order.basis==='USD' ? /USD/i.test(c[4]) :
      order.basis==='Inclusive' ? /all inclusive/i.test(c[4]) : /18\s*%/.test(c[4])))
  if(!valid) changed.push(order.ref)
}
if(changed.length) throw Error('Manually review missing or changed orders: '+changed.join(', '))
console.log('Matched '+orders.length+' references, dates, quantities, rates, basis and totals.')
