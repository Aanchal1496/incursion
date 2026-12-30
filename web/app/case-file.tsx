import {useEffect,useState} from 'react'
import {Button} from '../components/ui/button'
import {Internal,Row} from './shared'
import {passages,splitPage} from './analysis'
import {Semantic, type Segment} from './semantic'

type Entry = {title:string; text:string; href?:string}
const key='paardarshi.case.1'
function read():Entry[]{return JSON.parse(sessionStorage.getItem(key) || '[]')}
function write(entries:Entry[]){
  sessionStorage.setItem(key,JSON.stringify(entries))
  window.dispatchEvent(new Event('case-update'))
}
export function Save({title,text,href}:Entry){
  const [message,notify]=useState('')
  return <div className="flex flex-wrap items-center gap-3">
    <Button variant="outline" onClick={()=>{
      try {
        const entries=read()
        if(!entries.some(x=>x.title===title && x.text===text)) write([...entries,{title,text,href}])
        notify('Saved')
      } catch {notify('Unable to save. Check tab storage.')}
    }}>Add to case</Button>
    <span role="status">{message}</span>
    <Internal href="?view=case">Open case →</Internal>
  </div>
}
export function TenderEvidence({d,p}:{d:Row;p:URLSearchParams}){
  const text = [d.title,d.buyer,d.ocid, ...d.receipts.map((x:Row)=>[x.name,x.status,x.formula,x.threshold,x.calculation,x.reason].filter(Boolean).join(' · ')),
    ...d.evidence.files.map((x:Row)=>[x.source,x.file,x.line && 'row '+x.line,x.page].filter(Boolean).join(' · ')),
    ...d.evidence.edits.map((x:Row)=>x.field+' · '+x.raw+' → '+x.clean+' · '+x.reason)].filter(Boolean).join('\n')
  return <Save title={'Tender '+d.tender_ref} text={text} href={'?'+p}/>
}

function Pdf(){
  const [segments,setSegments]=useState<Segment[]>([])
  const [busy,setBusy]=useState(false)
  const [status,setStatus]=useState('')
  const [name,setName]=useState('')
  const [hits,setHits]=useState<{page:number;label:string;quote:string}[]>([])
  async function analyse(file:File){
    setHits([])
    setSegments([])
    setName(file.name)
    if(file.size>20*1024*1024) return setStatus('Choose a PDF up to 20 MB.')
    setBusy(true)
    setStatus('Opening document…')
    try{
      const pdf=await import('pdfjs-dist')
      pdf.GlobalWorkerOptions.workerSrc=new URL('pdfjs-dist/build/pdf.worker.min.mjs',import.meta.url).toString()
      const task=pdf.getDocument({data:await file.arrayBuffer(),useSystemFonts:true})
      try{
        const doc=await task.promise
        const found:typeof hits=[]
        const chunks:Segment[]=[]
        let blank=0
        const count=Math.min(doc.numPages,150)
        for(let i=1;i<=count;i++){
          setStatus('Reading page '+i+' of '+count)
          const page=await doc.getPage(i)
          const content=await page.getTextContent()
          const lines=['']
          for(const item of content.items){
            if(!('str' in item)) continue
            lines[lines.length-1]+=item.str+' '
            if(item.hasEOL) lines.push('')
          }
          const clean=lines.map(x=>x.replace(/\s+/g,' ').trim()).filter(Boolean)
          if(!clean.length) blank++
          if(chunks.length<501) chunks.push(...splitPage(clean.join(' '),i).slice(0,501-chunks.length))
          found.push(...passages(clean).map(x=>({...x,page:i})))
          page.cleanup()
        }
        setHits(found.slice(0,150))
        setSegments(chunks.slice(0,500))
        setStatus('Read '+count+' of '+doc.numPages+' pages · '+found.length+' matches'+(found.length>150?' (first 150 shown)':'')+' · '+blank+' pages without text. Scans require OCR.'+(chunks.length>500?' AI search limited to the first 500 passages.':''))
      }finally{await task.destroy()}
    }catch{setStatus('Cannot read this file. Try an unlocked, text-based PDF.')}
    finally{setBusy(false)}
  }
  return <section className="invest">
    <h2>Tender PDF analyser</h2>
    <p>Find specifications, eligibility, dates, values and possible brand or turnover conditions. Check each excerpt in context. Keyword matches alone cannot establish a restriction.</p>
    <label>Choose a public PDF · stays on this device · first 150 pages
      <input type="file" accept="application/pdf,.pdf" disabled={busy} onChange={e=>{
        const file=e.target.files?.[0]
        if(file) analyse(file)
      }}/>
    </label>
    <p role="status">{status}</p>
    {!!segments.length && <Semantic segments={segments} name={name}/>}
    {!!hits.length && <h3>Keyword matches</h3>}
    {hits.map((hit,i)=><article key={i}>
      <strong>Page {hit.page} · {hit.label}</strong>
      <p>{hit.quote}</p>
      <Save title={name+' · page '+hit.page+' · '+hit.label} text={hit.quote}/>
    </article>)}
  </section>
}
export function CaseFile(){
  const [entries,set]=useState<Entry[]>([])
  const [note,edit]=useState('')
  const [error,warn]=useState('')
  useEffect(()=>{
    function sync(){try{set(read())}catch{warn('Tab storage unavailable.')}}
    sync()
    window.addEventListener('case-update',sync)
    return ()=>window.removeEventListener('case-update',sync)
  },[])
  function download(){
    const text=['Paardarshi · Investigation file',new Date().toISOString(),'Screening indicators are not proof of corruption. Verify imported prices and document excerpts against their sources.',
      ...entries.map((e,i)=>[i+1+'. '+e.title,e.text,e.href && new URL(e.href,location.href).href].filter(Boolean).join('\n')),note].join('\n\n')
    const a=document.createElement('a')
    a.href=URL.createObjectURL(new Blob([text],{type:'text/plain;charset=utf-8'}))
    a.download='Paardarshi-case.txt'
    a.click()
    setTimeout(()=>URL.revokeObjectURL(a.href),1500)
  }
  return <>
    <section className="invest">
      <h2>Collected evidence · {entries.length}</h2>
      <p>Saved in this tab until it closes. Download before leaving. Check excerpts for personal details before sharing.</p>
      <div className="flex gap-4 flex-wrap"><Internal href="?view=tenders">Find tenders</Internal><Internal href="?view=prices">Compare prices</Internal><Internal href="?view=network">Explore relationships</Internal></div>
      {entries.map((e,i)=><article key={i}>
        <details><summary>{e.title}</summary><p className="whitespace-pre-wrap">{e.text}</p></details>
        <div className="flex gap-4">{e.href && <Internal href={e.href}>Review source</Internal>}
        <button className="textButton" onClick={()=>{try{write(entries.filter((_,j)=>j!==i))}catch{warn('Could not remove entry.')}}}>Remove</button></div>
      </article>)}
      <label>Questions for follow-up · included in download only<textarea value={note} rows={3} onChange={e=>edit(e.target.value)}/></label>
      <Button disabled={!entries.length} onClick={download}>Download case file</Button>
      <span role="status">{error}</span>
    </section>
    <Pdf/>
  </>
}
