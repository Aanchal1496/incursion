import Link from 'next/link'
import { useRouter, useSearchParams } from 'next/navigation'
import type { ComponentProps, FormEvent } from 'react'

export type Row = Record<string, any>
export const num = (x: number) => (x == null ? '—' : x.toLocaleString('en-IN'))
export const money = (x: number) =>
  x == null
    ? 'Unavailable'
    : '₹' +
      (x >= 1e7
        ? (x / 1e7).toLocaleString('en-IN', { maximumFractionDigits: 2 }) + ' Cr'
        : x >= 1e5
          ? (x / 1e5).toFixed(2) + ' lakh'
          : num(x))
export const date = (x: string) =>
  x
    ? new Date(x.slice(0, 10) + 'T00:00:00').toLocaleDateString('en-IN', {
        day: 'numeric',
        month: 'short',
        year: 'numeric',
      })
    : 'Not published'

export const paths = [
  'overview',
  'tenders',
  'data-quality',
  'tender',
  'prices',
  'entities',
  'review',
  'network',
  'case',
]
export const titles = [
  'Procurement overview',
  'Tender explorer',
  'Data quality',
  'Tender investigation',
  'Price comparisons',
  'Buyers & vendors',
  'Name review',
  'Co-bidding network',
  'Investigation file',
]
export const names = [
  'Short bidding window',
  'Single bid',
  'Vendor concentration',
  'Award above estimate fence',
  'Other bids rejected',
  'Corrigendum churn',
]
export const rate = (r: Row) => (r.tested ? ((100 * r.hit) / r.tested).toFixed(1) + '%' : '—')
export const settings = ['days', 'share', 'mapped']

// Keep custom thresholds attached to links, including copied URLs and new tabs.
function withSettings(url: string, current: Pick<URLSearchParams, 'get'>) {
  const [query, hash] = url.split('#')
  const next = new URLSearchParams(query)
  for (const key of settings) {
    const value = current.get(key)
    if (value && !next.has(key)) next.set(key, value)
  }
  return '?' + next + (hash ? '#' + hash : '')
}
type InternalProps = Omit<ComponentProps<typeof Link>, 'href'> & { href: string }
export function Internal({ href, ...rest }: InternalProps) {
  const p = useSearchParams()
  return <Link {...rest} prefetch={false} scroll={false} href={withSettings(href, p)} />
}
export function useQueryForm() {
  const router = useRouter(),
    current = useSearchParams()
  return (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault()
    const params = new URLSearchParams()
    new FormData(e.currentTarget).forEach((value, key) => {
      if (String(value).trim()) params.set(key, String(value).trim())
    })
    router.push(withSettings('?' + params, current), { scroll: false })
  }
}
const viewParams: Record<number, string[]> = {
  0: [],
  1: ['q', 'state', 'fiscal_year', 'category', 'flag', 'source', 'buyer', 'vendor', 'above', 'sort', 'page'],
  2: [],
  3: ['id', 'pair', 'q', 'state', 'fiscal_year', 'category', 'flag', 'source', 'buyer', 'vendor', 'above', 'sort', 'page'],
  4: ['state', 'q', 'category', 'fiscal_year', 'page', 'excluded'],
  5: ['kind', 'q', 'state', 'fiscal_year', 'key', 'page'],
  6: ['q', 'page'],
  7: ['q', 'minimum', 'page', 'fiscal_year'],
}
export function href(p: URLSearchParams, view: number, values: Row = {}) {
  const keep = new Set([...settings, ...viewParams[view]])
  const params = new URLSearchParams()
  for (const [key, value] of p) if (keep.has(key)) params.set(key, value)
  params.set('view', paths[view])
  params.delete('id')
  params.delete('pair')
  Object.entries(values).forEach(([k, x]) =>
    x !== '' && x != null ? params.set(k, String(x)) : params.delete(k),
  )
  return '?' + params
}
export function flagSummary(row: Row) {
  return row.flags.length
    ? row.flags.length + (row.flags.length === 1 ? ' flag' : ' flags')
    : row.tested
      ? 'No defined risk indicators triggered'
      : 'Not enough data to check'
}
export function Disclaimer() {
  return <>Risk indicators are not proof of corruption.</>
}
