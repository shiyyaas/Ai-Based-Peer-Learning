import { socketUrl } from './api'

export type RealtimeEvent = { type: string; [key: string]: unknown }

/**
 * Keeps one WebSocket open while signed in. The socket carries "something
 * changed" notices only; the store refetches the snapshot, so a dropped frame
 * is never a correctness problem.
 */
export function connect(onEvent: (event: RealtimeEvent) => void): () => void {
  let socket: WebSocket | null = null
  let attempt = 0
  let timer: number | undefined
  let closed = false

  const open = () => {
    if (closed) return
    const url = socketUrl()
    if (!url.includes('token=') || url.endsWith('token=')) return
    socket = new WebSocket(url)
    socket.onopen = () => {
      attempt = 0
    }
    socket.onmessage = (message) => {
      try {
        const event = JSON.parse(String(message.data)) as RealtimeEvent
        if (event.type === 'ping') return
        onEvent(event)
      } catch {
        /* ignore malformed frames */
      }
    }
    socket.onclose = () => {
      socket = null
      if (closed) return
      attempt += 1
      timer = window.setTimeout(open, Math.min(30_000, 1000 * 2 ** Math.min(attempt, 5)))
    }
  }

  open()
  return () => {
    closed = true
    window.clearTimeout(timer)
    socket?.close()
    socket = null
  }
}
