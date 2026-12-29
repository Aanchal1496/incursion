import { useState } from 'react'
import dynamic from 'next/dynamic'
import {
  ArrowRight,
  ArrowUpRight,
  FileText,
  IndianRupee,
  Users,
  Flag,
  ChartSpline,
  Table2,
  Info,
  ChevronDown,
} from 'lucide-react'
import { Internal, Row, num, money, rate, href } from './shared'
import { Results } from './explorer'
const Chart = dynamic(() => import('./chart'), {
  ssr: false,
  loading: () => <div className="annualChart skeleton" />,
})

function Trends({ d }: { d: Row }) {
  const [limit, change] = useState(8),
    [table, show] = useState(false)
  const years = Object.keys(d.years).sort().slice(-limit)
  return (
    <section className="trend">
      <div className="row">
        <h2>Tender activity</h2>
        <div className="inlineControls">
          <div className="miniSelect">
            <select
              aria-label="Financial years to plot"
              value={limit}
              onChange={(e) => change(Number(e.target.value))}
            >
              <option value="8">Last 8 FYs</option>
              <option value="5">Last 5 FYs</option>
              <option value="0">All years</option>
            </select>
            <ChevronDown />
          </div>
          <button
            className="iconButton"
            onClick={() => show(!table)}
            title={table ? 'View chart' : 'View data table'}
            aria-label={table ? 'View chart' : 'View data table'}
          >
            {table ? <ChartSpline /> : <Table2 />}
          </button>
        </div>
      </div>
      {!table ? (
        <>
          <div className="legend">
            <span>Total tenders</span>
            <span>Flagged tenders</span>
          </div>
          <Chart
            years={years}
            totals={years.map((y) => d.years[y])}
            flagged={years.map((y) => d.flagged_years[y] || 0)}
          />
        </>
      ) : (
        <div className="yearTable scroll">
          <table>
            <thead>
              <tr>
                <th>Financial year</th>
                <th>Total tenders</th>
                <th>Flagged</th>
              </tr>
            </thead>
            <tbody>
              {years.map((y) => (
                <tr key={y}>
                  <td>{y}</td>
                  <td>
                    <Internal href={'?view=tenders&fiscal_year=' + y}>{num(d.years[y])}</Internal>
                  </td>
                  <td>
                    <Internal href={'?view=tenders&flag=any&fiscal_year=' + y}>
                      {num(d.flagged_years[y] || 0)}
                    </Internal>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <small>April to March. Only years with recorded tenders are listed.</small>
        </div>
      )}
    </section>
  )
}

function Indicators({ d, f }: { d: Row; f: Row }) {
  const states = Object.keys(d.rates).sort()
  const [state, setState] = useState(states[0])
  const rows = d.rates[state]
    .map((r: Row, i: number) => ({ ...r, i, percent: r.tested ? r.hit / r.tested : -1 }))
    .sort((a: Row, b: Row) => b.percent - a.percent)
  const labels = [
    'Short bidding window',
    'Single bid',
    'Vendor concentration',
    'Above estimate fence',
    'Other bids rejected',
    'Corrigendum churn',
  ]
  return (
    <section className="indicators">
      <div className="row">
        <h2>Risk indicators</h2>
        <div className="miniSelect">
          <select
            aria-label="Indicator state"
            value={state}
            onChange={(event) => setState(event.target.value)}
          >
            {states.map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
          <ChevronDown />
        </div>
      </div>
      <p>Share of evaluated records that triggered each check</p>
      <div className="bars">
        {rows.map((r: Row) => {
          const i = r.i,
            hint =
              f.rules[i] +
              ' · ' +
              num(r.hit) +
              ' of ' +
              num(r.tested) +
              ' ' +
              (i === 2 ? 'buyer-years' : 'tenders') +
              ' · ' +
              num(r.missing) +
              ' unchecked'
          const content = (
            <>
              <span>{labels[i]}</span>
              <span className="track">
                <i style={{ width: Math.max(0, 100 * r.percent) + '%' }} />
              </span>
              <b>{rate(r)}</b>
              <span className="hint">{hint}</span>
            </>
          )
          return r.tested ? (
            <Internal
              className="indicator"
              key={i}
              href={'?view=tenders&flag=' + i + '&state=' + encodeURIComponent(state)}
              aria-label={hint + ' · ' + rate(r) + ' · View related tenders'}
            >
              {content}
            </Internal>
          ) : (
            <div className="indicator" key={i} tabIndex={0}>
              {content}
            </div>
          )
        })}
      </div>
      <Internal className="coverageLink" href="?view=data-quality#coverage">
        <Info />
        Concentration counts buyer-years <ArrowUpRight />
      </Internal>
    </section>
  )
}

export function Overview({ d, f, p }: { d: Row; f: Row; p: URLSearchParams }) {
  const metrics = [
    ['Total tenders', num(d.total), num(d.buyers) + ' buyers', FileText, 'tenders'],
    [
      'Award value',
      money(d.amount),
      num(d.recorded) + ' tenders with awards',
      IndianRupee,
      'tenders&sort=value',
    ],
    ['Vendors', num(d.vendors), 'In the vendor registry', Users, 'entities'],
    [
      'Flagged tenders',
      num(d.flagged),
      ((100 * d.flagged) / d.total).toFixed(1) + '% of all tenders',
      Flag,
      'tenders&flag=any',
    ],
  ] as const
  return (
    <>
      <div className="metrics">
        {metrics.map(([title, value, context, Icon, url], i) => (
          <Internal
            key={title}
            href={'?view=' + url}
            className="metric"
            title={
              i === 1
                ? 'Recorded INR awards · ₹' + num(d.amount)
                : i === 2
                  ? 'View vendors with recorded awards'
                  : undefined
            }
          >
            <div>
              <span className="tile">
                <Icon />
              </span>
              {title}
              <ArrowUpRight className="metricArrow" />
            </div>
            <strong>{value}</strong>
            <small>{context}</small>
          </Internal>
        ))}
      </div>
      <div className="charts">
        <Trends d={d} />
        <Indicators d={d} f={f} />
      </div>
      <section className="results">
        <div className="row tableHead">
          <div>
            <h2>Tenders to review</h2>
            <p>Most flags first, then newest publication</p>
          </div>
          <Internal className="textButton" href={href(p, 1, { flag: 'any' })}>
            View all flagged <ArrowRight />
          </Internal>
        </div>
        <Results rows={d.recent} p={p} />
      </section>
    </>
  )
}
