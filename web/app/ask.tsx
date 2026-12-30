import {useState} from 'react'
import {Search} from 'lucide-react'
import {Internal,names} from './shared'
import {interpret} from './analysis'

const examples = ['Assam road tenders above ₹5 crore with one bidder','Himachal Pradesh short bidding windows','Largest flagged tenders']
export function Ask(){
  const [question,setQuestion] = useState('')
  const filters = interpret(question)
  const link = '?' + new URLSearchParams({view:'tenders',...filters})
  return <section className="invest ask">
    <label htmlFor="question"><Search size={17}/> Ask Paardarshi</label>
    <div className="flex flex-wrap gap-3 items-center">
      <input id="question" className="flex-1 min-w-48" maxLength={150} placeholder={examples[0]} value={question}
        onChange={e=>setQuestion(e.target.value)} onKeyDown={e=>{if(e.key==='Enter') document.getElementById('runQuestion')?.click()}}/>
      {!!Object.keys(filters).length && <Internal id="runQuestion" className="runQuery" href={link}>Show tenders →</Internal>}
    </div>
    {question ? <p aria-live="polite">Search filters · {Object.entries(filters).map(([k,v])=>
      k==='flag' ? names[Number(v)] || 'Any flag' : k==='above' ? 'Award above ₹'+Number(v).toLocaleString('en-IN') : (k==='q'?'Exact text':k)+' = '+v).join(' · ') || 'Add a state, item or indicator'}</p>
    : <div className="flex gap-3 flex-wrap">{examples.map(x=><button key={x} className="textButton" onClick={()=>setQuestion(x)}>{x}</button>)}</div>}
    {question && <small>Rule-based search. Other words match as one phrase. For names, try buyer "health" or vendor "construction".</small>}
  </section>
}
