import { useEffect, useRef, useState, type KeyboardEvent, type PointerEvent } from 'react'
import {
  BookOpen,
  FolderSearch,
  Building2,
  ChartNoAxesCombined,
  Database,
  Files,
  FileClock,
  FileX2,
  Flag,
  GitCompareArrows,
  Landmark,
  LayoutDashboard,
  Network,
  Scale,
  Users,
  type LucideIcon,
} from 'lucide-react'
import { Internal, paths } from './shared'

type Destination = {
  label: string
  icon: LucideIcon
  url: string
}

type Section = {
  page: number
  label: string
  icon: LucideIcon
  links?: Destination[]
}

const sections: Section[] = [
  { page: 0, label: 'Overview', icon: LayoutDashboard },
  { page: 8, label: 'Case & PDFs', icon: FolderSearch },
  {
    page: 1,
    label: 'Tender explorer',
    icon: Files,
    links: [
      { label: 'All tenders', icon: Files, url: '?view=tenders' },
      { label: 'Flagged tenders', icon: Flag, url: '?view=tenders&flag=any' },
      { label: 'Incomplete checks', icon: FileClock, url: '?view=tenders&flag=missing' },
    ],
  },
  {
    page: 4,
    label: 'Price comparisons',
    icon: ChartNoAxesCombined,
    links: [
      { label: 'Award comparisons', icon: ChartNoAxesCombined, url: '?view=prices' },
      { label: 'Excluded records', icon: FileX2, url: '?view=prices&excluded=true' },
      { label: 'GeM unit prices', icon: Scale, url: '?view=prices#gem' },
    ],
  },
  {
    page: 5,
    label: 'Buyers & vendors',
    icon: Building2,
    links: [
      { label: 'Buyers', icon: Building2, url: '?view=entities&kind=buyer' },
      { label: 'Vendors', icon: Users, url: '?view=entities&kind=vendor' },
    ],
  },
  { page: 7, label: 'Co-bidding network', icon: Network },
  {
    page: 2,
    label: 'Data',
    icon: Database,
    links: [
      { label: 'Data quality', icon: Database, url: '?view=data-quality' },
      { label: 'Name review', icon: GitCompareArrows, url: '?view=review' },
    ],
  },
]

function currentPage(view: number, params: URLSearchParams) {
  if (view === 1) {
    const flag = params.get('flag')
    return '?view=tenders' + (flag === 'any' || flag === 'missing' ? '&flag=' + flag : '')
  }
  if (view === 4) return params.get('excluded') === 'true' ? '?view=prices&excluded=true' : '?view=prices'
  if (view === 5) return '?view=entities&kind=' + (params.get('kind') === 'buyer' ? 'buyer' : 'vendor')
  return '?view=' + paths[view]
}

type Flyout = { page: number; top: number; pinned: boolean }
type Props = { view: number; params: URLSearchParams; guide: () => void }

