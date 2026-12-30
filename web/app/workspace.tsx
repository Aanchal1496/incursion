import { useEffect, useRef, useState, type ReactNode } from 'react'
import { useRouter } from 'next/navigation'
import {
  LayoutDashboard,
  Landmark,
  Files,
  ChartNoAxesCombined,
  Building2,
  Network,
  GitCompareArrows,
  Database,
  BookOpen,
  PanelLeft,
  Menu,
  X,
  Search,
  SlidersHorizontal,
  ChevronRight,
  ArrowRight,
  RotateCcw,
  ShieldCheck,
  CircleHelp,
  ArrowUpRight,
} from 'lucide-react'
import { Button } from '../components/ui/button'
import { Navigation } from './navigation'
import { paths, titles, Internal, Row, Disclaimer, useQueryForm, settings } from './shared'

const icons = [
  LayoutDashboard,
  Files,
  Database,
  null,
  ChartNoAxesCombined,
  Building2,
  GitCompareArrows,
  Network,
  Files,
]
const captions = [
  'Public tenders from Assam and Himachal Pradesh',
  'Search by item, organisation, tender reference or OCID.',
  'Inspect public sources, missing fields and repairs.',
  '',
  'Compare recorded awards with estimates and review GeM unit prices.',
  'Explore award histories and buyer spending by financial year.',
  'See how similar organisation names were matched.',
  'Find suppliers that repeatedly bid on the same tenders in Assam.',
]
const groups = [
  { name: 'Workspace', items: [0, 1, 8] },
  { name: 'Analysis', items: [4, 5, 7] },
  { name: 'Data', items: [2, 6] },
]

function Sidebar({ v, close, guide }: { v: number; close?: () => void; guide: () => void }) {
  return (
    <>
      <div className="brandRow">
        <Internal className="brand" href="?view=overview">
          <span>
            <Landmark />
          </span>
          Paardarshi
        </Internal>
        {close && (
          <button aria-label="Close navigation" onClick={close}>
            <X />
          </button>
        )}
      </div>
      <nav aria-label="Main">
        {groups.map((group) => (
          <div key={group.name}>
            <h2>{group.name}</h2>
            {group.items.map((i) => {
              const Icon = icons[i],
                active = v === i || (i === 1 && v === 3)
              return (
                <Internal
                  key={i}
                  href={'?view=' + paths[i]}
                  aria-current={active ? 'page' : undefined}
                  onClick={close}
                >
                  <Icon />
                  {i === 0 ? 'Overview' : titles[i]}
                </Internal>
              )
            })}
          </div>
        ))}
      </nav>
      <footer>
        <button onClick={guide}>
          <BookOpen /> Explorer guide <ArrowUpRight />
        </button>
        <div className="ethics">
          <ShieldCheck />
          <span>
            <Disclaimer />
          </span>
        </div>
      </footer>
    </>
  )
}

export function Modal({
  title,
  close,
  children,
  drawer = false,
}: {
  title: string
  close: () => void
  children: ReactNode
  drawer?: boolean
}) {
  const dialog = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const el = dialog.current
    el.showModal()
    return () => el.close()
  }, [])
  return (
    <dialog
      ref={dialog}
      className={drawer ? 'rail drawer' : ''}
      aria-label={title}
      onCancel={close}
      onClick={(e) => {
        if (e.target === e.currentTarget) close()
      }}
    >
      <div className="dialogBody">
        {!drawer && (
          <div className="row dialogHead">
            <h2>{title}</h2>
            <button className="iconButton" aria-label="Close" onClick={close}>
              <X />
            </button>
          </div>
        )}
        {children}
      </div>
    </dialog>
  )
}

export function Glossary() {
  return (
    <dl className="glossary">
      {[
        ['L1', 'The lowest eligible offer after evaluation.'],
        ['BOQ', 'A bill of quantities lists the work or items and how much is required.'],
        ['Corrigendum', 'A published correction or change to the tender terms.'],
        ['Reverse auction', 'Suppliers compete by lowering their offers.'],
      ].map(([term, meaning]) => (
        <div key={term}>
          <dt>{term}</dt>
          <dd>{meaning}</dd>
        </div>
      ))}
    </dl>
  )
}

