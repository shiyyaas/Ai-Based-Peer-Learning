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
    try {
      const next = await send<TokensDTO>('/auth/refresh', {
        method: 'POST',
        body: { refreshToken: tokens.refresh },
        auth: false,
      })
      tokens.set(next)
      return true
    } catch {
      tokens.clear()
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

export const socketUrl = () => {
  const origin = (import.meta.env.VITE_WS_URL as string | undefined) ?? window.location.origin
  return `${origin.replace(/^http/, 'ws')}${BASE}/realtime?token=${encodeURIComponent(tokens.access)}`
}

export const hasSession = () => Boolean(tokens.access || tokens.refresh)
