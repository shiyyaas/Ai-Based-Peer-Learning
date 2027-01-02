import { useSyncExternalStore } from 'react'
import {
  type Academic,
  type Account,
  type Data,
  type Message,
  type Profile,
  type RecordEntry,
  type Report,
  type Request,
  type Subject,
  emptyAcademic,
} from '../model'
import { ApiError, api, hasSession, tokens } from './api'
import { connect, type RealtimeEvent } from './realtime'
import type {
  ConnectionDTO,
  ConversationDTO,
  MessageDTO,
  ProfileDTO,
  PeerDTO,
  RecordDTO,
  RequestDTO,
  ReportDTO,
  SnapshotDTO,
  MatchDTO,
  StatsDTO,
  TokensDTO,
} from './dto'

export type PeerView = { profile: Profile; match: MatchDTO; connection: ConnectionDTO | null }

export type Snapshot = Data & {
  academic: Academic
  notice: string
  error: string
  signedOut?: boolean
  ready: boolean
  peers: PeerView[]
  conversations: ConversationDTO[]
  unread: number
  coldStart: boolean
  stats: StatsDTO | null
  subjects: string[]
}

type Credentials = { email: string; password: string }

export interface Client {
  subscribe(listener: () => void): () => void
  snapshot(): Snapshot
  refresh(): Promise<void>
  dismiss(): void
  login(input: Credentials): Promise<boolean>
  register(name: string, input: Credentials): Promise<boolean>
  recover(email: string): Promise<boolean>
  reset(token: string, password: string): Promise<boolean>
  logout(): Promise<void>
  update(
    values: Partial<Profile> & { email?: string; setup?: boolean; availability?: string[] },
  ): Promise<boolean>
  updatePhoto(photo: string | null): Promise<boolean>
  password(current: string, password: string): Promise<boolean>
  remove(password: string): Promise<boolean>
  request(peer: string, subject: string, text: string, programme?: string): Promise<boolean>
  respond(id: string, status: 'Accepted' | 'Declined' | 'Cancelled'): Promise<boolean>
  send(peer: string, text: string): Promise<boolean>
  history(peer: string, before: string, beforeId?: string): Promise<Message[]>
  markRead(peer: string): Promise<void>
  block(peer: string, blocked: boolean): Promise<boolean>
  report(peer: string, context: string, category: string, text: string): Promise<boolean>
  academic(values: Academic): Promise<boolean>
  save(id: string): Promise<boolean>
  unsave(id: string): Promise<boolean>
  reorder(ids: string[]): Promise<boolean>
  record(value: RecordEntry): Promise<boolean>
  transition(id: string, action: 'submit' | 'verify' | 'expire'): Promise<boolean>
  moderate(id: string, status: Report['status'], notes: string, restrict: boolean): Promise<boolean>
}

const empty: Snapshot = {
  accounts: [],
  session: '',
  requests: [],
  messages: [],
  reports: [],
  records: [],
  restricted: [],
  academic: emptyAcademic,
  notice: '',
  error: '',
  ready: false,
  peers: [],
  conversations: [],
  unread: 0,
  coldStart: false,
  stats: null,
  subjects: [],
}

function toProfile(dto: ProfileDTO): Profile {
  return {
    id: dto.id,
    name: dto.name,
    photo: dto.photo ?? undefined,
    school: dto.school,
    course: dto.course,
    year: dto.year,
    bio: dto.bio,
    subjects: dto.subjects as Subject[],
    language: dto.language,
    slot: dto.slot,
    format: dto.format,
    visibility: dto.visibility,
    programme: dto.programme ?? undefined,
  }
}

function toPeerProfile(peer: PeerDTO): Profile {
  return { ...toProfile(peer.profile), match: peer.match }
}

export async function searchPeers(
  filters: Record<string, string>, offset: number, limit: number,
): Promise<{ items: Profile[]; total: number; truncated: boolean }> {
  const params = new URLSearchParams({ ...filters, offset: String(offset), limit: String(limit) })
  const result = await api.get<{ items: PeerDTO[]; total: number; truncated: boolean }>(
    '/peers?' + params.toString(),
  )
  return { ...result, items: result.items.map(toPeerProfile) }
}

export async function fetchPeer(id: string): Promise<Profile> {
  return toPeerProfile(await api.get<PeerDTO>('/peers/' + encodeURIComponent(id)))
}

function toAccount(dto: SnapshotDTO['account']): Account {
  return {
    ...toProfile(dto),
    email: dto.email,
    role: dto.role,
    saved: dto.saved,
    blocked: dto.blocked,
    setup: dto.setup,
  }
}

function feeAmount(value: RecordDTO['fee']): number | null {
  if (value === null || value === undefined || value === '') return null
  const amount = Number(value)
  return Number.isFinite(amount) ? amount : null
}

