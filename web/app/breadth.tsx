import { Internal, useQueryForm } from './shared'
import { Button } from '../components/ui/button'
import { ArrowRight, ExternalLink } from 'lucide-react'
type R = Record<string, any>
const n = (x: number) => (x == null ? '—' : x.toLocaleString('en-IN', { maximumFractionDigits: 3 }))
const amt = (x: number) => (x == null ? 'Unavailable' : '₹' + n(x))
function link(values: R) {
  return '?' + new URLSearchParams(values)
}
function Tender({ id }: { id: string }) {
  return (
    <Internal className="block" href={link({ view: 'tender', id })}>
      {id} <ArrowRight />
    </Internal>
  )
}

function Graph({ b, rows }: { b: R; rows: R[] }) {
  const max = Math.ceil(Math.max(b.fence * 1.12, ...rows.map((x) => x.ratio * 1.04)) * 2) / 2
  const x = (v: number) => (100 * v) / max + '%'
  return (
    <div className="plot" aria-label="Award ratios relative to statewide median and threshold">
      {Array.from({ length: 6 }, (_, i) => (
        <span className="tick" key={i} style={{ left: i * 20 + '%' }}>
          {n((max * i) / 5)}×
        </span>
      ))}
      <div style={{ left: x(b.q1), width: x(b.q3 - b.q1) }} className="quartiles" />
      <div style={{ left: x(b.median) }} className="median" />
      <div style={{ left: x(b.fence) }} className="fence" />
      {rows.map((r, i) => (
        <Internal
          key={r.id}
          className={r.ratio > b.fence ? 'dot high' : 'dot'}
          title={r.tender_ref + ' · ' + n(r.ratio) + '×'}
          aria-label={r.tender_ref + ' ratio ' + n(r.ratio)}
          href={link({ view: 'tender', id: r.id })}
          style={{ left: x(r.ratio), top: 10 + i * 5 + '%' }}
        >
          <span className="dotLabel">{n(r.ratio)}×</span>
        </Internal>
      ))}
    </div>
  )
}
function Prices({ d, p }: { d: R; p: URLSearchParams }) {
  const b = d.benchmark
  return (
    <>
      <section className="prices">
        <div className="row">
          <h2>{d.state} · Award relative to estimate</h2>
          <span>State reference · {n(b?.n)} eligible tenders</span>
        </div>
        <p>
          Recorded award ÷ original estimate. A ratio of 1× means the two amounts agree. Each point represents
          the total recorded award. Unit prices and final spending are unavailable in these records. Filters
          change the records displayed and keep the statewide reference fixed.
        </p>
        {b && (
          <>
            <div className="quartileStats">
              <b>Q1 {n(b.q1)}×</b>
              <b>Median {n(b.median)}×</b>
              <b>Q3 {n(b.q3)}×</b>
              <b>Upper fence {n(b.fence)}×</b>
            </div>
            <small>
              Q3 + 1.5 × (Q3 − Q1) · At least 20 valid records · excludes ratios above 10× and non-INR awards.
              Estimate currency assumed INR when absent.
            </small>
            {d.items.length > 0 && d.items[0].ratio != null && (
              <>
                <Graph b={b} rows={d.items} />
                <small>
                  Dots open the tenders on this page. Green band covers the middle 50% of the state. The
                  dashed line marks the upper fence.
                </small>
              </>
            )}
          </>
        )}
        <div className="row mt-4">
          <h2>
            {n(d.total)} {p.get('excluded') === 'true' ? 'exclusions' : 'comparisons'}
          </h2>
          <Internal
            href={link({
              ...Object.fromEntries(p),
              excluded: p.get('excluded') === 'true' ? 'false' : 'true',
              page: '1',
            })}
          >
            {p.get('excluded') === 'true' ? 'View comparisons' : 'Inspect exclusions'} →
          </Internal>
        </div>
        <div className="scroll stackRows">
          <table>
            <thead>
              <tr>
                <th>Tender / Buyer</th>
                <th>Bidders</th>
                <th>Estimate</th>
                <th>INR award</th>
                <th>Ratio or exclusion</th>
              </tr>
            </thead>
            <tbody>
              {d.items.map((r: R) => (
                <tr key={r.id}>
                  <td>
                    <Tender id={r.id} />
                    {r.buyer}
                    <small>
                      {r.title} · {r.fiscal_year}
                    </small>
                  </td>
                  <td data-label="Bidders">{n(r.bidders)}</td>
                  <td data-label="Estimate">{amt(r.estimate)}</td>
                  <td data-label="INR award">{amt(r.inr)}</td>
                  <td data-label={r.ratio == null ? 'Exclusion' : 'Ratio'}>
                    {r.ratio == null ? r.reason : <span className={'badge ' + r.status}>{n(r.ratio)}×</span>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  )
}
function Gem({ d }: { d: R }) {
  return (
    <section id="gem">
      <h2>GeM · Unit-price evidence</h2>
      <p>
        Public L1 quotes are the lowest evaluated offers, not signed contracts. Only verified single-item bids
        qualify. Each comparison excludes the target and needs five other bids with identical specifications,
        unit, region, year and tax basis, at half to twice the quantity.
      </p>
      <strong>
        {d.gem.filter((x: R) => x.fence != null).length} of {d.gem.length} bids evaluable
      </strong>
      {d.gem.map((x: R) => (
        <div className="math my-3" key={x.ref}>
          <a href={x.url} target="_blank" rel="noreferrer">
            {x.ref} <ExternalLink />
          </a>{' '}
          · {x.item} · Quantity {x.quantity}
          <p>
            {x.status === 'not_enough_data'
              ? 'Not enough data to check'
              : x.status === 'triggered'
                ? 'Triggered'
                : 'Not triggered'}{' '}
            · {x.reason}
          </p>
          {x.price != null && (
            <p>
              {x.spec} · {x.region} · {x.year} · {x.tax} · {amt(x.l1)} ÷ {x.quantity} = {amt(x.price)} per{' '}
              {x.unit}. Peers: {x.peers.join(', ') || 'None'}
            </p>
          )}
          {x.fence != null && (
            <p>
              Median {amt(x.median)} · Above {n(x.q3)} + 1.5 × ({n(x.q3)} − {n(x.q1)}) = {amt(x.fence)}
            </p>
          )}
          <small>
            {x.start} → {x.end} · {x.days} completed days · {x.bidders} participating sellers · retrieved{' '}
            {x.captured}
          </small>
        </div>
      ))}
      <h3 className="font-semibold">Competition across sources</h3>
      <p>
        Median values with eligible sample sizes. Assam uses goods tenders with known windows or eligible
        bidder counts. GeM uses public participation lists. Different periods, definitions and small samples
        limit comparisons.
      </p>
      <div className="scroll stackRows">
        <table>
          <thead>
            <tr>
              <th>Source</th>
              <th>Submission days</th>
              <th>Bidders</th>
            </tr>
          </thead>
          <tbody>
            {['Assam goods', 'GeM sample'].map((s, i) => (
              <tr key={s}>
                <td>{s}</td>
                {d.comparison.slice(i * 2, i * 2 + 2).map((v: R, j: number) => (
                  <td key={j} data-label={j ? 'Bidders' : 'Days'}>
                    {n(v.median)} · n={n(v.n)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}
function Entities({ d, p }: { d: R; p: URLSearchParams }) {
  const vendor = p.get('kind') !== 'buyer'
  return (
    <>
      <section>
        <h2>
          {n(d.total)} {vendor ? 'vendors' : 'buyers'} with recorded awards
        </h2>
        <p>Identified winning INR awards only. Select a name for the buyer-year breakdown.</p>
        <div className="scroll stackRows">
          <table>
            <thead>
              <tr>
                <th>Name</th>
                <th>Awards</th>
                <th>Recorded value</th>
              </tr>
            </thead>
            <tbody>
              {d.directory.map((r: R) => (
                <tr key={r.key} className={r.key === d.key ? 'bg-emerald-50' : ''}>
                  <td>
                    <Internal href={link({ ...Object.fromEntries(p), key: r.key }) + '#profile'}>
                      {r.label}
                    </Internal>
                  </td>
                  <td data-label="Awards">{r.count}</td>
                  <td data-label="Recorded value">{amt(r.amount)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
      {d.key && (
        <section id="profile">
          <h2>{d.label}</h2>
          {d.aliases.length > 0 && <p>Recorded organisation spellings · {d.aliases.join(' / ')}</p>}
          <p>
            Share of observed buyer spending by supplier, April to March. Select a relationship to see its
            numerator, denominator and award records.
          </p>
          {d.breakdown.map((r: R, i: number) => (
            <details key={i}>
              <summary>
                {r.year || 'Year unknown'} · {r.state} · {vendor ? r.buyer : r.vendor} ·{' '}
                {n((100 * r.amount) / r.total)}%
              </summary>
              <p>
                {amt(r.amount)} ÷ {amt(r.total)} · {r.ids.length} awards
              </p>
              <Internal
                href={link({
                  view: 'entities',
                  kind: vendor ? 'buyer' : 'vendor',
                  key: vendor ? r.buyer : r.vid,
                })}
              >
                Open {vendor ? 'buyer' : 'vendor'} profile →
              </Internal>
              {r.ids.map((id: string, j: number) => (
                <Tender key={j} id={id} />
              ))}
            </details>
          ))}
        </section>
      )}
    </>
  )
}
export function Breadth({ view, d, p, f }: { view: string; d: R; p: URLSearchParams; f: R }) {
  const submit = useQueryForm()
  const price = view === 'prices',
    review = view === 'review',
    page = Number(p.get('page') || 1),
    size = review ? 20 : 15
  return (
    <>
      <form onSubmit={submit} className="toolbar flex items-end flex-wrap gap-3">
        <input type="hidden" name="view" value={view} />
        {view === 'entities' && (
          <label>
            Show
            <select name="kind" defaultValue={p.get('kind') || 'vendor'}>
              <option value="vendor">Vendors</option>
              <option value="buyer">Buyers</option>
            </select>
          </label>
        )}
        <label className="flex-1 min-w-40">
          {price ? 'Title, buyer or tender ID' : 'Name'}
          <input name="q" defaultValue={p.get('q') || ''} />
        </label>
        {!review &&
          (price ? ['state', 'fiscal_year', 'category'] : ['state', 'fiscal_year']).map((k) => (
            <label key={k}>
              {{ state: 'State', fiscal_year: 'Financial year', category: 'Category' }[k]}
              <select name={k} defaultValue={p.get(k) || (price && k === 'state' ? 'Assam' : '')}>
                {(!price || k !== 'state') && <option value="">All</option>}
                {f[k].map((s: string) => (
                  <option key={s}>{s}</option>
                ))}
              </select>
            </label>
          ))}
        <Button>Apply</Button>
        <Internal href={'?view=' + view}>Reset</Internal>
      </form>
      {!d.total && (
        <section className="empty">
          <h2>No matching records</h2>
          <Internal href={'?view=' + view}>Clear filters</Internal>
        </section>
      )}
      {price ? (
        <Prices d={d} p={p} />
      ) : review ? (
        <section>
          <h2>Organisation matches · {n(d.total)}</h2>
          <p>
            Read-only review queue. A similar spelling alone does not establish identity. Pending pairs remain
            separate.
          </p>
          {d.items.map((x: R, i: number) => (
            <details key={i}>
              <summary>
                <span className={'badge ' + (x.merged ? 'not_triggered' : 'triggered')}>
                  {x.merged ? 'Merged' : 'Pending'}
                </span>{' '}
                {x.kept} / {x.other}
              </summary>
              <p>
                {x.state} · Similarity {x.score}/100 · {x.reason}
              </p>
            </details>
          ))}
        </section>
      ) : (
        <Entities d={d} p={p} />
      )}
      <div className="row pagination">
        <span>
          {page > 1 && (
            <Internal href={link({ ...Object.fromEntries(p), key: '', page: page - 1 })}>← Previous</Internal>
          )}
        </span>
        {page} / {Math.max(1, Math.ceil(d.total / size))}
        {page * size < d.total && (
          <Internal href={link({ ...Object.fromEntries(p), key: '', page: page + 1 })}>Next →</Internal>
        )}
      </div>
      {price && <Gem d={d} />}
    </>
  )
}
