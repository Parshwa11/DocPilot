import { Compass } from 'lucide-react'
import type { ProviderInfo, StreamMetrics } from '../api/chat'

export interface Turn {
  id: number
  prompt: string
  reply: string
  status: 'streaming' | 'completed' | 'cancelled' | 'failed' | 'incomplete'
  provider?: ProviderInfo
  metrics?: StreamMetrics
  error?: string
}

function seconds(value?: number | null) {
  return value == null ? null : `${value.toFixed(2)} s`
}

function Metrics({ metrics }: { metrics: StreamMetrics }) {
  const items = [
    ['Input tokens', metrics.input_tokens],
    ['Output tokens', metrics.output_tokens],
    ['Total tokens', metrics.total_tokens],
    ['Time to first text', seconds(metrics.time_to_first_text_seconds)],
    ['Total latency', seconds(metrics.latency_seconds)],
    ['Finish reason', metrics.finish_reason],
  ] as const

  return (
    <dl className="flex flex-wrap gap-x-4 gap-y-1 empty:hidden">
      {items.map(([label, value]) => value != null && (
        <div key={label} className="flex gap-1">
          <dt>{label}</dt>
          <dd className="font-medium text-slate-700">{value}</dd>
        </div>
      ))}
    </dl>
  )
}

export function ChatTurn({ turn }: { turn: Turn }) {
  const statusText = {
    streaming: turn.reply ? 'Generating…' : 'Waiting for a response…',
    completed: 'Completed',
    cancelled: 'Generation cancelled',
    failed: 'Generation failed',
    incomplete: 'Stream ended before completion',
  }[turn.status]

  return (
    <article className="space-y-5">
      <div className="ml-auto w-fit max-w-[90%] space-y-1.5">
        <p className="pr-1 text-right text-xs font-semibold text-slate-600">You</p>
        <p className="rounded-2xl rounded-tr-sm bg-indigo-600 px-4 py-3 text-white whitespace-pre-wrap wrap-anywhere">{turn.prompt}</p>
      </div>
      <div className="flex items-start gap-3">
        <span className="grid size-9 shrink-0 place-items-center rounded-xl bg-indigo-100 text-indigo-700">
          <Compass size={19} aria-hidden="true" />
        </span>
        <div className="min-w-0 space-y-2">
          <p className="text-sm font-semibold text-slate-900">DocPilot</p>
          {turn.reply && (
            <p className="rounded-2xl rounded-tl-sm border border-slate-200 bg-white px-4 py-3 leading-relaxed whitespace-pre-wrap wrap-anywhere">{turn.reply}</p>
          )}
          <div className="space-y-1 text-xs text-slate-600">
            <p role="status">
              <span className={turn.status === 'failed' ? 'font-semibold text-red-700' : 'font-medium'}>
                {statusText}
              </span>
              {turn.provider && <span> · {turn.provider.provider} / {turn.provider.model}</span>}
            </p>
            {turn.error && <p role="alert" className="text-sm text-red-700">{turn.error}</p>}
            {turn.metrics && <Metrics metrics={turn.metrics} />}
          </div>
        </div>
      </div>
    </article>
  )
}
