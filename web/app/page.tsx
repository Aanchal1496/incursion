'use client'
import { Suspense, useState, useEffect, useMemo } from 'react'
import { useSearchParams } from 'next/navigation'
import { AlertCircle } from 'lucide-react'
import { Button } from '../components/ui/button'
import { CaseFile } from './case-file'
import { Ask } from './ask'
import { OrderHistory } from './order-history'
import { Benchmark } from './benchmark'
import { CoBids } from './network'
import { Breadth } from './breadth'
import { Detail } from './detail'
import { Quality } from './quality'
import { Overview } from './overview'
import { Explorer } from './explorer'
import { Workspace } from './workspace'
import { Internal, paths, Row } from './shared'

function Loading() {
  return (
    <div role="status" className="loading">
      <span className="sr-only">Loading procurement records…</span>
      <div className="metrics">
        {[1, 2, 3, 4].map((i) => (
          <div key={i} className="skeleton" />
        ))}
      </div>
      <div className="skeleton" />
    </div>
  )
}

async function get(path: string, signal: AbortSignal) {
  const res = await fetch('/api/' + path, { signal })
  if (!res.ok) throw new Error(String(res.status))
  return res.json()
}
function View({ query }: { query: string }) {
  const p = useMemo(() => new URLSearchParams(query), [query])
  const v = Math.max(0, paths.indexOf(p.get('view') || 'overview'))
  const [result, setResult] = useState<{ query: string; d: Row; f: Row }>()
  const [failure, setFailure] = useState<{ query: string; message: string }>()
  const [attempt, setAttempt] = useState(0)
  const d = result?.query === query ? result.d : undefined
  const error = failure?.query === query ? failure.message : null

  useEffect(() => {
    const q = new URLSearchParams(p)
    if (!q.get('sort')) q.delete('sort')
    const controller = new AbortController()
    const { signal } = controller
    const path = (v === 3 ? 'tenders/' + encodeURIComponent(p.get('id') || 'unknown') : paths[v]) + '?' + q
    let timer: number | undefined
    async function load(retry = 0) {
      try {
        const [f, data] = await Promise.all([get('filters', signal), v === 8 ? Promise.resolve({}) : get(path, signal)])
        if (!signal.aborted) setResult({ query, d: data, f })
      } catch (e) {
        if (signal.aborted) return
        const code = e instanceof Error ? e.message : ''
        if (code === '404' || code === '422')
          setFailure({
            query,
            message: code === '404' ? 'Tender not found' : 'Check the filter values in this link',
          })
        else if (retry < 4) timer = window.setTimeout(() => load(retry + 1), 1500 * (retry + 1))
        else setFailure({ query, message: 'Could not load procurement records' })
      }
    }
    setFailure(undefined)
    load()
    return () => {
      controller.abort()
      window.clearTimeout(timer)
    }
  }, [query, p, v, attempt])

  useEffect(() => {
    if (d && location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView()
  }, [d])
  const f = result?.f
  return (
    <Workspace v={v} p={p} f={f}>
      {error ? (
        <section className="empty" role="alert">
          <AlertCircle />
          <h2>{error}</h2>
          <p>Check the URL and confirm the data service is running.</p>
          <div className="actions">
            <Button
              onClick={() => {
                setFailure(undefined)
                setAttempt(attempt + 1)
              }}
            >
              Retry
            </Button>
            <Internal href="?view=overview">Return to overview</Internal>
          </div>
        </section>
      ) : !d ? (
        <Loading />
      ) : (
        <div className="bodyStack" key={query}>
          {(v === 0 || v === 1) && <Ask />}
          {v === 4 && <><OrderHistory/><Benchmark /></>}
          {v === 8 ? <CaseFile /> : v === 7 ? (
            <CoBids p={p} years={f.fiscal_year} data={{ links: d.links, total: d.total }} />
          ) : v >= 4 ? (
            <Breadth view={paths[v]} d={d} p={p} f={f} />
          ) : v === 0 ? (
            <Overview d={d} p={p} f={f} />
          ) : v === 2 ? (
            <Quality d={d} p={p} f={f} />
          ) : v === 3 ? (
            <Detail d={d} p={p} />
          ) : (
            <Explorer d={d} p={p} f={f} />
          )}
        </div>
      )}
    </Workspace>
  )
}
function App() {
  const params = useSearchParams()
  return <View query={params.toString()} />
}
export default function Home() {
  return (
    <Suspense fallback={<Loading />}>
      <App />
    </Suspense>
  )
}
