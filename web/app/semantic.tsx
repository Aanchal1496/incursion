import {useEffect,useRef,useState} from 'react'
import {Button} from '../components/ui/button'
import {Save} from './case-file'

export type Segment = {page:number; text:string}
type Match = {i:number;label:string;score:number}

export function Semantic({segments,name}:{segments:Segment[];name:string}){
  const worker=useRef<Worker | null>(null)
  const [query,setQuery]=useState('')
  const [question,setQuestion]=useState('')
  const [pending,setPending]=useState('')
  const [error,setError]=useState('')
  const [hits,setHits]=useState<Match[] | null>(null)
  useEffect(()=>()=>worker.current?.terminate(),[])
  function stop(){
    worker.current?.terminate()
    worker.current=null
    setPending('')
    setHits(null)
  }
  function run(q:string){
    setError('')
    setQuestion(q)
    setHits(null)
    const first=!worker.current
    setPending(first?'Loading local AI…':'Searching…')
    function failed(){
      stop()
      setError('The local model could not start. Run npm run prepare-model in web and restart the app. Keyword matches are still available.')
    }
    try{
      const engine=worker.current ??= new Worker('/semantic.mjs',{type:'module'})
      engine.onerror=failed
      engine.onmessage=({data})=>{
        if(data.failed) return failed()
        if(data.progress) return setPending('Reading passage '+data.progress+' of '+segments.length)
        setHits(data.matches)
        setPending('')
      }
      engine.postMessage({texts:first?segments.map(s=>s.text):undefined,question:q})
    }catch{failed()}
  }
  return <div className="readerPanel">
    <h3>Ask this PDF</h3>
    <p>MiniLM matches English questions to original passages on this device. Check the cited page before using a match. A missing match does not rule out a clause.</p>
    <form className="flex flex-wrap items-center gap-2" onSubmit={e=>{e.preventDefault();if(query.trim()&&!pending)run(query.trim())}}>
      <input aria-label="Question about this document" className="flex-1 min-w-48" value={query} maxLength={300} onChange={e=>setQuery(e.target.value)} placeholder="When do the goods have to arrive?"/>
      <Button disabled={!!pending||!query.trim()}>Find passages</Button>
      <Button type="button" variant="outline" disabled={!!pending} onClick={()=>run('')}>Review six topics</Button>
    </form>
    <p role="status">{error || pending || (hits && (question || 'Topic review')+' · '+hits.length+' matches')}</p>
    {pending && <button className="textButton" onClick={stop}>Cancel analysis</button>}
    {hits?.map(({i,label,score})=>{
      const {page,text}=segments[i]
      const title=name+' · page '+page+' · '+(question || label)
      return <article key={label+i}>
        <strong>{label} · Page {page}</strong> <small>Similarity {score.toFixed(2)}</small>
        <p>{text}</p>
        <Save title={title} text={'MiniLM retrieval · check against original\n'+text}/>
      </article>
    })}
    <small>Cosine similarity measures text relevance, not certainty. Matches below 0.25 are hidden.</small>
  </div>
}
