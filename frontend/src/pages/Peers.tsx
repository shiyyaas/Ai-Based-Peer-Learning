import { useState, useRef, useEffect, type FormEvent } from 'react'
import { useNavigate, useParams, useSearchParams, Link } from 'react-router-dom'
import {
  ArrowLeft,
  ArrowRight,
  Users,
  GraduationCap,
  ClipboardList,
  CheckCircle2,
  Bookmark,
  Clock,
  Lock,
  Flag,
  Ban,
  Send,
  Handshake,
  ArrowDown,
  MessageSquare,
} from 'lucide-react'
import { Page } from '../layouts'
import { Avatar, Go, Button, Modal, Confirm, Field, Select, SearchBox, Empty, Tabs } from '../ui'
import { client, current, connections, useData, active, visible, searchPeers, fetchPeer } from '../services/client'
import {
  firstName,
  dateLabel,
  levels,
  languages,
  slots,
  formats,
  type Profile,
  type Request,
  type Message,
} from '../model'
import { match, discoverable } from '../services/recommendations'

// The snapshot and the thread view both open with this many messages per
// conversation; the "Load earlier messages" button pages back from there.
const MESSAGE_PAGE = 50
// Server ids are the only stable identity a message has; the fallback covers
// rows the snapshot sends without one.
const sameMessage = (a: Message, b: Message) =>
  a.id && b.id ? a.id === b.id : a.createdAt === b.createdAt && a.text === b.text && a.fromMe === b.fromMe
