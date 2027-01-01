import { ApiError, socketTicket, socketUrl } from './api'

export type RealtimeEvent = { type: string; [key: string]: unknown }

/**
 * Keeps one WebSocket open while signed in. The socket carries "something
 * changed" notices only; the store refetches the snapshot, so a dropped frame
 * is never a correctness problem.
 *
 * Each connection asks the API for a one-time ticket first: the access token
 * itself never appears in a URL, where proxies and logs would keep a copy.
 */
export function connect(onEvent: (event: RealtimeEvent) => void): () => void {
  let socket: WebSocket | null = null
  let attempt = 0
  let timer: number | undefined
  let closed = false

  const scheduleRetry = () => {
    if (closed) return
    attempt += 1
    timer = window.setTimeout(open, Math.min(30_000, 1000 * 2 ** Math.min(attempt, 5)))
  }

  const open = async () => {
    if (closed) return
    let url: string
    try {
      url = socketUrl(await socketTicket())
    } catch (error) {
      // The connection may have been torn down while this ticket was in flight;
      // its failure must not sign out whatever session replaced it.
      if (closed) return
      // A rejected ticket means the session is gone. Retrying every few seconds
      // would keep a signed-out workspace on screen, so hand the decision to the
      // store, which clears it.
      if (error instanceof ApiError && error.status === 401) {
        closed = true
        onEvent({ type: 'signed_out' })
        return
      }
      scheduleRetry()
      return
    }
    if (closed) return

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
      scheduleRetry()
    }
  }

  void open()
  return () => {
    closed = true
    window.clearTimeout(timer)
    socket?.close()
    socket = null
  }
}
