'use client'
import { useState } from 'react'
import { Internal, useQueryForm } from './shared'
import {Save} from './case-file'
import { Button } from '../components/ui/button'

type Buyer = {name:string|null; records:{id:string;date:string|null;winner:string|null;category:string|null}[]}
type Edge = { buyers:Buyer[]; a: string; b: string; left: string; right: string; ids: string[] }
type Props = { data: { links: Edge[]; total: number }; p: URLSearchParams; years: string[] }
export function CoBids({ data, p, years }: Props) {
  const [selected, choose] = useState(0)
  const submit = useQueryForm()
  const page = Number(p.get('page') || 1)
  const url = (params: Record<string, string>) =>
    '?' + new URLSearchParams({ ...Object.fromEntries(p), ...params })
  const edges = data.links
  const active = edges[selected]
  const nodes = Array.from(new Set(edges.flatMap((edge) => [edge.a, edge.b])))
  const coords = (key: string) => {
    const angle = (2 * Math.PI * nodes.indexOf(key)) / nodes.length - Math.PI / 2
    return { x: 240 + 185 * Math.cos(angle), y: 240 + 185 * Math.sin(angle) }
  }
  const label = (key: string) => {
    const e = edges.find((x) => x.a === key || x.b === key)!
    return e.a === key ? e.left : e.right
  }
  return (
    <>
      <form onSubmit={submit} className="toolbar flex flex-wrap items-end gap-3">
        <input type="hidden" name="view" value="network" />
        <label className="flex-1 min-w-40">
          Assam vendor name or code
          <input name="q" maxLength={120} defaultValue={p.get('q') || ''} />
        </label>
        <label>
          Financial year
          <select name="fiscal_year" defaultValue={p.get('fiscal_year') || ''}>
            <option value="">All years</option>
            {years.map((y) => (
              <option key={y}>{y}</option>
            ))}
          </select>
        </label>
        <label>
          Min. shared tenders
          <input
            type="number"
            name="minimum"
            min={2}
            max={10000}
            required
            defaultValue={p.get('minimum') || 2}
          />
        </label>
        <Button>Apply</Button>
        <Internal href="?view=network">Reset</Internal>
      </form>
      <section>
        <h2>{data.total.toLocaleString('en-IN')} recurring bidder pairs</h2>
        <p>
          Each line joins two suppliers who bid on the same Assam tenders. Each tender counts once per pair,
          regardless of who won. <b>Repeated co-bidding is not evidence of collusion.</b> Bidder lists are
          incomplete and matching by name can introduce errors.
        </p>
        {!active ? (
          <p>No pairs match these filters.</p>
        ) : (
          <>
            <div className="pair network items-center">
              <svg
                className="bidmap"
                viewBox="0 0 480 480"
                role="img"
                aria-label="Shared tender links for this page. Select a pair in the list to inspect records."
              >
                {edges.map((e, i) => {
                  const a = coords(e.a),
                    b = coords(e.b)
                  return (
                    <g key={i} onClick={() => choose(i)} className="cursor-pointer">
                      <title>
                        {e.left} and {e.right} · {e.ids.length}
                      </title>
                      <line x1={a.x} x2={b.x} y1={a.y} y2={b.y} stroke="transparent" strokeWidth={16} />
                      <line
                        x1={a.x}
                        x2={b.x}
                        y1={a.y}
                        y2={b.y}
                        stroke={i === selected ? '#08735e' : '#aec9d9'}
                        strokeWidth={i === selected ? 6 : 3}
                      />
                    </g>
                  )
                })}
                {nodes.map((key) => {
                  const { x, y } = coords(key)
                  return (
                    <g key={key}>
                      <title>{label(key)}</title>
                      <circle
                        cx={x}
                        cy={y}
                        r="23"
                        fill={active.a === key || active.b === key ? '#08735e' : '#15344c'}
                      />
                      <text x={x} y={y + 4} fill="white" textAnchor="middle" fontSize={11}>
                        {key.slice(-5)}
                      </text>
                    </g>
                  )
                })}
              </svg>
              <div>
                {edges.map((e, i) => (
                  <button
                    className="pairButton"
                    aria-pressed={selected === i}
                    onClick={() => choose(i)}
                    key={i}
                  >
                    <span>
                      {e.left} · {e.right}
                    </span>
                    <b>{e.ids.length}</b>
                  </button>
                ))}
              </div>
            </div>
            <div className="row pagination">
              <span>
                {page > 1 && <Internal href={url({ page: String(page - 1) })}>← Previous</Internal>}
              </span>
              Page {page} of {Math.ceil(data.total / 8)}
              <span>
                {page * 8 < data.total && <Internal href={url({ page: String(page + 1) })}>Next →</Internal>}
              </span>
            </div>
          </>
        )}
      </section>
      {active && (
        <section aria-live="polite">
          <h2>{active.ids.length} shared tenders</h2>
          <p>Follow either supplier to filter the network, or open a tender for the bid evidence.</p>
          <div className="math">
            <Internal href={url({ q: active.a, page: '1' })}>
              {active.left} ({active.a})
            </Internal>{' '}
            &amp;{' '}
            <Internal href={url({ q: active.b, page: '1' })}>
              {active.right} ({active.b})
            </Internal>
          </div>
          <div className="invest">
            <h2>Who bought from this pair?</h2>
            <p>Each block represents one shared tender, ordered by award date with undated records last. A and B indicate the recorded winner. Other winners and missing outcomes are shown separately.</p>
            {active.buyers.map((buyer,i)=>{
              const outcome=(id:string|null)=>!id?'Unknown':id===active.a?'A':id===active.b?'B':'Other'
              const wins=buyer.records.map(r=>outcome(r.winner))
              const title=buyer.name || 'Buyer unavailable'
              const text=['A · '+active.left+' ('+active.a+')','B · '+active.right+' ('+active.b+')',
                ...buyer.records.map(r=>[r.id,r.date || 'Undated',r.category,'Winner '+outcome(r.winner)].join(' · '))].join('\n')
              return <article key={i}>
                <strong>{title} · {wins.length} shared</strong>
                <p>A · {active.left} ({wins.filter(w=>w==='A').length} wins) &nbsp; B · {active.right} ({wins.filter(w=>w==='B').length} wins)</p>
                <div className="flex flex-wrap gap-2 mb-3">
                  {buyer.records.map((r,j)=><Internal className={'outcome win'+wins[j]} key={r.id}
                    title={[r.id,r.date || 'Undated',r.category].join(' · ')}
                    aria-label={r.id+' winner '+wins[j]}
                    href={'?view=tender&pair=1&id='+encodeURIComponent(r.id)}>{wins[j]}</Internal>)}
                </div>
                <Save title={'Shared bids · '+title} text={text} href={url({q:active.a,page:'1'})}/>
              </article>
            })}
          </div>
          <div className="flex flex-wrap gap-4 mt-4">
            {active.ids.map((id) => (
              <Internal key={id} href={'?view=tender&pair=1&id=' + encodeURIComponent(id)}>
                {id.slice(3)} →
              </Internal>
            ))}
          </div>
        </section>
      )}
    </>
  )
}