function Rules({ p, f, close }: { p: URLSearchParams; f: Row; close: () => void }) {
  const router = useRouter()
  function apply(values?: FormData) {
    const q = new URLSearchParams(p)
    q.delete('page')
    settings.forEach((name, i) => {
      const value = values?.get(name)
      if (value && String(value) !== String([f.days, f.share, true][i])) q.set(name, String(value))
      else q.delete(name)
    })
    router.push('?' + (q.toString() || 'view=overview'), { scroll: false })
    close()
  }
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault()
        apply(new FormData(e.currentTarget))
      }}
    >
      <p>
        Adjust the checks for this investigation. The URL saves your choices so you can share the same
        results.
      </p>
      <div className="ruleGrid">
        <label>
          Shorter than (days)
          <input name="days" type="number" required min="1" max="90" defaultValue={p.get('days') || f.days} />
        </label>
        <label>
          Vendor share above (%)
          <input
            name="share"
            type="number"
            required
            min="1"
            max="100"
            defaultValue={p.get('share') || f.share}
          />
        </label>
      </div>
      <label>
        Himachal Pradesh “limited” tenders
        <select name="mapped" defaultValue={p.get('mapped') || 'true'}>
          <option value="true">Treat as open bidding</option>
          <option value="false">Keep as limited bidding</option>
        </select>
      </label>
      <p>
        This assumption affects which tenders qualify for the single-bid check. Each tender shows its own
        calculation.
      </p>
      <div className="row">
        <button className="textButton" type="button" onClick={() => apply()}>
          <RotateCcw />
          Reset defaults
        </button>
        <Button>Recalculate</Button>
      </div>
    </form>
  )
}

const SIDEBAR_KEY = 'paardarshi.sidebar'

function storedCompact() {
  try {
    return localStorage.getItem(SIDEBAR_KEY) !== 'expanded'
  } catch {
    return true
  }
}