function RequestActions({ request: r }: { request: Request }) {
  return (
    <div className="row gap-2">
      {r.status === 'Pending' &&
        (r.sender === 'me' ? (
          <Button onClick={() => client.respond(r.id, 'Cancelled')}>Cancel request</Button>
        ) : (
          <>
            <Button primary onClick={() => client.respond(r.id, 'Accepted')}>
              Accept
            </Button>
            <Button onClick={() => client.respond(r.id, 'Declined')}>Decline</Button>
          </>
        ))}
      {r.status === 'Accepted' && (
        <Go primary to={'/app/messages?peer=' + r.peer}>
          Message
        </Go>
      )}
      <Go to={'/app/peers/' + r.peer}>View profile</Go>
    </div>
  )
}
export function Dashboard() {
  const data = useData(),
    me = current(data)
  const request = connections(data).find(
    (r) =>
      r.status === 'Pending' && r.sender === 'peer' && visible(data).some((p) => p.id === r.peer),
  )
  const peer = visible(data).find((p) => p.id === request?.peer)
  const cards = [
    [
      Users,
      'Find learning peers',
      'Connect with compatible students to teach subjects you know well or get help with upcoming coursework.',
      'Browse learning peers',
      '/app/peers',
    ],
    [
      GraduationCap,
      'Explore higher education',
      'Discover colleges and degree programmes tailored to your academic qualifications, interests, location, and budget.',
      'Browse programmes',
      '/app/education',
    ],
  ] as const
  return (
    <Page
      title={'Welcome back, ' + firstName(me.name)}
      description="Manage your peer study connections and higher education shortlist."
    >
      <div className="two">
        {cards.map(([Icon, title, desc, button, path], i) => (
          <section className="panel action gap-6" key={path}>
            <div
              className={
                'grid place-items-center w-12 h-12 rounded-md ' +
                (i ? 'bg-secondary' : 'bg-primary-soft text-primary')
              }
            >
              <Icon />
            </div>
            <div className="field">
              <h2>{title}</h2>
              <p>{desc}</p>
            </div>
            <Go to={path} primary>
              {button}
              <ArrowRight size={17} />
            </Go>
          </section>
        ))}
      </div>
      <section className="panel md:p-8 md:flex-row md:items-center justify-between gap-6">
        <div className="field gap-2 max-w-2xl">
          <h2 className="row gap-2">
            <ClipboardList className="text-primary" />
            {me.setup ? 'Your learning profile' : 'Complete your learning profile'}
          </h2>
          <p>
            Add the subjects you want to teach or learn, along with your academic qualifications and
            budget preferences for university search.
          </p>
          <div className="row text-sm">
            {['Demo account', 'Subjects & availability', 'Study location & budget'].map((s, i) => (
              <span key={s} className="row gap-2">
                <CheckCircle2
                  size={16}
                  className={
                    [
                      true,
                      me.slot && me.subjects.length,
                      data.academic.district && data.academic.budget,
                    ][i]
                      ? 'text-success'
                      : 'text-muted'
                  }
                />
                {s}
              </span>
            ))}
          </div>
        </div>
        <Go to={me.setup ? '/app/profile' : '/app/onboarding'}>
          {me.setup ? 'Manage profile' : 'Set up profile'}
        </Go>
      </section>
      <div className="two">
        <section className="panel">
          <div className="between">
            <h2>Recent connection requests</h2>
            <Link to="/app/requests">View all</Link>
          </div>
          {peer && request ? (
            <div className="soft stack gap-3">
              <div className="row">
                <Avatar person={peer} size={42} />
                <div className="field">
                  <b>{peer.name}</b>
                  <small>{request.subject}</small>
                </div>
              </div>
              <RequestActions request={request} />
            </div>
          ) : (
            <p>No incoming requests waiting for a reply.</p>
          )}
          <small>
            {connections(data).filter((r) => r.sender === 'me' && r.status === 'Pending').length}{' '}
            outgoing requests waiting for a reply.
          </small>
        </section>
        <section className="panel">
          <div className="between">
            <h2>Saved programme preferences</h2>
            <Link to="/app/education/saved">Saved choices</Link>
          </div>
          {me.saved.length ? (
            me.saved.map((id) => (
              <Link key={id} to={'/app/education/programmes/' + id}>
                {data.records.find((r) => r.id === id)?.name}
              </Link>
            ))
          ) : (
            <div className="soft stack gap-2 items-start">
              <Bookmark className="text-primary" />
              <b>No saved programmes yet</b>
              <p>
                Explore universities by subject, entry qualifications, location, and tuition budget
                to start building your shortlist.
              </p>
              <Go to="/app/education/preferences">Set programme preferences</Go>
            </div>
          )}
        </section>
      </div>
    </Page>
  )
}
function Connect({ peer, programme }: { peer: Profile; programme?: string }) {
  const data = useData(),
    r = active(data, peer.id),
    me = current(data)
  const [open, set] = useState(false)
  const result = match(me, peer)
  if (!r && !discoverable(me, peer)) return <small>Profile is private</small>
  const subject =
    [result.teaches[0]?.name, result.learns[0]?.name].filter(Boolean).join(' ↔ ') ||
    peer.subjects[0]?.name ||
    ''
  if (r?.status === 'Accepted')
    return (
      <Go primary to={'/app/messages?peer=' + peer.id}>
        Message
      </Go>
    )
  if (r)
    return (
      <Go to={'/app/requests?tab=' + r.sender}>
        {r.sender === 'me' ? 'Request pending' : 'Review request'}
      </Go>
    )
  return (
    <>
      <Button primary onClick={() => set(true)}>
        Send request
      </Button>
      {open && (
        <Modal title={'Send request to ' + peer.name} close={() => set(false)}>
          <form
            className="stack gap-4"
            onSubmit={async (e) => {
              e.preventDefault()
              const form = e.currentTarget
              const v = new FormData(form)
              if (
                await client.request(
                  peer.id,
                  String(v.get('subject')),
                  String(v.get('text')).trim(),
                  programme,
                )
              )
                set(false)
            }}
          >
            <Field label="Subject">
              <input required name="subject" defaultValue={subject} maxLength={100} />
            </Field>
            <Field label="Message" hint="Keep contact details private.">
              <textarea
                name="text"
                required
                maxLength={280}
                defaultValue={
                  'Hi ' +
                  firstName(peer.name) +
                  ', would you like to study ' +
                  subject +
                  ' together?'
                }
              />
            </Field>
            <div className="row justify-end">
              <Button onClick={() => set(false)}>Cancel</Button>
              <Button primary type="submit">
                Send request
              </Button>
            </div>
          </form>
        </Modal>
      )}
    </>
  )
}
const modes = ['All peers', 'Mutual exchange', 'Find a helper', 'Help others']
const peerPageSize = 12
const initial = { query: '', subject: '', level: '', language: '', slot: '', format: '' }
export function FindPeers() {
  const data = useData(),
    me = current(data),
    [params, paramsSet] = useSearchParams(),
    programme = params.get('programme') || undefined
  const [mode, setMode] = useState(modes[0]),
    [filters, set] = useState(initial),
    [applied, apply] = useState(initial),
    [page, setPage] = useState(0),
    // Results are tagged with the request they answer, so "loading" is derived
    // from that key instead of being reset at the start of an effect.
    [settled, setSettled] = useState<{
      key: string; items: Profile[]; total: number; truncated: boolean
    }>({ key: '', items: [], total: 0, truncated: false }),
    [failure, setFailure] = useState<{ key: string; message: string } | null>(null)
  const requestKey = JSON.stringify([applied, mode, page, programme])
  const loading = settled.key !== requestKey
  const directory = loading ? { items: [] as Profile[], total: 0, truncated: false } : settled
  const error = failure?.key === requestKey ? failure.message : ''
  const change = (key: keyof typeof initial) => (v: string) => set({ ...filters, [key]: v })
  useEffect(() => {
    let cancelled = false
    const { query, ...otherFilters } = applied
    searchPeers({
      ...otherFilters, q: query.trim().slice(0, 80),
      mode: ['all', 'mutual', 'helper', 'help'][modes.indexOf(mode)],
      programme: programme ?? '',
    }, page * peerPageSize, peerPageSize).then((result) => {
      if (cancelled) return
      setSettled({ key: requestKey, ...result })
      setFailure(null)
    }).catch(() => {
      if (!cancelled)
        setFailure({ key: requestKey, message: 'Could not load peers. Try applying the filters again.' })
    })
    return () => { cancelled = true }
  }, [requestKey, applied, mode, page, programme, data])
  const results = loading || error ? [] : directory.items
  return (
    <Page
      title="Find peers"
      description="Search students by name, college, course or subject. Compatible peers appear first."
      actions={null}
    >
      <form
        className="panel gap-6"
        onSubmit={(e) => {
          e.preventDefault()
          setPage(0)
          apply({ ...filters })
        }}
      >
        <div className="between">
          <Tabs label="Learning mode" items={modes} value={mode} onChange={(value) => { setMode(value); setPage(0) }} />
          <div className="w-full xl:max-w-sm">
            <SearchBox
              value={filters.query}
              set={change('query')}
              label="Search subjects or skills"
            />
          </div>
        </div>
        <div className="rule grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
          <Select
            label="Subject"
            options={data.subjects}
            value={filters.subject}
            set={change('subject')}
            empty="All subjects"
          />
          <Select
            label="Proficiency"
            options={levels}
            value={filters.level}
            set={change('level')}
            empty="Any level"
          />
          <Select
            label="Language"
            options={languages}
            value={filters.language}
            set={change('language')}
            empty="Any language"
          />
          <Select
            label="Availability"
            options={slots}
            value={filters.slot}
            set={change('slot')}
            empty="Any time"
          />
          <Select
            label="Format"
            options={formats}
            value={filters.format}
            set={change('format')}
            empty="Any format"
          />
        </div>
        <div className="between">
          <small>
            {loading ? "Loading peers…" : error ? "Search unavailable" : directory.total + " peers"}{' '}
            {programme && '· ' + data.records.find((r) => r.id === programme)?.name}
          </small>
          <div className="row">
            <Button type="submit" primary>
              Filter
            </Button>
            <button
              type="button"
              className="quiet"
              onClick={() => {
                set(initial)
                apply(initial)
                setMode(modes[0])
                setPage(0)
                paramsSet({})
              }}
            >
              Clear filters
            </button>
          </div>
        </div>
      </form>
      {!me.subjects.length && (
        <p className="banner">
          Add subjects to personalise matches. <Link to="/app/onboarding">Set up profile</Link>
        </p>
      )}
      <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-6">
        {results.map((p) => {
          const m = match(me, p),
            teach = m.teaches[0] ?? p.subjects.find((s) => s.role === 'Can teach'),
            learn = m.learns[0] ?? p.subjects.find((s) => s.role === 'Want to learn')
          return (
            <article key={p.id} className="panel justify-between gap-6">
              <div className="stack gap-4">
                <div className="flex gap-4 items-center">
                  <Avatar person={p} />
                  <div>
                    <h2 className="heading">{p.name}</h2>
                    <small>
                      {p.school} · {p.course}
                    </small>
                  </div>
                </div>
                <div className="field">
                  {teach && (
                    <span className="tag bg-primary-soft">
                      Teaches: {teach.name} ({teach.level})
                    </span>
                  )}
                  {learn && <span className="tag">Learns: {learn.name}</span>}
                </div>
                <small className="row gap-1">
                  <Clock size={16} className="text-primary" />
                  {m.time ? 'Shared availability: ' + m.time : p.slot || 'Availability unknown'}
                </small>
                <p className="soft !p-2 text-sm">
                  {m.teaches.length || m.learns.length
                    ? 'Recommended because ' + m.reasons
                    : programme
                      ? 'Associated with this programme.'
                      : 'Browse this profile to explore subjects.'}
                </p>
              </div>
              <div className="rule !pt-2 row gap-2 [&>.pill]:flex-1">
                <Go to={'/app/peers/' + p.id + (programme ? '?programme=' + programme : '')}>
                  View profile
                </Go>
                <Connect peer={p} programme={programme} />
              </div>
            </article>
          )
        })}
      </div>
      {error && <p role="alert" className="banner">{error}</p>}
      {loading && <p role="status">Loading peers…</p>}
      {!loading && !error && directory.truncated && (
        <p className="banner">More peers may be available. Narrow your search to find them.</p>
      )}
      {!loading && !error && (page > 0 || directory.total > peerPageSize) && (
        <div className="row justify-between">
          <Button disabled={page === 0} onClick={() => setPage(page - 1)}>Previous</Button>
          <small>Page {page + 1} of {Math.max(1, Math.ceil(directory.total / peerPageSize))}</small>
          <Button disabled={(page + 1) * peerPageSize >= directory.total}
            onClick={() => setPage(page + 1)}>Next</Button>
        </div>
      )}
      {!loading && !error && !results.length && (
        <Empty>
          <h2>No matching peers</h2>
          <p>Try a different learning mode or widen your filters.</p>
          <Go to="/app/profile">Edit learning preferences</Go>
        </Empty>
      )}
    </Page>
  )
}
function Safety({
  peer,
  context,
  compact = false,
}: {
  peer: Profile
  context: string
  compact?: boolean
}) {
  const [dialog, set] = useState(''),
    navigate = useNavigate()
  const close = () => set('')
  const label = compact ? 'sr-only sm:not-sr-only' : ''
  return (
    <div className="row shrink-0">
      <Button onClick={() => set('Block')}>
        <Ban size={16} />
        <span className={label}>Block</span>
      </Button>
      <Button onClick={() => set('Report')}>
        <Flag size={16} />
        <span className={label}>Report</span>
      </Button>
      {dialog === 'Block' && (
        <Confirm
          title={'Block ' + peer.name}
          text="This peer will disappear from search, requests and messages. Unblock them in Settings."
          close={close}
          action={() => {
            client.block(peer.id, true)
            navigate('/app/settings')
          }}
        />
      )}
      {dialog === 'Report' && (
        <Modal title={'Report ' + peer.name} close={close}>
          <form
            className="stack gap-4"
            onSubmit={async (e) => {
              e.preventDefault()
              const form = e.currentTarget
              const v = new FormData(form)
              if (
                await client.report(
                  peer.id,
                  context,
                  String(v.get('category')),
                  String(v.get('reason')),
                )
              )
                close()
            }}
          >
            <Field label="Category">
              <select name="category">
                {[
                  'Harassment',
                  'Commercial spam',
                  'Inaccurate profile',
                  'Unsolicited messaging',
                  'Academic dishonesty',
                  'Impersonation',
                  'Inappropriate content',
                  'Other',
                ].map((s) => (
                  <option key={s}>{s}</option>
                ))}
              </select>
            </Field>
            <Field label="Reason">
              <textarea name="reason" required maxLength={500} />
            </Field>
            <Button primary type="submit">
              Submit report
            </Button>
          </form>
        </Modal>
      )}
    </div>
  )
}
// Peer ids are UUIDs; anything else is a stale link or a mock slug and is
// answered without a request.
const PEER_ID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i

