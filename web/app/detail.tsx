import { useState } from 'react'
import {
  ArrowLeft,
  ArrowUpRight,
  ExternalLink,
  Flag,
  Check,
  Copy,
  Link,
  BookOpen,
  Info,
  MapPin,
  CalendarDays,
} from 'lucide-react'
import { Internal, Row, num, flagSummary, date, rate, href, Disclaimer } from './shared'
import { TenderEvidence } from './case-file'
import { Exports } from './exports'
import { Glossary } from './workspace'
const statuses: Record<string, string> = {
  triggered: 'Triggered',
  not_triggered: 'Not triggered',
  not_enough_data: 'Not enough data to check',
}

function Evidence({ ev, keys }: { ev: Row; keys?: string[] }) {
  return (
    <>
      {keys?.length !== 0 && (
        <div className="scroll evidenceTable stackRows">
          <table>
            <thead>
              <tr>
                <th>Source field</th>
                <th>Raw</th>
                <th>Normalised</th>
              </tr>
            </thead>
            <tbody>
              {ev.fields
                .filter((x: Row) => !keys || keys.includes(x.key))
                .map((x: Row) => (
                  <tr key={x.key}>
                    <td>
                      {x.path}
                      <small>{x.source}</small>
                    </td>
                    <td data-label="Raw">{String(x.raw ?? '—')}</td>
                    <td data-label="Normalised">{String(x.clean ?? '—')}</td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      )}
      {ev.files.map((x: Row) => (
        <p className="origin" key={x.source + x.file}>
          <a href={x.page} target="_blank" rel="noreferrer">
            {x.source} <ExternalLink />
          </a>{' '}
          · {x.file}
          {x.line ? ' · row ' + x.line : ''}
          <small>{x.origin}</small>
        </p>
      ))}
    </>
  )
}

function Receipts({ d, p }: { d: Row; p: URLSearchParams }) {
  const focus = p.has('pair') ? 4 : (d.flags[0] ?? 0)
  return (
    <section className="receipts" id="receipts">
      <div className="row">
        <h2>Flag receipts</h2>
        <span>
          {d.tested} of {d.receipts.length} checks evaluated
        </span>
      </div>
      <p className="warning">
        <Info />
        <Disclaimer />
      </p>
      {d.receipts.map((x: Row, i: number) => (
        <details key={i} open={i === focus}>
          <summary>
            <span className="ruleIndex">{String(i + 1).padStart(2, '0')}</span>
            {x.name} <span className={'badge ' + x.status}>{statuses[x.status]}</span>
          </summary>
          <div className="receiptBody">
            <p>{x.explanation}</p>
            <dl className="calculation">
              {[
                ['Formula', x.formula],
                ['Threshold', x.threshold],
                ['Calculation', x.calculation],
                ['Result', [x.reason, x.tier].filter(Boolean).join(' · ')],
              ].map(([key, val]) => (
                <div key={key}>
                  <dt>{key}</dt>
                  <dd>{val || 'Unavailable'}</dd>
                </div>
              ))}
            </dl>
            <p>
              {d.state} · {num(x.rate.hit)} of {num(x.rate.tested)} evaluated{' '}
              {i === 2 ? 'buyer-years' : 'tenders'} triggered ({rate(x.rate)}).
            </p>
            {i === 1 && (
              <p>
                Stage · {d.stage || 'Unknown'}. {d.assumption}{' '}
                {d.assumption && p.get('mapped') === 'false' && 'The mapping is currently disabled.'}
              </p>
            )}
            {i === 2 && (
              <>
                <p>
                  {d.buyer} · FY {d.fiscal_year} · April to March
                </p>
                {x.members.length > 0 && (
                  <details>
                    <summary>Inspect {x.members.length} contributing awards</summary>
                    {x.members.map((a: Row, j: number) => (
                      <p key={j}>
                        <Internal href={href(p, 3, { id: a.id })}>{a.ref}</Internal> · {a.vendor} · ₹
                        {num(a.amount)} · {a.path}
                      </p>
                    ))}
                  </details>
                )}
              </>
            )}
            {x.statuses?.map((b: Row, j: number) => (
              <p key={j}>
                Bid {b.bid_number} ·{' '}
                {b.vendor_id && (
                  <Internal href={'?view=network&q=' + encodeURIComponent(b.vendor_id)}>
                    {b.vendor} ({b.vendor_id})
                  </Internal>
                )}{' '}
                · {b.status} {b.is_winner ? ' · Winner' : ''}
              </p>
            ))}

            <Evidence ev={d.evidence} keys={x.fields} />
          </div>
        </details>
      ))}
    </section>
  )
}

function CopyReference({ value }: { value: string }) {
  const [message, setMessage] = useState('')
  return (
    <button
      className="refCopy"
      aria-label={'Copy ' + value}
      onClick={async () => {
        try {
          await navigator.clipboard.writeText(value)
          setMessage('Copied')
        } catch {
          setMessage('Select the ID to copy')
        }
        setTimeout(() => setMessage(''), 2500)
      }}
    >
      {value} {message ? <span role="status">{message}</span> : <Copy />}
    </button>
  )
}

function CopyLink() {
  const [message, setMessage] = useState('')
  return (
    <button
      className="refCopy"
      aria-label="Copy link to this tender"
      onClick={async () => {
        try {
          await navigator.clipboard.writeText(window.location.href)
          setMessage('Copied')
        } catch {
          setMessage('Copy the address bar URL')
        }
        setTimeout(() => setMessage(''), 2500)
      }}
    >
      Copy link {message ? <span role="status">{message}</span> : <Link />}
    </button>
  )
}

export function Detail({ d, p }: { d: Row; p: URLSearchParams }) {
  return (
    <>
      <section className="record">
        <div className="row">
          <Internal className="textButton" href={href(p, 1)}>
            <ArrowLeft /> Back to explorer
          </Internal>
          <span className={d.flags.length ? 'badge triggered' : 'noFlag'}>
            {!!d.flags.length && <Flag />}
            {flagSummary(d)}
          </span>
        </div>
        <div className="recordMeta">
          <span>
            <MapPin />
            {d.state}
          </span>
          {d.fiscal_year && (
            <span>
              <CalendarDays />
              FY {d.fiscal_year}
            </span>
          )}
          <CopyReference value={d.tender_ref} />
          <CopyLink />
        </div>
        <h2 className="title">{d.title || d.tender_ref}</h2>
        <p className="summary">
          <strong>{d.buyer || 'The buyer'}</strong>{' '}
          {d.bid_start ? 'opened bidding on ' + date(d.bid_start) : 'has no recorded submission start'}.{' '}
          {d.bidders != null && d.bidders_basis !== 'not_final' && d.bidders > 0
            ? 'The record lists ' + num(d.bidders) + (d.bidders === 1 ? ' bidder.' : ' bidders.')
            : 'A final bidder count is unavailable.'}{' '}
          {d.inr ? (
            <>
              Recorded INR awards total <strong>₹{num(d.inr)}</strong>.
            </>
          ) : (
            'No identifiable INR award total.'
          )}{' '}
          {d.vendor && <>The supplier was {d.vendor}.</>}
        </p>
        <div className="recordLinks">
          {d.buyer && (
            <Internal href={'?view=entities&kind=buyer&key=' + encodeURIComponent(d.buyer) + '#profile'}>
              Buyer history <ArrowUpRight />
            </Internal>
          )}
          {d.winner_id && (
            <Internal href={'?view=entities&kind=vendor&key=' + encodeURIComponent(d.winner_id) + '#profile'}>
              Vendor history <ArrowUpRight />
            </Internal>
          )}
          <Internal
            href={
              '?view=prices&state=' + encodeURIComponent(d.state) + '&q=' + encodeURIComponent(d.tender_ref)
            }
          >
            Compare award <ArrowUpRight />
          </Internal>
        </div>
        <ol className="timeline" aria-label="Tender timeline">
          {d.timeline.map(([label, x]: string[]) => (
            <li key={label} className={x ? 'known' : ''}>
              <span>{x && <Check />}</span>
              <strong>{label}</strong>
              <small>{date(x)}</small>
            </li>
          ))}
        </ol>
        <div className="recordLinks jumps">
          <a href="#receipts">Flag receipts</a>
          <a href="#evidence">Source evidence</a>
          <a href="#exports">Evidence & RTI</a>
          <a href="#glossary">
            <BookOpen /> Glossary
          </a>
        </div>
      </section>
      <Receipts d={d} p={p} />
      <section id="evidence">
        <h2>Source evidence</h2>
        {d.ocid && (
          <div className="recordMeta">
            OCID <CopyReference value={d.ocid} />
          </div>
        )}
        <p>Selected public fields and changes. Personal details are withheld.</p>
        {d.evidence.edits.map((x: Row, i: number) => (
          <p key={i}>
            <strong>{x.field}</strong> · {x.raw ?? 'Blank'} → {x.clean ?? 'Excluded'} · {x.reason} ({x.source}
            )
          </p>
        ))}
        <Evidence ev={d.evidence} />
      </section>
      <TenderEvidence d={d} p={p} />
      <Exports id={d.id} p={p} />
      <section id="glossary">
        <h2>Procurement glossary</h2>
        <Glossary />
      </section>
    </>
  )
}
