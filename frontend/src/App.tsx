import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { Compass, Trash2 } from 'lucide-react'
import { streamChat, type ChatMessage, type ProviderInfo } from './api/chat'
import { ChatTurn, type Turn } from './components/ChatTurn'
import { Composer } from './components/Composer'

export default function App() {
  const [turns, setTurns] = useState<Turn[]>([])
  const [draft, setDraft] = useState('')
  const [provider, setProvider] = useState<ProviderInfo>()
  const active = useRef<AbortController | null>(null)
  const nextId = useRef(0)
  const transcript = useRef<HTMLDivElement>(null)
  const busy = turns.at(-1)?.status === 'streaming'

  useEffect(() => () => {
    const controller = active.current
    active.current = null
    controller?.abort()
  }, [])

  useLayoutEffect(() => {
    const area = transcript.current
    if (area) area.scrollTop = area.scrollHeight
  }, [turns])

  async function send() {
    const prompt = draft.trim()
    if (active.current || !prompt) return

    const controller = new AbortController()
    active.current = controller
    const id = nextId.current++
    const messages: ChatMessage[] = []
    for (const turn of turns) {
      if (turn.status === 'completed' && turn.reply.trim()) {
        messages.push({ role: 'user', content: turn.prompt }, { role: 'assistant', content: turn.reply })
      }
    }
    messages.push({ role: 'user', content: prompt })

    setDraft('')
    setTurns((previous) => [...previous, { id, prompt, reply: '', status: 'streaming' }])
    function updateTurn(update: (turn: Turn) => Turn) {
      if (active.current !== controller) return
      setTurns((previous) => previous.map((turn) => turn.id === id ? update(turn) : turn))
    }

    try {
      for await (const event of streamChat(messages, controller.signal)) {
        controller.signal.throwIfAborted()
        switch (event.type) {
          case 'start':
            setProvider(event.data)
            updateTurn((turn) => ({ ...turn, provider: event.data }))
            break
          case 'delta':
            updateTurn((turn) => ({ ...turn, reply: turn.reply + event.data.text }))
            break
          case 'done':
            updateTurn((turn) => ({ ...turn, status: 'completed', metrics: event.data }))
            return
          case 'error':
            updateTurn((turn) => ({ ...turn, status: 'failed', error: event.data.message }))
            return
        }
      }
      controller.signal.throwIfAborted()
      updateTurn((turn) => ({ ...turn, status: 'incomplete' }))
    } catch (error) {
      if (controller.signal.aborted) {
        updateTurn((turn) => ({ ...turn, status: 'cancelled' }))
      } else {
        const message = error instanceof Error ? error.message : 'Unable to read the chat response.'
        updateTurn((turn) => ({ ...turn, status: 'failed', error: message }))
      }
    } finally {
      if (active.current === controller) active.current = null
    }
  }

  return (
    <div className="flex h-dvh flex-col bg-[#f6f7fb] text-slate-900">
      <header className="shrink-0 border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-x-4 gap-y-2 px-4 py-3 sm:px-8 sm:py-4">
          <div className="flex min-w-0 items-center gap-3">
            <span className="grid size-10 shrink-0 place-items-center rounded-xl bg-indigo-600 text-white">
              <Compass size={23} aria-hidden="true" />
            </span>
            <div className="min-w-0">
              <p className="text-lg leading-tight font-bold tracking-tight">DocPilot</p>
              <p className="text-xs text-slate-600 wrap-anywhere" aria-live="polite">
                {provider ? `${provider.provider} / ${provider.model}` : 'Provider and model appear when a response starts'}
              </p>
            </div>
          </div>
          <button
            type="button"
            disabled={busy || !turns.length}
            onClick={() => { if (!active.current) setTurns([]) }}
            className="flex items-center gap-2 rounded-lg border border-slate-200 px-3 py-2 text-sm font-medium hover:bg-slate-50 disabled:text-slate-500"
          >
            <Trash2 size={15} aria-hidden="true" /> Clear conversation
          </button>
        </div>
      </header>
      <main className="flex min-h-0 flex-1 flex-col">
        <div ref={transcript} className="flex-1 overflow-y-auto">
          {turns.length ? (
            <section aria-label="Conversation" className="mx-auto max-w-3xl space-y-8 px-4 py-6 sm:px-8 sm:py-9">
              {turns.map((turn) => <ChatTurn key={turn.id} turn={turn} />)}
            </section>
          ) : (
            <section className="mx-auto grid min-h-full max-w-3xl place-content-center px-6 py-8 text-center">
              <span className="mx-auto mb-5 grid size-14 place-items-center rounded-2xl bg-indigo-100 text-indigo-700">
                <Compass size={28} aria-hidden="true" />
              </span>
              <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">Start a conversation</h1>
              <p className="mt-3 text-sm text-slate-600 sm:text-base">Ask a question or bring an idea you’d like to explore.</p>
            </section>
          )}
        </div>
        <div className="mx-auto w-full max-w-3xl shrink-0 px-4 pt-2 pb-4 sm:px-8 sm:pb-6">
          <Composer draft={draft} busy={busy} onChange={setDraft} onSend={send} onStop={() => active.current?.abort()} />
        </div>
      </main>
    </div>
  )
}
