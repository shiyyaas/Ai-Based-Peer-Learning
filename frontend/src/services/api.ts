import type { TokensDTO } from './dto'

const BASE = (import.meta.env.VITE_API_URL as string | undefined) ?? '/api/v1'
const ACCESS_KEY = 'campusbridge.access'
const REFRESH_KEY = 'campusbridge.refresh'

export class ApiError extends Error {
  readonly code: string
  readonly status: number

  constructor(message: string, code = 'request_failed', status = 0) {
    super(message)
    this.name = 'ApiError'
    this.code = code
    this.status = status
  }
}

export class NetworkError extends ApiError {
  constructor() {
    super('The server could not be reached. Check your connection and try again.', 'network', 0)
    this.name = 'NetworkError'
  }
}

const read = (key: string) => {
  try {
    return localStorage.getItem(key) ?? ''
  } catch {
    return ''
  }
}

const write = (key: string, value: string) => {
  try {
    if (value) localStorage.setItem(key, value)
    else localStorage.removeItem(key)
  } catch {
    /* private mode: tokens stay in memory for this tab only */
  }
}

export const tokens = {
  access: read(ACCESS_KEY),
  refresh: read(REFRESH_KEY),
  set(value: TokensDTO | null) {
    tokens.access = value?.accessToken ?? ''
    tokens.refresh = value?.refreshToken ?? ''
    write(ACCESS_KEY, tokens.access)
    write(REFRESH_KEY, tokens.refresh)
  },
  clear() {
    tokens.set(null)
  },
}

type Request = {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  body?: unknown
  auth?: boolean
  retry?: boolean
}

async function send<T>(path: string, options: Request = {}): Promise<T> {
  const { method = 'GET', body, auth = true } = options
  const headers: Record<string, string> = { Accept: 'application/json' }
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  if (auth && tokens.access) headers.Authorization = `Bearer ${tokens.access}`

  let response: Response
  try {
    response = await fetch(BASE + path, {
      method,
      headers,
      credentials: 'omit',
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new NetworkError()
  }

  if (response.status === 401 && auth && tokens.refresh && !options.retry) {
    if (await refreshSession()) return send<T>(path, { ...options, retry: true })
  }

  const text = await response.text()
  const payload = text ? (JSON.parse(text) as unknown) : null
  if (!response.ok) {
    const problem = payload as { error?: { code?: string; message?: string } } | null
    throw new ApiError(
      problem?.error?.message ?? `Request failed (${response.status}).`,
      problem?.error?.code ?? 'request_failed',
      response.status,
    )
  }
  return payload as T
}

let refreshing: Promise<boolean> | null = null

function refreshSession(): Promise<boolean> {
  refreshing ??= (async () => {
    // #420: remember which refresh token this attempt started with. If the user
    // signs out (or another tab rotates the session) while the call is in
    // flight, the late response must not resurrect the session.
    const startedWith = tokens.refresh
    try {
      const next = await send<TokensDTO>('/auth/refresh', {
        method: 'POST',
        body: { refreshToken: startedWith },
        auth: false,
      })
      if (tokens.refresh !== startedWith) return false
      tokens.set(next)
      return true
    } catch (error) {
      if (error instanceof NetworkError) throw error
      if (tokens.refresh === startedWith) tokens.clear()
      return false
    } finally {
      refreshing = null
    }
  })()
  return refreshing
}

export const api = {
  get: <T>(path: string) => send<T>(path),
  post: <T>(path: string, body?: unknown) => send<T>(path, { method: 'POST', body }),
  put: <T>(path: string, body?: unknown) => send<T>(path, { method: 'PUT', body }),
  patch: <T>(path: string, body?: unknown) => send<T>(path, { method: 'PATCH', body }),
  delete: <T>(path: string) => send<T>(path, { method: 'DELETE' }),
  public: {
    get: <T>(path: string) => send<T>(path, { auth: false }),
    post: <T>(path: string, body?: unknown) =>
      send<T>(path, { method: 'POST', body, auth: false }),
  },
}

export const socketUrl = (ticket: string) => {
  const configured = import.meta.env.VITE_WS_URL as string | undefined
  // Resolve the API base against the page origin, so a cross-origin
  // VITE_API_URL such as https://api.example.com/api/v1 yields the right
  // websocket origin and path instead of a malformed URL.
  const base = new URL(BASE, window.location.origin)
  const origin = configured ?? base.origin
  const path = base.pathname.replace(/\/$/, '')
  return `${origin.replace(/^http/, 'ws')}${path}/realtime?ticket=${encodeURIComponent(ticket)}`
}

export const socketTicket = () =>
  api.post<{ ticket: string }>('/realtime/ticket').then((r) => r.ticket)

export const hasSession = () => Boolean(tokens.access || tokens.refresh)