function toRecord(dto: RecordDTO): RecordEntry {
  return {
    id: dto.id,
    kind: dto.kind as RecordEntry['kind'],
    name: dto.name,
    location: dto.location,
    type: dto.type,
    affiliation: dto.affiliation,
    website: dto.website,
    institution: dto.institution,
    level: dto.level,
    duration: dto.duration,
    fee: feeAmount(dto.fee),
    feePeriod: dto.feePeriod ?? '',
    feeNotes: dto.feeNotes ?? '',
    ruleText: dto.ruleText ?? '',
    qualification: dto.qualification,
    subjects: dto.subjects,
    marks: dto.marks,
    exam: dto.exam,
    source: dto.source,
    url: dto.url,
    year: dto.year,
    status: dto.status as RecordEntry['status'],
    verified: dto.verified,
    expiry: dto.expiry,
    description: dto.description,
    assessment: dto.assessment,
    fit: dto.fit ? { score: dto.fit.score, reasons: dto.fit.reasons } : undefined,
  }
}

function toRequest(dto: RequestDTO): Request {
  return {
    id: dto.id,
    peer: dto.peer,
    sender: dto.sender,
    status: dto.status,
    subject: dto.subject,
    text: dto.text,
    date: dto.date,
    owner: dto.owner,
    programme: dto.programme ?? undefined,
  }
}

function toMessage(dto: MessageDTO): Message {
  return {
    id: dto.id,
    peer: dto.peer,
    owner: dto.owner,
    fromMe: dto.fromMe,
    text: dto.text,
    time: dto.time,
    createdAt: dto.createdAt,
  }
}

function toReport(dto: ReportDTO): Report {
  return {
    id: dto.id,
    peer: dto.peer,
    category: dto.category,
    context: dto.context,
    text: dto.text,
    date: dto.date,
    notes: dto.notes,
    status: dto.status,
    history: dto.history,
  }
}

function map(dto: SnapshotDTO): Snapshot {
  const me = toAccount(dto.account)
  const peers: PeerView[] = dto.peers.map((peer) => ({
    profile: { ...toProfile(peer.profile), match: peer.match },
    match: peer.match,
    connection: peer.connection,
  }))
  const others: Account[] = dto.peers.map((peer) => ({
    ...toProfile(peer.profile),
    email: '',
    role: 'student',
    saved: [],
    blocked: [],
    setup: true,
  }))
  return {
    accounts: [me, ...others],
    session: me.id,
    requests: dto.requests.map(toRequest),
    messages: dto.messages.map(toMessage),
    reports: dto.reports.map(toReport),
    records: dto.records.map(toRecord),
    restricted: dto.restricted ?? [],
    academic: { ...emptyAcademic, ...dto.academic },
    notice: '',
    error: '',
    ready: true,
    peers,
    conversations: dto.conversations,
    unread: dto.unread,
    coldStart: dto.coldStart,
    subjects: dto.subjects ?? [],
    stats: dto.stats,
  }
}

function message(error: unknown): string {
  if (error instanceof ApiError) return error.message
  return 'Something went wrong. Try again.'
}