type WorkspaceProps = { v: number; p: URLSearchParams; f?: Row; children: ReactNode }
export function Workspace({ v, p, f, children }: WorkspaceProps) {
  const [modal, setModal] = useState(''),
    [compact, setCompact] = useState(storedCompact)
  useEffect(() => {
    try {
      localStorage.setItem(SIDEBAR_KEY, compact ? 'compact' : 'expanded')
    } catch {}
  }, [compact])
  const close = () => setModal(''),
    guide = () => setModal('guide')
  const search = useRef<HTMLInputElement>(null),
    submit = useQueryForm()
  const changed = settings.some((k) => p.has(k))
  const label = v === 0 ? 'Overview' : titles[v]
  const section = groups.find((g) => g.items.includes(v))?.name || 'Tender explorer'
  useEffect(() => {
    function shortcut(e: KeyboardEvent) {
      if (
        e.key === '/' &&
        !e.metaKey &&
        !e.ctrlKey &&
        !e.altKey &&
        !modal &&
        !(e.target as HTMLElement)?.closest('input,textarea,select,[contenteditable]')
      ) {
        e.preventDefault()
        const target = search.current || document.querySelector<HTMLInputElement>('input[name=q]')
        target?.focus()
        target?.select()
      }
    }
    document.addEventListener('keydown', shortcut)
    return () => document.removeEventListener('keydown', shortcut)
  }, [modal])
  useEffect(() => {
    close()
    document.title = label + ' · Paardarshi'
    document.getElementById('main')?.focus({ preventScroll: true })
    window.scrollTo(0, 0)
  }, [p, label])
  return (
    <div className={'appShell' + (compact ? ' compact' : '')}>
      <a className="skip" href="#main">
        Skip to content
      </a>
      {compact ? (
        <Navigation view={v} params={p} guide={guide} />
      ) : (
        <aside className="rail">
          <Sidebar v={v} guide={guide} />
        </aside>
      )}
      <div className="content">
        <div className="topbar">
          <button
            className="iconButton desktopToggle"
            onClick={() => setCompact(!compact)}
            aria-label={compact ? 'Expand sidebar' : 'Collapse sidebar'}
            aria-expanded={!compact}
            title={compact ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            <PanelLeft />
          </button>
          <button
            className="iconButton mobileToggle"
            onClick={() => setModal('menu')}
            aria-label="Open navigation"
          >
            <Menu />
          </button>
          <div className="crumbs">
            {v === 3 ? <Internal href="?view=tenders">{section}</Internal> : section}
            <ChevronRight />
            <b>{label}</b>
          </div>
          <Internal href="?view=overview" className="mobileBrand">
            <Landmark />
            Paardarshi
          </Internal>
          {v !== 1 ? (
            <form className="globalSearch field" role="search" onSubmit={submit} key={p.toString()}>
              <input type="hidden" name="view" value="tenders" />
              <button type="submit" aria-label="Run search">
                <Search />
              </button>
              <input
                ref={search}
                type="search"
                aria-label="Search all tenders"
                aria-keyshortcuts="/"
                name="q"
                defaultValue={p.get('q') || ''}
                maxLength={200}
                placeholder="Search tenders, buyers, vendors…"
              />
              <kbd>/</kbd>
            </form>
          ) : (
            <Internal href="?view=data-quality" className="sourceLink">
              <Database /> Data sources
            </Internal>
          )}
          <Internal className="iconButton mobileFind" aria-label="Find tenders" href="?view=tenders">
            <Search />
          </Internal>
          <button
            className="iconButton help"
            onClick={guide}
            aria-label="Explorer guide"
            title="Explorer guide"
          >
            <CircleHelp />
          </button>
        </div>
        <main id="main" tabIndex={-1}>
          <header>
            <div>
              <h1>{titles[v]}</h1>
              {captions[v] && <p>{captions[v]}</p>}
            </div>
            <div className="actions">
              {v < 4 && (
                <Button variant="outline" disabled={!f} onClick={() => setModal('rules')}>
                  <SlidersHorizontal />
                  {changed ? 'Custom rules' : 'Screening rules'}
                  {changed && <i className="changed" />}
                </Button>
              )}
              {v === 0 && (
                <Button asChild>
                  <Internal href="?view=tenders">
                    Explore tenders <ArrowRight />
                  </Internal>
                </Button>
              )}
              {v === 3 && (
                <a className="btn btn-primary" href="#exports">
                  Export evidence <ArrowRight />
                </a>
              )}
              {v === 4 && (
                <a className="btn btn-outline" href="#gem">
                  GeM unit prices <ArrowRight />
                </a>
              )}
            </div>
          </header>
          {children}
          <div className="endnote">
            <ShieldCheck />
            <Disclaimer />
          </div>
        </main>
      </div>
      {modal === 'menu' && (
        <Modal title="Navigation" close={close} drawer>
          <Sidebar v={v} guide={guide} close={close} />
        </Modal>
      )}
      {modal === 'rules' && f && (
        <Modal title="Screening rules" close={close}>
          <Rules p={p} f={f} close={close} />
        </Modal>
      )}
      {modal === 'guide' && (
        <Modal title="Explorer guide" close={close}>
          <p>
            Paardarshi brings public procurement snapshots from Assam and Himachal Pradesh together. The
            records cover different periods and may be incomplete.
          </p>
          <ol className="guide">
            <li>
              Search for a tender, buyer or supplier. Press <kbd>/</kbd> to focus search.
            </li>
            <li>Open a tender to inspect its timeline, screening rules and original fields.</li>
            <li>Download an evidence brief or edit a Right to Information request locally.</li>
          </ol>
          <h3>Procurement glossary</h3>
          <Glossary />
          <p>
            <Disclaimer /> Missing data can prevent checks.
          </p>
          <Internal className="textButton" href="?view=data-quality" onClick={close}>
            Sources and coverage <ArrowRight />
          </Internal>
        </Modal>
      )}
    </div>
  )
}