export function PeerProfile() {
  const { id } = useParams(),
    data = useData(),
    existing = visible(data).find((p) => p.id === id),
    known = !!id && PEER_ID.test(id)
  const [params] = useSearchParams()
  const [detail, setDetail] = useState<{ id: string; profile: Profile | null } | null>(null)
  useEffect(() => {
    if (!known || existing) return
    let cancelled = false
    fetchPeer(id).then((profile) => {
      if (!cancelled) setDetail({ id, profile })
    }).catch(() => {
      if (!cancelled) setDetail({ id, profile: null })
    })
    return () => { cancelled = true }
  }, [id, known, existing, data])
  const p = existing ?? (detail?.id === id ? detail?.profile : null)
  if (!p && known && detail?.id !== id)
    return <Page title="Peer profile"><p role="status">Loading profile…</p></Page>
  if (!p)
    return (
      <Page title="Peer profile">
        <Empty>
          Profile unavailable<Go to="/app/peers">Find peers</Go>
        </Empty>
      </Page>
    )
  const m = match(current(data), p),
    programme = params.get('programme') || undefined
  return (
    <Page title="Peer profile" actions={<Safety peer={p} context="Peer Profile" />}>
      <Link
        to={programme ? '/app/peers?programme=' + programme : '/app/peers'}
        className="row text-sm"
      >
        <ArrowLeft size={16} />
        Back
      </Link>
      <div className="panel strong md:p-8 gap-6">
        <div className="between">
          <div className="row gap-6">
            <Avatar person={p} size={96} />
            <div className="field">
              <h2 className="display">{p.name}</h2>
              <p>
                {p.school} · {p.course} · {p.year}
              </p>
              <small>
                Preferred language: {p.language} · {p.format}
              </small>
            </div>
          </div>
          <div className="field items-start">
            <Connect peer={p} programme={programme} />
            {active(data, p.id)?.status !== 'Accepted' && (
              <small className="row gap-1">
                <Lock size={15} />
                Messaging unlocks after acceptance.
              </small>
            )}
          </div>
        </div>
      </div>
      <div className="two">
        <div className="panel">
          <h2>Biography</h2>
          <p className="max-w-prose">{p.bio}</p>
        </div>
        <div className="panel bg-primary-soft">
          <h2 className="row">
            <Handshake />
            Why you are compatible
          </h2>
          <p>
            {m.teaches.length || m.learns.length
              ? m.reasons
              : 'No complementary subjects listed. Edit your learning profile to see matches.'}
          </p>
        </div>
      </div>
      <div className="three">
        {['Teaching subjects', 'Learning interests'].map((s, i) => (
          <div className="panel" key={s}>
            <h2>{s}</h2>
            {p.subjects
              .filter((t) => t.role === (i ? 'Want to learn' : 'Can teach'))
              .map((t) => (
                <div key={t.name} className="between soft">
                  <b>{t.name}</b>
                  <span className="tag">{t.level}</span>
                </div>
              ))}
          </div>
        ))}
        <div className="panel">
          <h2>Shared subjects &amp; availability</h2>
          <p>
            {[...m.teaches, ...m.learns].map((t) => t.name).join(' ↔ ') || 'No shared subjects'}
          </p>
          <p>{m.time || 'No shared times listed'}</p>
        </div>
      </div>
    </Page>
  )
}
export function Requests() {
  const data = useData(),
    [params, set] = useSearchParams(),
    sent = params.get('tab') === 'me'
  const rows = connections(data).filter((r) => visible(data).some((p) => p.id === r.peer))
  const tabs = [
    'Received requests (' + rows.filter((r) => r.sender === 'peer').length + ')',
    'Sent requests (' + rows.filter((r) => r.sender === 'me').length + ')',
  ]
  const list = rows.filter((r) => r.sender === (sent ? 'me' : 'peer'))
  return (
    <Page
      title="Connection requests"
      description="Review incoming study invitations and track your sent requests."
      actions={
        <Go primary to="/app/peers">
          Find peers
        </Go>
      }
      compact
    >
      <Tabs
        label="Requests"
        items={tabs}
        value={tabs[+sent]}
        onChange={(s) => set({ tab: s === tabs[1] ? 'me' : 'peer' })}
      />
      {list.map((r) => {
        const p = visible(data).find((p) => p.id === r.peer)!
        return (
          <article key={r.id} className="panel md:flex-row md:items-start">
            <Avatar person={p} />
            <div className="flex-1 field gap-2">
              <div className="row">
                <h2 className="heading">{p.name}</h2>
                <span
                  className={
                    'tag ' +
                    (r.status === 'Accepted'
                      ? 'tag-success'
                      : r.status === 'Pending'
                        ? 'tag-warning'
                        : r.status === 'Declined'
                          ? 'tag-danger'
                          : '')
                  }
                >
                  {r.status}
                </span>
              </div>
              <small>Subject: {r.subject}</small>
              <p className="max-w-prose">“{r.text}”</p>
              <small>
                {sent ? 'Sent' : 'Received'} {dateLabel(r.date)}
              </small>
            </div>
            <RequestActions request={r} />
          </article>
        )
      })}
      {!list.length && <Empty>No {sent ? 'sent' : 'received'} requests yet.</Empty>}
      <div className="panel between md:flex-row">
        <div className="field">
          <h2>Looking for more study partners?</h2>
          <p>Browse peers by subject, proficiency level, and shared weekly availability.</p>
        </div>
        <Go to="/app/peers">Find peers</Go>
      </div>
    </Page>
  )
}
const GROUP_WINDOW = 5 * 60 * 1000
const dayOf = (iso: string) => iso.slice(0, 10)
const startOfDay = (date: Date) =>
  new Date(date.getFullYear(), date.getMonth(), date.getDate()).getTime()
