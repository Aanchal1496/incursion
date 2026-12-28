'use client'
import {Exports} from './exports'
import {CoBids} from './network'
import {Breadth} from './breadth'
import {useState,useEffect,useRef} from 'react'
import dynamic from 'next/dynamic'
import {BarChart3,Network,GitCompare,Share2,Landmark,LayoutDashboard,Search,Database,ArrowRight,ArrowLeft,FileText,Building2,Users,IndianRupee,SlidersHorizontal,ChevronRight,Flag,Info,ShieldCheck,ExternalLink} from 'lucide-react'
import {Button} from '../components/ui/button'
const Chart=dynamic(()=>import('./chart'),{ssr:false})
type Row=Record<string,any>
const num=(x:number)=>x==null?'—':x.toLocaleString('en-IN')
const money=(x:number)=>x==null?'Unavailable':'₹'+(x>=1e7?(x/1e7).toLocaleString('en-IN',{maximumFractionDigits:2})+' Cr':x>=1e5?(x/1e5).toFixed(2)+' lakh':num(x))
const date=(x:string)=>x?new Date(x.slice(0,10)+'T00:00:00').toLocaleDateString('en-IN',{day:'numeric',month:'short',year:'numeric'}):'Not published'
const views=['Overview','Procurement explorer','Data quality','Tender investigation','Price comparisons','Buyers & vendors','Name review','Co-bidding network']
const icons=[LayoutDashboard,Search,Database,null,BarChart3,Network,GitCompare,Share2]
const paths=['overview','tenders','data-quality','tender','prices','entities','review','network']
const statuses:Record<string,string>={triggered:'Triggered',not_triggered:'Not triggered',not_enough_data:'Not enough data to check'}
const names=['Short window','Single bid','Buyer concentration','Above estimate fence','Others rejected','Amendments']
const rate=(r:Row)=>r.tested?(100*r.hit/r.tested).toFixed(1)+'%':'—'
const href=(p:URLSearchParams,v:number,values:Row={})=>{
 const a=new URLSearchParams(p)
 a.set('view',paths[v]);a.delete('id')
 Object.entries(values).forEach(([k,x])=>x?a.set(k,x):a.delete(k))
 return '?'+a
}
function Filters({p,f,v}:{p:URLSearchParams,f:Row,v:number}){
 const advanced=useRef<HTMLDetailsElement>(null)
 return <form key={p.toString()} onSubmit={e=>{
 e.preventDefault()
 const form=new FormData(e.currentTarget)
 const params=new URLSearchParams(p)
 form.forEach((val,k)=>val?params.set(k,String(val)):params.delete(k))
 params.delete('page');location.search=params.toString()
 }}>
 {v===1&&<>
 <div className="flex gap-2 flex-wrap"><label className="search"><Search/><input name="q" aria-label="Search" defaultValue={p.get('q')||''} maxLength={200} placeholder="Search item, buyer, vendor, tender ID or OCID"/></label>
 <Button>Search</Button><Button variant="outline" asChild><a href="?view=tenders">Reset</a></Button></div>
 <div className="filters">
 {Object.entries({state:'State',fiscal_year:'Year',category:'Category',source:'Source',flag:'Indicator',sort:'Sort by'}).map(([k,label])=><label key={k}>{label}
 <select name={k} defaultValue={p.get(k)||''}>
 {k==='sort'?<><option value="">Most flags</option><option value="latest">Latest</option><option value="value">Highest award</option><option value="bids">Most bidders</option></>:<>
 <option value="">All</option>
 {k==='flag'?<><option value="any">Any flag</option>{f.rules.map((x:string,i:number)=><option key={x} value={i}>{x}</option>)}<option value="none">No flags · evaluated</option><option value="missing">Incomplete checks</option></>:f[k].slice().sort().map((x:string)=><option key={x} value={x}>{x.replaceAll('_',' ')}</option>)}</>}
 </select></label>)}
 <label>Buyer<input name="buyer" defaultValue={p.get('buyer')||''}/></label><label>Vendor<input name="vendor" defaultValue={p.get('vendor')||''}/></label>
 </div></>}
 <details ref={advanced}><summary><SlidersHorizontal/> Screening settings · under {p.get('days')||f.days} days · above {p.get('share')||f.share}%</summary>
 <div className="flex flex-wrap gap-3 items-end py-3">
 <label>Days below<input name="days" type="number" required min="1" max="90" defaultValue={p.get('days')||f.days}/></label>
 <label>Share above (%)<input name="share" type="number" required min="1" max="100" defaultValue={p.get('share')||f.share}/></label>
 <label>Himachal “limited” method<select name="mapped" defaultValue={p.get('mapped')||'true'}><option value="true">Assume open</option><option value="false">Keep limited</option></select></label>
 <Button>Recalculate</Button></div></details>
 </form>
}
function Results({rows,p}:{rows:Row[],p:URLSearchParams}){
 return <div className="scroll"><table><thead><tr>{['Tender / Buyer','State','Award (INR)','Bidders','Indicators',''].map(x=><th key={x}>{x}</th>)}</tr></thead>
 <tbody>{rows.map(r=><tr key={r.id}><td><a className="subject" href={href(p,3,{id:r.id})}>{r.title||r.tender_ref}</a><small>{r.tender_ref} · {r.buyer||'Unknown buyer'}</small></td><td>{r.state}<small>{r.fiscal_year}</small></td><td title={num(r.inr)}>{money(r.inr)}</td><td>{r.bidders??'—'}</td><td>{r.flags.length?r.flags.map((i:number)=><span className="badge triggered" key={i}>{names[i]}</span>):r.tested?'No defined risk indicators triggered':'Not enough data to check'}<small>{r.tested}/{names.length} evaluated</small></td><td><a aria-label={'Open '+r.tender_ref} href={href(p,3,{id:r.id})}><ChevronRight/></a></td></tr>)}</tbody></table></div>
}
function Rates({d,f}:{d:Row,f:Row}){
 return <section><h2>Indicator coverage</h2><p>Triggered / evaluated in each state. Concentration counts buyer-years.</p>
 {Object.keys(d.rates).sort().map(s=><div key={s} className="mt-4"><strong>{s}</strong> {d.states&&<span> · {num(d.states[s])} tenders</span>}
 {d.rates[s].map((r:Row,i:number)=><div className="rate" key={i}><span>{f.rules[i]}</span><span>{num(r.hit)} / {num(r.tested)}</span><b>{rate(r)}</b></div>)}</div>)}</section>
}
function Overview({d,p,f}:{d:Row,p:URLSearchParams,f:Row}){
 const metrics=[['Tenders',num(d.total),Building2],['Recorded awards',money(d.amount),IndianRupee],['Vendors',num(d.vendors),Users],['Flagged tenders',num(d.flagged),Flag]] as const
 return <>
 <div className="metrics">{metrics.map(([title,value,Icon],i)=><section key={title}><Icon/><p>{title}</p><strong>{value}</strong><small>{[num(d.buyers)+' buyers',num(d.recorded)+' tenders with INR awards','All registry entries','At least one indicator'][i]}</small></section>)}</div>
 <div className="pair"><section><h2>Tenders by financial year</h2><p>April to March · known fiscal years</p><Chart years={d.years}/></section><Rates d={d} f={f}/></div>
 <section><div className="row"><h2>Records to review</h2><a href={href(p,1)}>View all <ArrowRight/></a></div><p>Most indicators first, then newest publication. Concentration applies to the buyer-year.</p><Results rows={d.recent} p={p}/></section></>
}
function Evidence({ev,keys}:{ev:Row,keys?:string[]}){
 return <>
 {keys?.length!==0&&<div className="scroll"><table><thead><tr><th>Source field</th><th>Raw</th><th>Normalised</th></tr></thead><tbody>
 {ev.fields.filter((x:Row)=>!keys||keys.includes(x.key)).map((x:Row)=><tr key={x.key}><td>{x.path}<small>{x.source}</small></td><td>{String(x.raw??'—')}</td><td>{String(x.clean??'—')}</td></tr>)}</tbody></table></div>
 }{ev.files.map((x:Row)=><p key={x.source+x.file}><a href={x.page} target="_blank" rel="noreferrer">{x.source} <ExternalLink/></a> · {x.file}{x.line?' · row '+x.line:''}<small>{x.origin}</small></p>)}</>
}
function Detail({d,p}:{d:Row,p:URLSearchParams}){
 return <>
 <section><a href={href(p,1,{state:'',q:d.tender_ref,flag:'',page:'',source:'',category:'',buyer:'',vendor:'',fiscal_year:''})}><ArrowLeft/> Explorer</a><p className="mt-4">{d.state} / {d.tender_ref} / {d.ocid}</p>
 <h2 className="title">{d.title||d.tender_ref}</h2>
 <div className="flex flex-wrap gap-4">{d.buyer&&<a href={'?view=entities&kind=buyer&key='+encodeURIComponent(d.buyer)}>Buyer history →</a>}{d.winner_id&&<a href={'?view=entities&kind=vendor&key='+d.winner_id}>Vendor history →</a>}<a href={'?view=prices&state='+encodeURIComponent(d.state)+'&q='+encodeURIComponent(d.tender_ref)}>Compare award →</a></div><p>{d.buyer||'The buyer'} {d.bid_start?'opened bidding on '+date(d.bid_start):'has no recorded submission start'}. {d.bidders!=null&&d.bidders_basis!=='not_final'&&d.bidders>0?'The record lists '+d.bidders+(d.bidders===1?' bidder.':' bidders.'):'A final bidder count is unavailable.'} {d.inr?'Recorded INR awards total ₹'+num(d.inr)+'.':'No identifiable INR award total.'} {d.vendor&&'Supplier: '+d.vendor+'.'}</p>
 <div className="timeline">{d.timeline.map(([label,x]:string[])=><div key={label} className={x?'known':''}><strong>{label}</strong><small>{date(x)}</small></div>)}</div>
 <details><summary>Procurement glossary</summary><p>L1 is the lowest evaluated eligible bid. A BOQ lists quantities and work. A corrigendum changes tender terms. In a reverse auction, suppliers compete by lowering offers.</p></details></section>
 <Exports id={d.id} p={p}/>
 <section><h2>Flag receipts</h2><p>{d.flags.length?d.flags.length+' of '+names.length+' indicators triggered':d.tested?'No defined risk indicators triggered':'Not enough data to check'} · {d.tested} evaluated</p>
 {d.receipts.map((x:Row,i:number)=><details key={i} open={x.status==='triggered'||(i===4&&p.has('pair'))}><summary>{x.name} <span className={'badge '+x.status}>{statuses[x.status]}</span></summary>
 <p>{x.explanation}</p>
 <div className="math"><strong>{x.formula}</strong><p>Threshold · {x.threshold}</p><div>{x.calculation}</div><strong>{x.reason} {x.tier}</strong></div>
 <p>{d.state} · {num(x.rate.hit)} of {num(x.rate.tested)} evaluated {i===2?'buyer-years':'tenders'} triggered ({rate(x.rate)}).</p>
 {i===1&&<p>Stage · {d.stage||'Unknown'}. {d.assumption} {d.assumption&&p.get('mapped')==='false'&&'The mapping is currently disabled.'}</p>}
 {i===2&&<><p>{d.buyer} · FY {d.fiscal_year} · April to March</p>{x.members.length>0&&<details><summary>Inspect {x.members.length} contributing awards</summary>{x.members.map((a:Row,j:number)=><p key={j}><a href={href(p,3,{id:a.id})}>{a.ref}</a> · {a.vendor} · ₹{num(a.amount)} · {a.path}</p>)}</details>}</>}
 {x.statuses?.map((b:Row,j:number)=><p key={j}>Bid {b.bid_number} · {b.vendor_id&&<a href={'?view=network&q='+encodeURIComponent(b.vendor_id)}>{b.vendor} ({b.vendor_id})</a>} · {b.status} {b.is_winner?' · Winner':''}</p>)}
 <Evidence ev={d.evidence} keys={x.fields}/></details>)}</section>
 <section><h2>Source evidence</h2><p>Selected public fields and changes. Personal details are withheld.</p>
 {d.evidence.edits.map((x:Row,i:number)=><p key={i}><strong>{x.field}</strong> · {x.raw??'Blank'} → {x.clean??'Excluded'} · {x.reason} ({x.source})</p>)}
 <Evidence ev={d.evidence}/></section></>
}

