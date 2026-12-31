import { parseSse } from './sse'

export interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
}

export interface ProviderInfo {
  request_id: string
  provider: string
  model: string
}

export interface StreamMetrics {
  input_tokens?: number | null
  output_tokens?: number | null
  total_tokens?: number | null
  time_to_first_text_seconds?: number | null
  latency_seconds?: number | null
  finish_reason?: string | null
}

type ChatEvent =
  | { type: 'start'; data: ProviderInfo }
  | { type: 'delta'; data: { text: string } }
  | { type: 'done'; data: StreamMetrics }
  | { type: 'error'; data: { request_id: string; code: string; message: string } }

export async function* streamChat(
  messages: ChatMessage[],
  signal: AbortSignal,
): AsyncGenerator<ChatEvent> {
  const response = await fetch('/chat/stream', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' },
    body: JSON.stringify({ messages }),
    signal,
  })

  if (!response.ok) {
    const body = await response.json().catch(() => null)
    const message = body?.detail?.message
    throw new Error(typeof message === 'string' ? message : `Chat request failed (HTTP ${response.status}).`)
  }
  const contentType = response.headers.get('content-type')?.split(';')[0].trim()
  if (!response.body || contentType !== 'text/event-stream') {
    throw new Error('The server did not return a chat stream.')
  }

  for await (const { event, data } of parseSse(response.body)) {
    if (event !== 'start' && event !== 'delta' && event !== 'done' && event !== 'error') continue

    const payload: unknown = JSON.parse(data)
    if (!payload || typeof payload !== 'object' || Array.isArray(payload)) {
      throw new Error('The server returned an invalid chat event.')
    }
    const {
      request_id, provider, model, text, code, message, finish_reason,
      input_tokens, output_tokens, total_tokens, time_to_first_text_seconds, latency_seconds,
    } = payload as Record<string, unknown>

    switch (event) {
      case 'start':
        if (typeof request_id === 'string' && typeof provider === 'string' && typeof model === 'string') {
          yield { type: event, data: { request_id, provider, model } }
          continue
        }
        break
      case 'delta':
        if (typeof text === 'string') {
          yield { type: event, data: { text } }
          continue
        }
        break
      case 'done':
        yield {
          type: event,
          data: {
            input_tokens: numberOrMissing(input_tokens),
            output_tokens: numberOrMissing(output_tokens),
            total_tokens: numberOrMissing(total_tokens),
            time_to_first_text_seconds: numberOrMissing(time_to_first_text_seconds),
            latency_seconds: numberOrMissing(latency_seconds),
            finish_reason: typeof finish_reason === 'string' ? finish_reason : undefined,
          },
        }
        return
      case 'error':
        if (typeof request_id === 'string' && typeof code === 'string' && typeof message === 'string') {
          yield { type: event, data: { request_id, code, message } }
          return
        }
        break
    }
    throw new Error('The server returned an invalid chat event.')
  }
}

function numberOrMissing(value: unknown): number | undefined {
  return typeof value === 'number' && Number.isFinite(value) ? value : undefined
}
