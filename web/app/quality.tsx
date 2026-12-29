import { Internal, Row, num, date, rate, href } from './shared'
function Rates({ d, f }: { d: Row; f: Row }) {
  return (
    <section id="coverage">
      <h2>Indicator coverage</h2>
      <p>Concentration counts buyer-years. Other checks count tenders.</p>
      {Object.keys(d.rates)
        .sort()
        .map((s) => (
          <div key={s} className="mt-4">
            <h3>{s}</h3>
            <div className="scroll">
              <table>
                <thead>
                  <tr>
                    {['Indicator', 'Flags', 'Evaluated', 'Unchecked', 'Rate'].map((name) => (
                      <th key={name}>{name}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {d.rates[s].map((r: Row, i: number) => (
                    <tr key={i}>
                      <td>
                        {r.tested ? (
                          <Internal href={'?view=tenders&state=' + encodeURIComponent(s) + '&flag=' + i}>
                            {f.rules[i]}
                          </Internal>
                        ) : (
                          f.rules[i]
                        )}
                      </td>
                      <td>{num(r.hit)}</td>
                      <td>{num(r.tested)}</td>
                      <td>{num(r.missing)}</td>
                      <td>
                        <b>{rate(r)}</b>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        ))}
    </section>
  )
}

export function Quality({ d, p, f }: { d: Row; p: URLSearchParams; f: Row }) {
  return (
    <>
      <section>
        <h2>Public sources</h2>
        <p>
          Downloaded snapshots joined by tender reference. Counts below are linked source records, which can
          overlap. Unit prices and final payment data are unavailable.
        </p>
        {d.sources.map((x: Row) => (
          <details key={x.key}>
            <summary>
              {x.title} · {num(d.records[x.key])}
            </summary>
            <p>
              {x.origin} · {x.licence}
            </p>
            <a target="_blank" rel="noreferrer" href={x.page}>
              {x.page}
            </a>
            <small>
              Downloaded {date(x.downloaded_at)} · SHA256 {x.sha256}
            </small>
          </details>
        ))}
      </section>
      <div className="pair coverage">
        <Rates d={d} f={f} />
        <section>
          <h2>Repair log</h2>
          <p>Changes by rule, including rejected values.</p>
          {Object.entries(d.rules).map(([k, n]) => (
            <div className="row" key={k}>
              <span>{k.replaceAll('_', ' ')}</span>
              <strong>{num(Number(n))}</strong>
            </div>
          ))}
        </section>
      </div>
      <section>
        <h2>How we resolved discrepancies</h2>
        {d.example && (
          <p>
            Assam processed CSV · {d.example[1]} bidders → {d.example[2]} after counting distinct bids in the
            original file. <Internal href={href(p, 3, { id: d.example[0] })}>Inspect {d.example[0]}</Internal>
          </p>
        )}
        <p>{d.assumption}</p>
        <p>
          Organisation names are normalised and compared in context. {num(d.merged)} near matches merged ·{' '}
          {num(d.review)} await review. Similar names can still represent different suppliers.
        </p>
        {d.alias && (
          <p>
            {d.alias[1]} → {d.alias[0]} · similarity {d.alias[2]}/100
          </p>
        )}
      </section>
    </>
  )
}