function store(): Client {
  const listeners = new Set<() => void>()
  let state: Snapshot = { ...empty }
  let socket: (() => void) | null = null

  const publish = (patch: Partial<Snapshot>) => {
    state = { ...state, ...patch }
    listeners.forEach((fn) => fn())
  }
  const fail = (error: unknown): boolean => {
    publish({ error: message(error), notice: '' })
    return false
  }
  const succeed = (notice: string): boolean => {
    publish({ notice, error: '' })
    return true
  }

  async function load(): Promise<void> {
    const dto = await api.get<SnapshotDTO>('/snapshot')
    publish(map(dto))
  }

  function watch() {
    socket?.()
    socket = connect((event: RealtimeEvent) => {
      if (event.type === 'signed_out') {
        tokens.clear()
        socket?.()
        socket = null
        state = { ...empty, signedOut: true, ready: true }
        listeners.forEach((fn) => fn())
        return
      }
      void load().catch(() => undefined)
    })
  }

  async function refresh(): Promise<void> {
    if (!hasSession()) {
      // No stored session means there is nothing to load: without `ready` the
      // workspace shell would sit on its loading screen forever.
      publish({ ...empty, signedOut: true, ready: true })
      return
    }
    try {
      await load()
      watch()
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        tokens.clear()
        publish({ ...empty, signedOut: true, ready: true })
        return
      }
      publish({ error: message(error), ready: true })
    }
  }

  async function act(run: () => Promise<string>, reload = true): Promise<boolean> {
    try {
      const notice = await run()
      if (reload) await load()
      return notice ? succeed(notice) : (publish({ error: '' }), true)
    } catch (error) {
      return fail(error)
    }
  }

  return {
    subscribe(fn: () => void) {
      listeners.add(fn)
      return () => listeners.delete(fn)
    },
    snapshot: () => state,
    refresh,
    dismiss: () => publish({ notice: '', error: '' }),
    async login({ email, password }) {
      try {
        const issued = await api.public.post<TokensDTO>('/auth/login', { email, password })
        tokens.set(issued)
        await load()
        watch()
        publish({ notice: '', error: '', signedOut: false })
        return true
      } catch (error) {
        return fail(error)
      }
    },
    async register(name, { email, password }) {
      try {
        const result = await api.public.post<{ tokens: TokensDTO | null; message: string }>(
          '/auth/register',
          { name, email, password, acceptTerms: true },
        )
        if (!result.tokens) throw new ApiError(result.message, 'verification_required', 202)
        tokens.set(result.tokens)
        await load()
        watch()
        publish({ notice: result.message, error: '', signedOut: false })
        return true
      } catch (error) {
        return fail(error)
      }
    },
    recover(email) {
      return act(async () => {
        await api.public.post('/auth/forgot-password', { email })
        return 'If that address has an account, a reset link is on its way.'
      }, false)
    },
    reset(token, password) {
      return act(async () => {
        await api.public.post('/auth/reset-password', { token, password })
        return 'Password updated. Sign in with the new password.'
      }, false)
    },
    async logout() {
      const refreshToken = tokens.refresh
      tokens.clear()
      socket?.()
      socket = null
      state = { ...empty, signedOut: true, ready: true }
      listeners.forEach((fn) => fn())
      if (refreshToken)
        await api.public.post('/auth/logout', { refreshToken }).catch(() => undefined)
    },
    update(values) {
      return act(async () => {
        const payload: Record<string, unknown> = {}
        const source = values as Record<string, unknown>
        for (const key of [
          'name',
          'school',
          'course',
          'year',
          'bio',
          'language',
          'slot',
          'format',
          'visibility',
          'programme',
          'email',
          'setup',
          'subjects',
          'availability',
        ] as const) {
          if (source[key] !== undefined) payload[key] = source[key]
        }
        const result = await api.patch<{ message: string }>('/me', payload)
        return result.message
      })
    },
    updatePhoto(photo) {
      return act(async () => {
        const result = await api.patch<{ message: string }>('/me', { photo })
        return result.message
      })
    },
    password(current, next) {
      return act(async () => {
        const result = await api.post<{ message: string }>('/auth/change-password', {
          currentPassword: current,
          newPassword: next,
        })
        return result.message
      })
    },
    async remove(password) {
      const done = await act(async () => {
        const result = await api.post<{ message: string }>('/auth/account/delete', { password })
        return result.message
      }, false)
      if (done) await client.logout()
      return done
    },
    request(peer, subject, text, programme) {
      return act(async () => {
        const result = await api.post<{ message: string }>('/connections', {
          recipientId: peer,
          subject,
          message: text,
          programme: programme ?? null,
        })
        return result.message
      })
    },
    respond(id, status) {
      return act(async () => {
        const action = ({ Accepted: 'accept', Declined: 'decline', Cancelled: 'cancel' } as const)[status]
        const result = await api.post<{ message: string }>(`/connections/${id}/${action}`)
        return result.message
      })
    },
    async history(peer, before, beforeId) {
      const conversation = state.conversations.find((item) => item.peer === peer)
      if (!conversation) return []
      try {
        const response = await api.get<{
          items: { id: string; fromMe: boolean; body: string; createdAt: string; time: string }[]
        }>(
          `/conversations/${conversation.id}/messages?before=${encodeURIComponent(before)}` +
            (beforeId ? `&beforeId=${encodeURIComponent(beforeId)}` : ''),
        )
        return response.items.map((item) => ({
          id: item.id,
          peer,
          owner: state.session,
          fromMe: item.fromMe,
          text: item.body,
          time: item.time,
          createdAt: item.createdAt,
        }))
      } catch (error) {
        // Show the failure in the workspace banner; the caller still gets the
        // rejection so it can stop its spinner.
        fail(error)
        throw error
      }
    },
    async markRead(peer) {
      const conversation = state.conversations.find((item) => item.peer === peer)
      if (!conversation?.unread) return
      try {
        // The server-side marker is the source of truth; the local update only
        // avoids refetching the whole workspace snapshot to clear a badge.
        const result = await api.post<{ unread: number }>(
          `/conversations/${conversation.id}/read`,
        )
        publish({
          unread: result.unread,
          conversations: state.conversations.map((item) =>
            item.peer === peer ? { ...item, unread: 0 } : item,
          ),
        })
      } catch {
        // Failing to clear a marker must not interrupt reading the thread; the
        // next event or visit retries it.
      }
    },
    send(peer, text) {
      return act(async () => {
        const conversation = state.conversations.find((item) => item.peer === peer)
        if (!conversation)
          throw new ApiError(
            'An accepted connection is required before messaging.',
            'forbidden',
            403,
          )
        await api.post(`/conversations/${conversation.id}/messages`, {
          body: text,
          clientId: crypto.randomUUID(),
        })
        return ''
      })
    },
    block(peer, blocked) {
      return act(async () => {
        const result = blocked
          ? await api.post<{ message: string }>(`/me/blocks/${peer}`)
          : await api.delete<{ message: string }>(`/me/blocks/${peer}`)
        return result.message
      })
    },
    report(peer, context, category, text) {
      return act(async () => {
        const result = await api.post<{ message: string }>('/reports', {
          peerId: peer,
          context,
          category,
          details: text,
        })
        return result.message
      })
    },
    academic(values) {
      return act(async () => {
        const result = await api.put<{ message: string }>('/me/academic', {
          qualification: values.qualification,
          stream: values.stream,
          marks: values.marks === '' ? null : values.marks,
          subjects: values.subjects,
          exam: values.exam,
          level: values.level,
          course: values.course,
          interest: values.interest,
          district: values.district,
          budget: values.budget === '' ? null : values.budget,
          type: values.type,
        })
        return result.message
      })
    },
    save(id) {
      return act(async () => {
        const result = await api.post<{ message: string }>(`/me/saved/${id}`)
        return result.message
      })
    },
    unsave(id) {
      return act(async () => {
        const result = await api.delete<{ message: string }>(`/me/saved/${id}`)
        return result.message
      })
    },
    reorder(ids) {
      return act(async () => {
        const result = await api.put<{ message: string }>('/me/saved', { ids })
        return result.message
      })
    },
    record(value) {
      return act(async () => {
        const result = await api.post<{ message: string }>('/admin/records', value)
        return result.message
      })
    },
    transition(id, action) {
      return act(async () => {
        const result = await api.post<{ message: string }>(`/admin/records/${id}/transition`, {
          action,
        })
        return result.message
      })
    },
    moderate(id, status, notes, restrict) {
      return act(async () => {
        const result = await api.post<{ message: string }>(`/admin/reports/${id}/decision`, {
          status,
          notes,
          restrict,
        })
        return result.message
      })
    },
  }
}