const timeOf = (iso: string) =>
  new Date(iso).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' })
function dayLabel(iso: string) {
  const date = new Date(iso),
    now = new Date(),
    days = Math.round((startOfDay(now) - startOfDay(date)) / 86_400_000)
  if (days === 0) return 'Today'
  if (days === 1) return 'Yesterday'
  return date.toLocaleDateString(
    'en-US',
    date.getFullYear() === now.getFullYear()
      ? { weekday: 'short', day: 'numeric', month: 'short' }
      : { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric' },
  )
}
/** Absolute label for a bubble; the visible caption carries only the clock time. */
const stamp = (iso: string) => dayLabel(iso) + ' · ' + timeOf(iso)
function listStamp(iso?: string) {
  if (!iso) return ''
  const date = new Date(iso),
    now = new Date()
  if (date.toDateString() === now.toDateString()) return timeOf(iso)
  const yesterday = new Date(now)
  yesterday.setDate(now.getDate() - 1)
  if (date.toDateString() === yesterday.toDateString()) return 'Yesterday'
  return date.toLocaleDateString('en-US', { day: 'numeric', month: 'short' })
}
/**
 * An earlier page and the snapshot overlap: the snapshot always holds the newest
 * messages, so a reload can bring back rows the reader already paged in.
 */
function mergeMessages(pages: Message[], latest: Message[]): Message[] {
  const seen = new Set<string>()
  const merged: Message[] = []
  for (const message of [...pages, ...latest]) {
    const key = message.id ?? message.createdAt + '|' + (message.fromMe ? 1 : 0) + '|' + message.text
    if (seen.has(key)) continue
    seen.add(key)
    merged.push(message)
  }
  return merged
}
export function Messages() {
  const data = useData(),
    [params, set] = useSearchParams(),
    [query, search] = useState('')
  const peers = visible(data)
  const messages = data.messages.filter((m) => m.owner === data.session)
  const accepted = connections(data).filter((r) => r.status === 'Accepted')
  // One inbox row per accepted connection: the connection carries the subject,
  // the conversation carries recency and unread.
  const inbox = accepted
    .map((request) => ({ request, peer: peers.find((p) => p.id === request.peer) }))
    .filter((item): item is { request: Request; peer: Profile } => Boolean(item.peer))
    .map((item) => ({
      ...item,
      conversation: data.conversations.find((c) => c.peer === item.peer.id),
    }))
    .sort((a, b) => {
      const left = a.conversation?.lastMessageAt ?? '',
        right = b.conversation?.lastMessageAt ?? ''
      return right.localeCompare(left) || a.peer.name.localeCompare(b.peer.name)
    })
  const currentId = params.get('peer')
  const row =
    inbox.find((item) => item.peer.id === currentId) ?? (!currentId ? inbox[0] : undefined)
  const peer = row?.peer
  const peerId = peer?.id
  // Pages are tagged with the conversation they belong to, so switching threads
  // starts clean without an effect that resets state.
  const [pages, setPages] = useState<{ peer?: string; items: Message[]; exhausted: boolean }>({
    items: [],
    exhausted: false,
  })
  const [paging, setPaging] = useState(false)
  const [draft, setDraft] = useState('')
  const [sending, setSending] = useState(false)
  const [pendingNew, setPendingNew] = useState(false)
  const older = pages.peer === peerId ? pages.items : []
  const exhausted = pages.peer === peerId && pages.exhausted
  const thread = peerId ? mergeMessages(older, messages).filter((m) => m.peer === peerId) : []
  const oldest = thread[0]
  const first = oldest?.createdAt
  const canPage = Boolean(first) && !exhausted && !paging && thread.length >= MESSAGE_PAGE
  const logRef = useRef<HTMLDivElement>(null)
  const composerRef = useRef<HTMLTextAreaElement>(null)
  // Whether a new message may move the view.
  const atBottom = useRef(true)
  const lastId = thread.at(-1)?.id ?? ''
  const lastFromMe = thread.at(-1)?.fromMe ?? false
  // The unread count at the moment the thread opened, so the "Unread messages"
  // divider survives the mark-as-read call that clears the badge.
  const [baseline, setBaseline] = useState<{ peer?: string; count: number }>(() => ({
    peer: inbox[0]?.peer.id,
    count: inbox[0]?.conversation?.unread ?? 0,
  }))
  const scrollToEnd = () => {
    const box = logRef.current
    if (!box) return
    box.scrollTop = box.scrollHeight
    atBottom.current = true
    setPendingNew(false)
  }
  const loadEarlier = async () => {
    if (!peerId || !first) return
    const box = logRef.current
    const before = box?.scrollHeight ?? 0
    setPaging(true)
    try {
      const page = await client.history(peerId, first, oldest?.id)
      setPages((current) => {
        const mine = current.peer === peerId ? current.items : []
        return {
          peer: peerId,
          // A short page means the conversation has no older messages left.
          exhausted: page.length < MESSAGE_PAGE,
          items: mergeMessages(
            page.filter((m) => !mine.some((o) => sameMessage(o, m))),
            mine,
          ),
        }
      })
      // Prepending pushes the text down; give the reader back the height the new
      // page added so their place in the thread does not move.
      if (box)
        requestAnimationFrame(() => {
          box.scrollTop += box.scrollHeight - before
        })
    } catch {
      /* client.history already reported the failure */
    } finally {
      setPaging(false)
    }
  }
  // Follow the conversation only when the reader is already at the bottom, and
  // clear the unread marker once the newest message has been seen.
  useEffect(() => {
    if (!peerId) return
    if (!lastId || lastFromMe || atBottom.current) {
      scrollToEnd()
      if (lastId && !lastFromMe) void client.markRead(peerId)
      return
    }
    setPendingNew(true)
  }, [peerId, lastId, lastFromMe])
  // Keep the composer one line tall until the text needs more room.
  useEffect(() => {
    const box = composerRef.current
    if (!box) return
    box.style.height = 'auto'
    box.style.height = Math.min(box.scrollHeight, 132) + 'px'
  }, [draft, peerId])
  const send = async (event: FormEvent) => {
    event.preventDefault()
    const text = draft.trim()
    if (!peerId || !text || sending) return
    setSending(true)
    const ok = await client.send(peerId, text)
    setSending(false)
    if (ok) {
      setDraft('')
      scrollToEnd()
      composerRef.current?.focus()
    }
  }
  // Anchor the divider on the first unread message *from the peer*; the unread
  // count includes only their messages, so a reply of mine must not swallow it.
  const dividerIndex = (() => {
    if (baseline.peer !== peerId || baseline.count <= 0) return -1
    let seen = 0
    for (let i = thread.length - 1; i >= 0; i -= 1) {
      if (thread[i].fromMe) continue
      seen += 1
      if (seen === baseline.count) return i
    }
    return 0
  })()
  const visibleRows = inbox.filter((item) =>
    item.peer.name.toLowerCase().includes(query.trim().toLowerCase()),
  )
  return (
    <Page
      title="Messages"
      description="Text messaging with accepted study connections only."
      actions={null}
      compact
      fill
    >
      <section
        aria-label="Messages workspace"
        className="flex min-h-0 flex-1 overflow-hidden rounded-xl border-2 border-ink bg-surface"
      >
        <div
          className={
            'min-h-0 w-full flex-col border-line lg:flex lg:w-80 lg:shrink-0 lg:border-r ' +
            (currentId && peer ? 'hidden lg:flex' : 'flex')
          }
        >
          <div className="shrink-0 border-b border-line p-3">
            <SearchBox value={query} set={search} label="Search conversations" />
          </div>
          <ul
            aria-label="Conversations"
            className="min-h-0 flex-1 overflow-y-auto overscroll-contain"
          >
            {visibleRows.map((item) => {
              const last = messages.filter((m) => m.peer === item.peer.id).at(-1)
              const count = item.conversation?.unread ?? 0
              const selected = item.peer.id === peerId
              return (
                <li key={item.request.id} className="border-b border-line last:border-b-0">
                  <button
                    type="button"
                    aria-current={selected ? 'page' : undefined}
                    className={
                      'flex w-full gap-3 p-3 text-left hover:bg-container ' +
                      (selected ? 'bg-primary-soft' : '')
                    }
                    onClick={() => {
                      setBaseline({ peer: item.peer.id, count })
                      set({ peer: item.peer.id })
                    }}
                  >
                    <Avatar person={item.peer} size={44} />
                    <span className="field min-w-0 flex-1">
                      <span className="flex items-baseline justify-between gap-2">
                        <b className="truncate">{item.peer.name}</b>
                        <small className="shrink-0">{listStamp(last?.createdAt)}</small>
                      </span>
                      <small className="truncate">{item.request.subject}</small>
                      <span className="flex items-center gap-2">
                        <small
                          className={
                            'line-clamp-2 min-w-0 flex-1 ' +
                            (count ? 'font-semibold text-ink' : '')
                          }
                        >
                          {last
                            ? (last.fromMe ? 'You: ' : 'Peer: ') + last.text
                            : 'Start a conversation'}
                        </small>
                        {count > 0 && (
                          <span className="tag bg-primary text-white">
                            {count > 9 ? '9+' : count}
                            <span className="sr-only"> unread</span>
                          </span>
                        )}
                      </span>
                    </span>
                  </button>
                </li>
              )
            })}
          </ul>
          {!accepted.length && (
            <Empty>
              No accepted connections<Go to="/app/requests">Check requests</Go>
            </Empty>
          )}
          {accepted.length > 0 && !visibleRows.length && (
            <p className="p-4">No conversations match “{query.trim()}”.</p>
          )}
        </div>
        {peer && row ? (
          <div
            className={
              'relative min-h-0 min-w-0 flex-1 flex-col ' +
              (currentId ? 'flex' : 'hidden lg:flex')
            }
          >
            <header className="shrink-0 border-b border-line bg-surface p-2.5 sm:p-3">
              <div className="flex items-center justify-between gap-2">
                <div className="flex min-w-0 items-center gap-2">
                  <button
                    aria-label="Back to inbox"
                    className="p-2 lg:hidden"
                    onClick={() => set({})}
                  >
                    <ArrowLeft />
                  </button>
                  <Avatar person={peer} size={36} />
                  <div className="field min-w-0">
                    <Link to={'/app/peers/' + peerId} className="truncate text-ink">
                      {peer.name}
                    </Link>
                    <small className="truncate">
                      {row.request.subject} · Accepted connection
                    </small>
                  </div>
                </div>
                <Safety peer={peer} context="Peer Messages" compact />
              </div>
            </header>
            <div
              ref={logRef}
              role="log"
              aria-label={'Conversation with ' + peer.name}
              aria-live="polite"
              // Focusable so keyboard and switch users can scroll the history.
              tabIndex={0}
              onScroll={(event) => {
                const box = event.currentTarget
                atBottom.current = box.scrollHeight - box.scrollTop - box.clientHeight < 64
                if (atBottom.current && pendingNew) setPendingNew(false)
              }}
              className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-3 py-4 [overflow-anchor:none] md:px-6"
            >
              {canPage && (
                <div className="mb-4 flex justify-center">
                  <Button onClick={loadEarlier} disabled={paging} aria-busy={paging}>
                    {paging ? 'Loading earlier messages…' : 'Load earlier messages'}
                  </Button>
                </div>
              )}
              {!thread.length && (
                <div className="mx-auto flex max-w-sm flex-col items-center gap-2 py-8 text-center">
                  <Handshake className="text-primary" aria-hidden="true" />
                  <b>Say hello to {firstName(peer.name)}</b>
                  <p>
                    You connected over {row.request.subject}. Agree a time, a topic, or what you
                    want to cover first.
                  </p>
                </div>
              )}
              {thread.map((m, i) => {
                const previous = thread[i - 1],
                  next = thread[i + 1]
                const newDay = !previous || dayOf(previous.createdAt) !== dayOf(m.createdAt)
                const sameGroup =
                  Boolean(previous) &&
                  !newDay &&
                  previous.fromMe === m.fromMe &&
                  new Date(m.createdAt).getTime() - new Date(previous.createdAt).getTime() <
                    GROUP_WINDOW
                const endsGroup =
                  !next ||
                  next.fromMe !== m.fromMe ||
                  dayOf(next.createdAt) !== dayOf(m.createdAt) ||
                  new Date(next.createdAt).getTime() - new Date(m.createdAt).getTime() >=
                    GROUP_WINDOW
                return (
                  <div key={m.id ?? i}>
                    {newDay && (
                      <p
                        role="separator"
                        aria-label={dayLabel(m.createdAt)}
                        className="my-4 text-center text-[11px] font-semibold uppercase tracking-wide text-muted"
                      >
                        {dayLabel(m.createdAt)}
                      </p>
                    )}
                    {i === dividerIndex && (
                      <p
                        role="separator"
                        aria-label="Unread messages"
                        className="my-4 flex items-center gap-2 text-[11px] font-semibold uppercase tracking-wide text-primary"
                      >
                        <span className="h-px flex-1 bg-primary" aria-hidden="true" />
                        Unread messages
                        <span className="h-px flex-1 bg-primary" aria-hidden="true" />
                      </p>
                    )}
                    <div
                      className={
                        'flex flex-col ' +
                        (m.fromMe ? 'items-end ' : 'items-start ') +
                        (sameGroup ? 'mt-1' : 'mt-4')
                      }
                    >
                      <div
                        className={
                          'max-w-[85%] whitespace-pre-wrap break-words rounded-lg px-4 py-2.5 md:max-w-[75%] ' +
                          (m.fromMe
                            ? 'bg-primary text-white border-2 border-ink'
                            : 'bg-surface border border-line')
                        }
                      >
                        {m.text}
                      </div>
                      {endsGroup && (
                        <small className="mt-1" title={stamp(m.createdAt)}>
                          {m.fromMe ? 'You' : firstName(peer.name)} ·{' '}
                          {m.time || timeOf(m.createdAt)}
                        </small>
                      )}
                    </div>
                  </div>
                )
              })}
            </div>
            {pendingNew && (
              <button
                type="button"
                onClick={scrollToEnd}
                className="pill solid absolute bottom-24 left-1/2 -translate-x-1/2 shadow-lg"
              >
                New messages <ArrowDown size={16} aria-hidden="true" />
              </button>
            )}
            <form
              key={peerId}
              className="shrink-0 border-t border-line bg-surface p-3 [padding-bottom:max(0.75rem,env(safe-area-inset-bottom))]"
              onSubmit={send}
            >
              <div className="flex items-end gap-2">
                <div className="min-w-0 flex-1">
                  <Field label="Write a message">
                    <textarea
                      ref={composerRef}
                      name="message"
                      rows={1}
                      required
                      maxLength={1000}
                      placeholder="Type your message"
                      value={draft}
                      onChange={(e) => setDraft(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter' && !e.shiftKey) {
                          e.preventDefault()
                          e.currentTarget.form?.requestSubmit()
                        }
                      }}
                      className="resize-none overflow-y-auto"
                    />
                  </Field>
                </div>
                <Button type="submit" primary disabled={!draft.trim() || sending}>
                  Send <Send size={16} aria-hidden="true" />
                </Button>
              </div>
            </form>
          </div>
        ) : (
          <div className="hidden min-h-0 flex-1 flex-col items-center justify-center gap-2 p-6 text-center lg:flex">
            <MessageSquare className="text-primary" aria-hidden="true" />
            <b>Select a conversation</b>
            <p>Messaging opens once a study connection accepts your request.</p>
            <Go to="/app/peers">Find peers</Go>
          </div>
        )}
      </section>
    </Page>
  )
}
