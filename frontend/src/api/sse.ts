export interface SseEvent {
  event: string
  data: string
}

export async function* parseSse(stream: ReadableStream<Uint8Array>): AsyncGenerator<SseEvent> {
  const reader = stream.getReader()
  const decoder = new TextDecoder()
  let line = ''
  let skipLf = false
  let event = ''
  let data: string[] = []

  try {
    while (true) {
      const { value, done } = await reader.read()
      const chunk = done ? decoder.decode() : decoder.decode(value, { stream: true })

      for (const char of chunk) {
        if (skipLf) {
          skipLf = false
          if (char === '\n') continue
        }
        if (char !== '\r' && char !== '\n') {
          line += char
          continue
        }

        skipLf = char === '\r'
        const current = line
        line = ''
        if (!current) {
          const message = data.length ? { event: event || 'message', data: data.join('\n') } : null
          event = ''
          data = []
          if (message) yield message
          continue
        }

        const colon = current.indexOf(':')
        const field = colon < 0 ? current : current.slice(0, colon)
        let content = colon < 0 ? '' : current.slice(colon + 1)
        if (content.startsWith(' ')) content = content.slice(1)
        if (field === 'event') event = content
        if (field === 'data') data.push(content)
      }
      if (done) return
    }
  } finally {
    await reader.cancel().catch(() => undefined)
    reader.releaseLock()
  }
}
