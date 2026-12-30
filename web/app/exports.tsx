'use client'
import { useState } from 'react'
import { Save } from './case-file'
import { Download, FileText, Printer } from 'lucide-react'
import { Button } from '../components/ui/button'

export function Exports({ id, p }: { id: string; p: URLSearchParams }) {
  const [text, setText] = useState<string | null>(null)
  const [status, setStatus] = useState('')
  const q = new URLSearchParams()
  for (const name of ['days', 'share', 'mapped']) {
    const value = p.get(name)
    if (value) q.set(name, value)
  }
  const base = '/api/tenders/' + encodeURIComponent(id)
  const brief = base + '/brief?' + q
  async function prepare() {
    setStatus('Preparing…')
    try {
      const response = await fetch(base + '/draft?' + q)
      if (!response.ok) throw Error()
      setText((await response.json()).text)
      setStatus('')
    } catch {
      setStatus('Draft unavailable. Please try again.')
    }
  }
  function save() {
    if (!text?.trim()) return
    const url = URL.createObjectURL(new Blob([text], { type: 'text/plain;charset=utf-8' }))
    const a = document.createElement('a')
    a.download = 'RTI-' + id + '.txt'
    a.href = url
    a.click()
    setTimeout(() => URL.revokeObjectURL(url), 1500)
  }
  return (
    <section id="exports" className="exports">
      <h2>Evidence & RTI</h2>
      <p>
        The brief includes all six checks, current thresholds and source references. Open it and choose Print
        to save a PDF.
      </p>
      <div className="flex flex-wrap gap-2">
        <Button asChild>
          <a href={brief + '&download=true'} download>
            <Download />
            Download brief
          </a>
        </Button>
        <Button asChild variant="outline">
          <a href={brief} target="_blank" rel="noopener">
            <Printer />
            Printable view
          </a>
        </Button>
        {text === null && (
          <Button variant="outline" onClick={prepare} disabled={status === 'Preparing…'}>
            <FileText />
            Prepare RTI draft
          </Button>
        )}
      </div>
      <div role="status">{status}</div>
      {text !== null && (
        <div className="mt-4">
          <label>
            Editable information request
            <textarea
              rows={14}
              value={text}
              onChange={(e) => setText(e.target.value)}
              autoComplete="off"
              spellCheck={false}
            />
          </label>
          <p>
            Review the authority and wording before filing. Add personal details offline. Edits stay in this
            tab and are lost on navigation. Nothing is submitted.
          </p>
          <Button onClick={save} disabled={!text.trim()}>
            <Download />
            Save draft as text
          </Button>
          {text.trim() && <Save title={'RTI draft · '+id} text={text} />}
        </div>
      )}
    </section>
  )
}