function Quality({d,p,f}:{d:Row,p:URLSearchParams,f:Row}){
 return <>
 <section><h2>Public sources</h2><p>Downloaded snapshots joined by tender reference. Counts below are linked source records, which can overlap. Unit prices and final payment data are unavailable.</p>
 {d.sources.map((x:Row)=><details key={x.key}><summary>{x.title} · {num(d.records[x.key])}</summary><p>{x.origin} · {x.licence}</p><a href={x.page}>{x.page}</a><small>Downloaded {date(x.downloaded_at)} · SHA256 {x.sha256}</small></details>)}</section>
 <div className="pair"><Rates d={d} f={f}/><section><h2>Repair log</h2><p>Changes by rule, including rejected values.</p>{Object.entries(d.rules).map(([k,n])=><div className="row" key={k}><span>{k.replaceAll('_',' ')}</span><strong>{num(Number(n))}</strong></div>)}</section></div>
 <section><h2>How we resolved discrepancies</h2>
 {d.example&&<p>Assam processed CSV · {d.example[1]} bidders → {d.example[2]} after counting distinct bids in the original file. <a href={href(p,3,{id:d.example[0]})}>Inspect {d.example[0]}</a></p>}
 <p>{d.assumption}</p><p>Organisation names are normalised and compared in context. {num(d.merged)} near matches merged · {num(d.review)} await review. Similar names can still represent different suppliers.</p>
 {d.alias&&<p>{d.alias[1]} → {d.alias[0]} · similarity {d.alias[2]}/100</p>}</section></>
}
export default function Home(){
 const [p,setP]=useState<URLSearchParams>()
 const [d,setD]=useState<Row>()
 const [f,setF]=useState<Row>()
 const [error,setError]=useState(false)
 const [attempt,setAttempt]=useState(0)
 const v=Math.max(0,paths.indexOf(p?.get('view')||'overview'))
 useEffect(()=>{setP(new URLSearchParams(location.search))},[])
 useEffect(()=>{
 if(!p)return
 const q=new URLSearchParams(p);if(!q.get('sort'))q.delete('sort')
 const get=async(path:string)=>{const res=await fetch('/api/'+path);if(!res.ok)throw Error();return res.json()}
 let cancelled=false
 let timer:number|undefined
 async function load(retry=0){
 try{
 const [filters,data]=await Promise.all([get('filters'),get((v===3?'tenders/'+encodeURIComponent(p!.get('id')||'unknown'):paths[v])+'?'+q)])
 if(!cancelled){setF(filters);setD(data)}
 }catch{
 if(cancelled)return
 if(retry<4)timer=window.setTimeout(()=>load(retry+1),1500*(retry+1))
 else setError(true)
 }
 }
 load()
 return ()=>{cancelled=true;window.clearTimeout(timer)}
 },[v,p,attempt])
 const page=Number(p?.get('page')||1)
 return <><aside><div className="brand"><Landmark/>Paardarshi</div><small>PUBLIC PROCUREMENT</small><nav>{icons.map((Icon,i)=>Icon&&<a key={i} className={v===i||v===3&&i===1?'active':''} href={'?view='+paths[i]}><Icon/>{views[i]}</a>)}</nav><footer><ShieldCheck/> Every flag comes<br/>with a receipt.</footer></aside>
 <main><header><div><small>INDIA &nbsp; / &nbsp; PROCUREMENT INTELLIGENCE</small><h1>{views[v]}</h1></div>{v!==1&&<Button asChild><a href="?view=tenders"><Search/>Explore tenders</a></Button>}</header>
 <div className="notice"><Info/> Risk indicators are not proof of corruption.</div>
 {error?<section>Could not load this view. Check the API and URL. <Button onClick={()=>{setError(false);setAttempt(attempt+1)}}>Retry</Button> <a href="?view=overview">Return to overview</a></section>:!d||!p||!f?<section role="status">Loading procurement records…</section>:<>
 {v<4&&<Filters p={p} f={f} v={v}/>}
 {v===7?<CoBids p={p} years={f.fiscal_year} data={{links:d.links,total:d.total}}/>:v>=4?<Breadth view={paths[v]} d={d} p={p} f={f}/>:v===0?<Overview d={d} p={p} f={f}/>:v===2?<Quality d={d} p={p} f={f}/>:v===3?<Detail d={d} p={p}/>:<section>
 <div className="row"><h2>{num(d.total)} tenders</h2><span>Page {page} of {Math.max(1,Math.ceil(d.total/12))}</span></div>
 <p>Most flags ranks by count of triggered indicators. Concentration is buyer-year context.</p>
 {d.items.length?<Results rows={d.items} p={p}/>:<p>No results here. <a href="?view=tenders">Clear filters</a></p>}
 <div className="row mt-4"><span>{page>1&&<a href={href(p,1,{page:page-1})}><ArrowLeft/> Previous</a>}</span>{page*12<d.total&&<a href={href(p,1,{page:page+1})}>Next <ArrowRight/></a>}</div></section>}
 </>}</main></>
}