export function Navigation({ view, params, guide }: Props) {
  const [panel, setPanel] = useState<Flyout | null>(null)
  const root = useRef<HTMLElement>(null)
  const timer = useRef<number | undefined>(undefined)
  const active = view === 3 ? 1 : view === 6 ? 2 : view
  const current = currentPage(view, params)

  function cancelClose() {
    window.clearTimeout(timer.current)
  }
  function dismiss() {
    cancelClose()
    setPanel(null)
  }
  function reveal(page: number, target: HTMLElement, pinned = false) {
    cancelClose()
    const itemCount = sections.find((section) => section.page === page).links.length
    const maxTop = window.innerHeight - 12 - (50 + itemCount * 43)
    const top = Math.max(12, Math.min(target.getBoundingClientRect().top, maxTop))
    setPanel({ page, top, pinned })
  }
  function preview(e: PointerEvent<HTMLDivElement>, page: number) {
    if (e.pointerType !== 'mouse') return
    if (panel?.page === page) cancelClose()
    else reveal(page, e.currentTarget)
  }
  function leave() {
    cancelClose()
    timer.current = window.setTimeout(() => setPanel((p) => (p?.pinned ? p : null)), 140)
  }

  useEffect(() => {
    dismiss()
    return cancelClose
  }, [params])

  useEffect(() => {
    if (!panel) return
    const outside = (e: Event) => {
      if (!root.current?.contains(e.target as Node)) dismiss()
    }
    const escape = (e: globalThis.KeyboardEvent) => {
      if (e.key !== 'Escape') return
      const trigger = root.current?.querySelector<HTMLButtonElement>('button[aria-expanded="true"]')
      if (root.current?.contains(document.activeElement)) trigger?.focus()
      dismiss()
    }
    document.addEventListener('pointerdown', outside)
    document.addEventListener('focusin', outside)
    document.addEventListener('keydown', escape)
    window.addEventListener('resize', dismiss)
    return () => {
      document.removeEventListener('pointerdown', outside)
      document.removeEventListener('focusin', outside)
      document.removeEventListener('keydown', escape)
      window.removeEventListener('resize', dismiss)
    }
  }, [panel])

  function move(e: KeyboardEvent<HTMLDivElement>, page: number) {
    const slot = e.currentTarget
    const trigger = slot.querySelector('button')
    if (!trigger) return
    if (e.key === 'ArrowLeft') {
      trigger.focus()
      dismiss()
      e.preventDefault()
    } else if (['ArrowRight', 'ArrowUp', 'ArrowDown'].includes(e.key)) {
      e.preventDefault()
      reveal(page, trigger, true)
      const items = Array.from(slot.querySelectorAll('a'))
      const step = e.key === 'ArrowUp' ? -1 : 1
      const index = items.indexOf(e.target as HTMLAnchorElement)
      const next =
        index === -1 ? (step === 1 ? 0 : items.length - 1) : (index + step + items.length) % items.length
      requestAnimationFrame(() => items[next]?.focus())
    }
  }

  return (
    <aside className="iconRail" ref={root} onScroll={dismiss}>
      <Internal
        className="railHome"
        href="?view=overview"
        aria-label="Paardarshi home"
        onPointerEnter={dismiss}
        onClick={dismiss}
      >
        <Landmark />
        <span className="railTip" aria-hidden="true">
          Paardarshi
        </span>
      </Internal>
      <nav aria-label="Main">
        {sections.map(({ page, label, icon: Icon, links }) => {
          const open = panel?.page === page
          const id = 'navigation-' + paths[page]
          return (
            <div
              key={page}
              className="navSlot"
              onPointerEnter={(e) => (links ? preview(e, page) : dismiss())}
              onPointerLeave={leave}
              onKeyDown={(e) => move(e, page)}
              onBlur={(e) => {
                if (open && !e.currentTarget.contains(e.relatedTarget as Node | null)) dismiss()
              }}
            >
              {links ? (
                <>
                  <button
                    type="button"
                    className="railKey"
                    data-active={active === page}
                    aria-label={label}
                    aria-expanded={open}
                    aria-controls={id}
                    onClick={(e) => {
                      if (open && panel.pinned) dismiss()
                      else reveal(page, e.currentTarget, true)
                    }}
                  >
                    <Icon />
                    {!open && (
                      <span className="railTip" aria-hidden="true">
                        {label}
                      </span>
                    )}
                  </button>
                  <div
                    id={id}
                    className="flyout"
                    role="group"
                    aria-label={label}
                    hidden={!open}
                    style={{ top: open ? panel.top : 0, maxHeight: 'calc(100dvh - 24px)' }}
                    onPointerEnter={cancelClose}
                  >
                    <div className="flyoutPanel">
                      <h2>{label}</h2>
                      {links.map(({ label: name, icon: ItemIcon, url }) => (
                        <Internal
                          key={url}
                          href={url}
                          aria-current={current === url ? 'page' : undefined}
                          onClick={(e) => {
                            dismiss()
                            if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return
                            if (url.endsWith('#gem') && view === 4)
                              document.getElementById('gem')?.scrollIntoView()
                          }}
                        >
                          <ItemIcon />
                          {name}
                        </Internal>
                      ))}
                    </div>
                  </div>
                </>
              ) : (
                <Internal
                  className="railKey"
                  aria-label={label}
                  aria-current={view === page ? 'page' : undefined}
                  href={'?view=' + paths[page]}
                  onClick={dismiss}
                >
                  <Icon />
                  <span className="railTip" aria-hidden="true">
                    {label}
                  </span>
                </Internal>
              )}
            </div>
          )
        })}
      </nav>
      <button
        className="railKey railGuide"
        aria-label="Explorer guide"
        onPointerEnter={dismiss}
        onClick={() => {
          dismiss()
          guide()
        }}
      >
        <BookOpen />
        <span className="railTip" aria-hidden="true">
          Explorer guide
        </span>
      </button>
    </aside>
  )
}
