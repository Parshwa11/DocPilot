import { ArrowUp, Square } from 'lucide-react'

interface ComposerProps {
  draft: string
  busy: boolean
  onChange: (draft: string) => void
  onSend: () => void
  onStop: () => void
}

export function Composer({ draft, busy, onChange, onSend, onStop }: ComposerProps) {
  return (
    <form
      className="rounded-2xl border border-slate-200 bg-white p-3 shadow-sm focus-within:border-indigo-400"
      onSubmit={(event) => {
        event.preventDefault()
        onSend()
      }}
    >
      <label htmlFor="message" className="sr-only">Message</label>
      <textarea
        id="message"
        rows={2}
        value={draft}
        onChange={(event) => onChange(event.target.value)}
        onKeyDown={(event) => {
          if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
            event.preventDefault()
            if (!busy) event.currentTarget.form?.requestSubmit()
          }
        }}
        placeholder="Message DocPilot…"
        className="block w-full resize-none rounded-lg px-2 py-1 text-base text-slate-900 placeholder:text-slate-500 focus-visible:outline-none"
      />
      <div className="flex items-center justify-between gap-3 px-1">
        <span className="hidden text-xs text-slate-500 sm:inline">Shift + Enter for a new line</span>
        {busy ? (
          <button type="button" onClick={onStop} className="ml-auto flex items-center gap-2 rounded-xl bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-700">
            <Square size={13} aria-hidden="true" /> Stop
          </button>
        ) : (
          <button type="submit" disabled={!draft.trim()} className="ml-auto flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:bg-slate-100 disabled:text-slate-500">
            <ArrowUp size={16} aria-hidden="true" /> Send
          </button>
        )}
      </div>
    </form>
  )
}