export const client = store()

// Always run the first load: without a session it publishes the signed-out
// state, which is what stops the workspace shell sitting on its loader.
void client.refresh()

export const useData = () => useSyncExternalStore(client.subscribe, client.snapshot)

export function current(data: Snapshot) {
  return data.accounts.find((a) => a.id === data.session)!
}

export function connections(data: Snapshot) {
  return data.requests
}

export function directory(data: Snapshot): Profile[] {
  return data.accounts.filter((a) => a.id !== data.session)
}

/** Peers the API returned, in the order the reciprocal engine ranked them. */
export function visible(data: Snapshot): Profile[] {
  return data.peers.map((peer) => peer.profile)
}

export function active(data: Snapshot, peer: string) {
  return connections(data).find(
    (r) => r.peer === peer && ['Pending', 'Accepted'].includes(r.status),
  )
}

export function validateRecord(r: RecordEntry, records: RecordEntry[]) {
  const validUrl = (s: string) => {
    try {
      return new URL(s).protocol === 'https:'
    } catch {
      return false
    }
  }
  const today = new Date().toISOString().slice(0, 10)
  if (!r.name.trim()) return 'Enter a record name.'
  if (r.status === 'Draft' || r.status === 'Expired') return ''
  if (!r.source.trim() || !validUrl(r.url) || !r.year || !r.expiry || r.expiry < today)
    return 'Provide a source, HTTPS URL, academic year and current expiry date.'
  if (r.kind === 'Institutions' && (!r.location.trim() || !validUrl(r.website)))
    return 'Enter a location and HTTPS website.'
  if (r.kind === 'Programmes and Offerings') {
    const parent = records.find((i) => i.id === r.institution)
    if (!parent || (r.status === 'Verified' && parent.status !== 'Verified'))
      return 'Select an institution and verify it before publication.'
    if (
      !r.duration.trim() ||
      r.subjects.split(',').some((s) => !s.trim()) ||
      !r.qualification ||
      !r.level ||
      (r.marks.trim() !== '' &&
        (!Number.isFinite(Number(r.marks)) || Number(r.marks) < 0 || Number(r.marks) > 100))
    )
      return 'Enter duration, qualification and subjects; minimum marks must be 0-100 when given.'
  }
  return ''
}
