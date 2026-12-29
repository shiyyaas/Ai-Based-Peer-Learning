import { useSyncExternalStore } from 'react'
import {
  type Account,
  type Academic,
  type Data,
  type RecordEntry,
  type Report,
  type Profile,
  emptyAcademic,
  today,
  dateLabel,
} from '../model'
import { account, demoAcademic, demoPassword, peers, seed } from '../mock/fixtures'
import { available, assess, discoverable } from './recommendations'
const key = 'campusbridge.demo.1'
type Snapshot = Data & { academic: Academic; notice: string; error: string; signedOut?: boolean }
type Credentials = { email: string; password: string }
export interface Client {
  subscribe(listener: () => void): () => void
  snapshot(): Snapshot
  login(input: Credentials): boolean
  register(name: string, input: Credentials): boolean
  reset(input: Credentials): boolean
  logout(): void
  update(values: Partial<Profile> & { email?: string; setup?: boolean }): boolean
  password(current: string, password: string): boolean
  remove(): void
  request(peer: string, subject: string, text: string, programme?: string): boolean
  respond(id: string, status: 'Accepted' | 'Declined' | 'Cancelled'): void
  send(peer: string, text: string): boolean
  block(peer: string, blocked: boolean): void
  report(peer: string, context: string, category: string, text: string): boolean
  academic(values: Academic): void
  save(id: string): void
  reorder(ids: string[]): void
  record(value: RecordEntry): boolean
  moderate(id: string, status: Report['status'], notes: string, restrict: boolean): void
  dismiss(): void
}
export function current(data: Snapshot) {
  return data.accounts.find((a) => a.id === data.session)!
}
export function connections(data: Snapshot) {
  return data.requests.filter((r) => r.owner === data.session)
}
export function directory(data: Snapshot): Profile[] {
  return [
    ...peers,
    ...data.accounts
      .filter((a) => a.role === 'student')
      .map((a) => ({
        id: a.id,
        name: a.name,
        photo: a.photo,
        school: a.school,
        course: a.course,
        year: a.year,
        bio: a.bio,
        subjects: a.subjects,
        language: a.language,
        slot: a.slot,
        format: a.format,
        visibility: a.visibility,
        programme: a.programme,
      })),
  ]
}
export function visible(data: Snapshot) {
  const me = current(data)
  return directory(data).filter(
    (p) =>
      p.id !== me.id &&
      !data.accounts.some((a) => a.id === p.id && a.blocked.includes(me.id)) &&
      !me.blocked.includes(p.id) &&
      !data.restricted.includes(p.id) &&
      ((p.subjects.length > 0 &&
        !data.accounts.some((a) => a.id === p.id && !a.setup) &&
        discoverable(me, p)) ||
        connections(data).some(
          (r) => r.peer === p.id && ['Accepted', 'Pending'].includes(r.status),
        )),
  )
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
  if (!r.name.trim()) return 'Enter a record name.'
  if (r.status === 'Draft' || r.status === 'Expired') return ''
  if (!r.source.trim() || !validUrl(r.url) || !r.year || !r.expiry || r.expiry < today())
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
      !r.marks.trim() ||
      !Number.isFinite(Number(r.marks)) ||
      Number(r.marks) < 0 ||
      Number(r.marks) > 100
    )
      return 'Enter duration, qualification, subjects and minimum marks between 0 and 100.'
  }
  return ''
}
function mockClient(): Client {
  const listeners = new Set<() => void>()
  const passwords = new Map([
    ['alex', demoPassword],
    ['admin', demoPassword],
  ])
  const academics = new Map<string, Academic>([['alex', demoAcademic]])
  let data: Data = seed(),
    error = ''
  try {
    const raw = sessionStorage.getItem(key)
    if (raw) data = JSON.parse(raw)
  } catch {
    error = 'Could not read demo state. Retry by reloading.'
  }
  for (const r of data.records) if (r.expiry && r.expiry < today()) r.status = 'Expired'
  for (const r of data.requests)
    if (r.status === 'Pending' && Date.now() - Date.parse(r.date) > 604800000) r.status = 'Expired'
  let state: Snapshot = {
    ...data,
    academic: academics.get(data.session) ?? emptyAcademic,
    notice: '',
    error,
  }
  function publish(notice = '', error = '') {
    state = {
      ...data,
      academic: academics.get(data.session) ?? emptyAcademic,
      notice,
      error,
      signedOut: !data.session && (!!state.session || state.signedOut),
    }
    listeners.forEach((fn) => fn())
  }
  function fail(message: string) {
    publish('', message)
    return false
  }
  function commit(message: string) {
    try {
      sessionStorage.setItem(key, JSON.stringify(data))
    } catch {
      publish('', 'Browser storage unavailable. Changes are in memory only.')
      return true
    }
    publish(message)
    return true
  }
  const find = (email: string) => data.accounts.find((a) => a.email === email.trim().toLowerCase())
  const me = () => current(state)
  const isAdmin = () => me()?.role === 'admin'
  const allowed = (id: string) => visible(state).some((p) => p.id === id)
  function session(a: Account) {
    if (data.restricted.includes(a.id)) return fail('This demo account is restricted.')
    data.session = a.id
    return commit('')
  }
  return {
    subscribe(fn) {
      listeners.add(fn)
      return () => listeners.delete(fn)
    },
    snapshot: () => state,
    dismiss() {
      publish()
    },
    login({ email, password }) {
      const a = find(email)
      if (!a || passwords.get(a.id) !== password)
        return fail('Check your demo credentials or reset your password.')
      return session(a)
    },
    register(name, { email, password }) {
      if (find(email)) return fail('This demo address is already registered.')
      const a = account(crypto.randomUUID(), name.trim(), email.trim().toLowerCase())
      passwords.set(a.id, password)
      data.accounts.push(a)
      return session(a)
    },
    reset({ email, password }) {
      const a = find(email)
      if (!a) return fail('No demo account uses this address.')
      passwords.set(a.id, password)
      return commit('Demo password reset. Sign in with your new password.')
    },
    logout() {
      data.session = ''
      commit('')
    },
    update(values) {
      const existing = values.email && find(values.email)
      if (existing && existing.id !== me().id) return fail('Email already in use.')
      data.accounts = data.accounts.map((a) => (a.id === data.session ? { ...a, ...values } : a))
      return commit('Changes saved.')
    },
    password(current, password) {
      if (passwords.get(data.session) !== current)
        return fail('Current password does not match. Use account recovery to reset it.')
      passwords.set(data.session, password)
      return commit('Demo password updated.')
    },
    remove() {
      const id = data.session
      data.accounts = data.accounts.filter((a) => a.id !== id)
      data.requests = data.requests.filter((r) => r.owner !== id && r.peer !== id)
      data.messages = data.messages.filter((m) => m.owner !== id && m.peer !== id)
      data.accounts = data.accounts.map((a) => ({
        ...a,
        blocked: a.blocked.filter((p) => p !== id),
      }))
      passwords.delete(id)
      academics.delete(id)
      data.session = ''
      commit('Account deleted.')
    },
    request(peer, subject, text, programme) {
      if (
        !allowed(peer) ||
        active(state, peer) ||
        !visible(state).some((p) => p.id === peer && discoverable(me(), p))
      )
        return fail('This request is unavailable or already active.')
      if (!subject.trim() || !text.trim()) return fail('Enter a subject and a message.')
      const invitation = {
        id: crypto.randomUUID(),
        peer,
        owner: data.session,
        subject,
        text,
        sender: 'me' as const,
        date: today(),
        status: 'Pending' as const,
        programme,
      }
      data.requests = [invitation, ...data.requests]
      if (data.accounts.some((a) => a.id === peer)) {
        data.requests.unshift({ ...invitation, owner: peer, peer: data.session, sender: 'peer' })
      }
      return commit('Request sent.')
    },
    respond(id, status) {
      const req = connections(state).find((r) => r.id === id)
      if (
        !req ||
        req.status !== 'Pending' ||
        !allowed(req.peer) ||
        (status === 'Cancelled') !== (req.sender === 'me')
      )
        return
      data.requests = data.requests.map((r) => (r.id === id ? { ...r, status } : r))
      commit('Request ' + status.toLowerCase() + '.')
    },
    send(peer, text) {
      if (active(state, peer)?.status !== 'Accepted' || !allowed(peer) || !text.trim())
        return fail('An accepted connection is required.')
      const message = {
        peer,
        text: text.trim(),
        owner: data.session,
        fromMe: true,
        time: new Date().toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' }),
      }
      data.messages = [...data.messages, message]
      if (data.accounts.some((a) => a.id === peer)) {
        data.messages.push({ ...message, owner: peer, peer: data.session, fromMe: false })
      }
      return commit('')
    },
    block(peer, blocked) {
      const a = me()
      a.blocked = blocked
        ? [...new Set([...a.blocked, peer])]
        : a.blocked.filter((id) => id !== peer)
      commit(blocked ? 'Peer blocked.' : 'Peer unblocked.')
    },
    report(peer, context, category, text) {
      if (!allowed(peer)) return false
      if (!text.trim()) return fail('Enter a reason for your report.')
      data.reports = [
        {
          id: crypto.randomUUID().slice(0, 8),
          peer,
          context,
          category,
          text,
          date: today(),
          notes: '',
          status: 'Pending',
          history: ['Report submitted'],
        },
        ...data.reports,
      ]
      return commit('Report submitted for review.')
    },
    academic(values) {
      academics.set(data.session, values)
      publish('Academic preferences saved for this visit.')
    },
    save(id) {
      const r = data.records.find((r) => r.id === id)
      if (!r || !available(data.records, r) || assess(r, state.academic).status !== 'Eligible')
        return
      if (!me().saved.includes(id)) me().saved = [...me().saved, id]
      commit('Choice saved.')
    },
    reorder(ids) {
      me().saved = ids.filter((id) => me().saved.includes(id))
      commit('Preference list saved.')
    },
    record(value) {
      if (!isAdmin()) return false
      const existing = data.records.find((r) => r.id === value.id)
      if (value.status === 'Verified' && existing?.status !== 'Pending Review')
        return fail('Submit for review before verifying.')
      const issue = validateRecord(value, data.records)
      if (issue) return fail(issue)
      const entry = {
        ...value,
        id: value.id || crypto.randomUUID(),
        verified:
          value.status === 'Verified' ? today() : value.status === 'Expired' ? value.verified : '',
      }
      data.records = existing
        ? data.records.map((r) => (r.id === entry.id ? entry : r))
        : [entry, ...data.records]
      if (entry.kind === 'Institutions')
        data.records = data.records.map((r) =>
          r.institution === entry.id ? { ...r, location: entry.location, type: entry.type } : r,
        )
      commit('Record saved as ' + entry.status + '.')
      return true
    },
    moderate(id, status, notes, restrict) {
      if (!isAdmin()) return
      data.reports = data.reports.map((r) => {
        if (r.id !== id) return r
        if (restrict) data.restricted = [...new Set([...data.restricted, r.peer])]
        return {
          ...r,
          status,
          notes,
          history: [
            ...r.history,
            dateLabel(today()) + ' — ' + (restrict ? 'Account restricted' : status) + ' · ' + notes,
          ],
        }
      })
      commit('Moderation decision saved.')
    },
  }
}
export const client: Client = mockClient()
export const useData = () => useSyncExternalStore(client.subscribe, client.snapshot)
