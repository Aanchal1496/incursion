import { useState } from 'react'
import { useRouter } from 'next/navigation'
import {
  ArrowLeft,
  ArrowRight,
  ChevronRight,
  ChevronsLeft,
  ChevronsRight,
  Flag,
  ListFilter,
  Search,
  SearchX,
  X,
  ArrowDownWideNarrow,
  Download,
} from 'lucide-react'
import { Button } from '../components/ui/button'
import { Internal, Row, num, money, names, flagSummary, href, useQueryForm } from './shared'

export function Results({ rows, p }: { rows: Row[]; p: URLSearchParams }) {
  return (
    <div className="scroll">
      <table className="tenders">
        <thead>
          <tr>
            <th>Tender & buyer</th>
            <th>State</th>
            <th>Award (INR)</th>
            <th>Bidders</th>
            <th>Indicators</th>
            <th aria-label="Open tender" />
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => {
            const url = href(p, 3, { id: r.id }),
              title = r.title || r.tender_ref
            return (
              <tr key={r.id}>
                <td>
                  <Internal
                    className="subject"
                    href={url}
                    title={[title, ...r.flags.map((i: number) => names[i])].join(' · ')}
                  >
                    {title}
                  </Internal>
                  <small title={r.tender_ref + ' · ' + r.buyer}>
                    {r.tender_ref} · {r.buyer || 'Unknown buyer'}
                  </small>
                </td>
                <td>
                  {r.state}
                  <small>{r.fiscal_year ? 'FY ' + r.fiscal_year : 'Year unknown'}</small>
                </td>
                <td className="amount" title={r.inr != null ? '₹' + num(r.inr) : undefined}>
                  {money(r.inr)}
                </td>
                <td>
                  {r.bidders ?? '—'}
                  <span className="phoneLabel"> {r.bidders === 1 ? 'bidder' : 'bidders'}</span>
                </td>
                <td>
                  <span
                    title={r.flags.map((i: number) => names[i]).join(' · ')}
                    className={r.flags.length ? 'badge triggered' : 'noFlag'}
                  >
                    {!!r.flags.length && <Flag />}
                    {flagSummary(r)}
                  </span>
                  <small>
                    {r.tested}/{names.length} evaluated
                  </small>
                </td>
                <td>
                  <ChevronRight />
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

const fields = {
  state: 'State',
  fiscal_year: 'Financial year',
  category: 'Category',
  flag: 'Indicator',
  source: 'Source',
  buyer: 'Buyer',
  vendor: 'Vendor',
  above: 'Award above ₹',
}
const flagLabels = { any: 'Any flag', none: 'No flags · evaluated', missing: 'Incomplete checks' }
const pretty = (s: string) =>
  s
    .replaceAll('_', ' ')
    .replace('ocds', 'OCDS')
    .replace(/^./, (c) => c.toUpperCase())
function Filters({ p, f }: { p: URLSearchParams; f: Row }) {
  const advanced = ['source', 'vendor', 'buyer', 'above']
  const [more, toggle] = useState(advanced.some((k) => p.has(k)))
  const submit = useQueryForm()
  const applied = ['q', ...Object.keys(fields)].filter((k) => p.get(k))
  const display = (k: string) => (k === 'flag' ? flagLabels[p.get(k)] || f.rules[p.get(k)] : pretty(p.get(k)))
  return (
    <form className="finder" role="search" onSubmit={submit}>
      <input name="view" type="hidden" value="tenders" />
      <input name="sort" type="hidden" value={p.get('sort') || ''} />
      <div className="finderBar">
        <label className="field">
          <Search />
          <input
            type="search"
            name="q"
            aria-label="Search"
            aria-keyshortcuts="/"
            defaultValue={p.get('q') || ''}
            maxLength={200}
            placeholder="Item, buyer, vendor, ID or OCID"
          />
        </label>
        <Button type="button" variant="outline" aria-expanded={more} onClick={() => toggle(!more)}>
          <ListFilter />
          {more ? 'Fewer filters' : 'More filters'}
        </Button>
        <Button>Search</Button>
      </div>
      <div className="filters">
        {Object.entries(fields).map(([k, label]) => (
          <label key={k} hidden={advanced.includes(k) && !more}>
            <span className="sr-only">{label}</span>
            {k === 'above' ? (
              <input name="above" type="number" min="0" max="1000000000000000" placeholder={label} defaultValue={p.get(k) || ''} />
            ) : k === 'buyer' || k === 'vendor' ? (
              <input placeholder={label + ' name'} name={k} defaultValue={p.get(k) || ''} />
            ) : (
              <select name={k} defaultValue={p.get(k) || ''}>
                <option value="">
                  {
                    {
                      state: 'All states',
                      fiscal_year: 'All financial years',
                      category: 'All categories',
                      flag: 'All indicators',
                      source: 'All sources',
                    }[k]
                  }
                </option>
                {k === 'flag' ? (
                  <>
                    <option value="any">{flagLabels.any}</option>
                    {f.rules.map((x: string, i: number) => (
                      <option key={x} value={i}>
                        {x}
                      </option>
                    ))}
                    <option value="none">{flagLabels.none}</option>
                    <option value="missing">{flagLabels.missing}</option>
                  </>
                ) : (
                  (k === 'fiscal_year' ? [...f[k]].reverse() : f[k]).map((x: string) => (
                    <option key={x} value={x}>
                      {pretty(x)}
                    </option>
                  ))
                )}
              </select>
            )}
          </label>
        ))}
        <button type="reset" className="textButton resetLink">
          Undo edits
        </button>
      </div>
      {!!applied.length && (
        <div className="chips">
          <Internal className="textButton" href="?view=tenders">
            Clear all
          </Internal>
          {applied.map((k) => (
            <Internal
              className="chip"
              key={k}
              href={href(p, 1, { [k]: '', page: '' })}
              aria-label={'Remove ' + (fields[k] || 'search') + ' ' + display(k)}
            >
              {fields[k] || 'Search'} · {display(k)} <X />
            </Internal>
          ))}
        </div>
      )}
    </form>
  )
}

export function Explorer({ d, p, f }: { d: Row; p: URLSearchParams; f: Row }) {
  const router = useRouter(),
    page = Number(p.get('page') || 1),
    pages = Math.max(1, Math.ceil(d.total / 12))
  const go = (n: number) => href(p, 1, { page: n })
  const exportParams = new URLSearchParams()
  for (const key of [
    'q',
    'state',
    'fiscal_year',
    'category',
    'flag',
    'source',
    'buyer',
    'vendor',
    'above',
    'sort',
    'days',
    'share',
    'mapped',
  ]) {
    const value = p.get(key)
    if (value) exportParams.set(key, value)
  }
  const exportQuery = exportParams.toString()
  const exportHref = '/api/tenders/export' + (exportQuery ? '?' + exportQuery : '')
  return (
    <>
      <Filters p={p} f={f} />
      <section className="results">
        <div className="row tableHead">
          <div>
            <h2 aria-live="polite">
              {num(d.total)} {d.total === 1 ? 'tender' : 'tenders'}
            </h2>
            <p>Concentration flags apply to the buyer’s financial year.</p>
          </div>
          <div className="inlineControls">
            <label className="sort">
              <ArrowDownWideNarrow />
              <select
                aria-label="Sort by"
                value={p.get('sort') || 'flags'}
                onChange={(e) => router.push(href(p, 1, { sort: e.target.value, page: '' }), { scroll: false })}
              >
                <option value="flags">Most flags</option>
                <option value="latest">Latest</option>
                <option value="value">Highest award</option>
                <option value="bids">Most bidders</option>
              </select>
            </label>
            <a className="textButton" href={exportHref} download title="Download all matching tenders as CSV">
              <Download /> Export CSV
            </a>
          </div>
        </div>
        {d.items.length ? (
          <Results rows={d.items} p={p} />
        ) : (
          <div className="empty">
            <SearchX />
            <h2>No tenders on this page</h2>
            <p>Try a broader search or remove a filter.</p>
            <Internal href="?view=tenders">Clear filters</Internal>
          </div>
        )}
        {pages > 1 && (
          <div className="pagination row">
            <div>
              {page > 1 && (
                <>
                  <Internal href={go(1)} aria-label="First page">
                    <ChevronsLeft />
                  </Internal>
                  <Internal href={go(page - 1)}>
                    <ArrowLeft /> Previous
                  </Internal>
                </>
              )}
            </div>
            <span>
              Page {num(page)} of {num(pages)}
            </span>
            <div>
              {page < pages && (
                <>
                  <Internal href={go(page + 1)}>
                    Next <ArrowRight />
                  </Internal>
                  <Internal href={go(pages)} aria-label="Last page">
                    <ChevronsRight />
                  </Internal>
                </>
              )}
            </div>
          </div>
        )}
      </section>
    </>
  )
}
