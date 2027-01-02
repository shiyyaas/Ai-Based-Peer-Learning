import { useState, useRef, useEffect } from 'react'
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
} from 'lucide-react'
import { Page } from '../layouts'
import { Avatar, Go, Button, Modal, Confirm, Field, Select, SearchBox, Empty, Tabs } from '../ui'
import { client, current, connections, useData, active, visible, searchPeers, fetchPeer } from '../services/client'
import {
  firstName,
  dateLabel,
  today,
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
    [directory, setDirectory] = useState<{ items: Profile[]; total: number; truncated: boolean }>({
      items: [], total: 0, truncated: false,
    }),
    [loading, setLoading] = useState(true),
    [error, setError] = useState('')
  const change = (key: keyof typeof initial) => (v: string) => set({ ...filters, [key]: v })
  useEffect(() => {
    let cancelled = false
    setLoading(true)
    setError('')
    const { query, ...otherFilters } = applied
    searchPeers({
      ...otherFilters, q: query.trim().slice(0, 80),
      mode: ['all', 'mutual', 'helper', 'help'][modes.indexOf(mode)],
      programme: programme ?? '',
    }, page * peerPageSize, peerPageSize).then((result) => {
      if (!cancelled) setDirectory(result)
    }).catch(() => {
      if (!cancelled) setError('Could not load peers. Try applying the filters again.')
    }).finally(() => {
      if (!cancelled) setLoading(false)
    })
    return () => { cancelled = true }
  }, [applied, mode, page, programme, data])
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
function Safety({ peer, context }: { peer: Profile; context: string }) {
  const [dialog, set] = useState(''),
    navigate = useNavigate()
  const close = () => set('')
  return (
    <div className="row">
      <Button onClick={() => set('Block')}>
        <Ban size={16} />
        Block
      </Button>
      <Button onClick={() => set('Report')}>
        <Flag size={16} />
        Report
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
export function PeerProfile() {
  const { id } = useParams(),
    data = useData(),
    existing = visible(data).find((p) => p.id === id)
  const [params] = useSearchParams()
  const [detail, setDetail] = useState<{ id: string; profile: Profile | null } | null>(null)
  useEffect(() => {
    if (!id || existing) return
    let cancelled = false
    setDetail(null)
    fetchPeer(id).then((profile) => {
      if (!cancelled) setDetail({ id, profile })
    }).catch(() => {
      if (!cancelled) setDetail({ id, profile: null })
    })
    return () => { cancelled = true }
  }, [id, existing, data])
  const p = existing ?? (detail?.id === id ? detail?.profile : null)
  if (!p && id && detail?.id !== id)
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
export function Messages() {
  const data = useData(),
    [params, set] = useSearchParams(),
    [query, search] = useState('')
  const list = connections(data).filter(
    (r) => r.status === 'Accepted' && visible(data).some((p) => p.id === r.peer),
  )
  const currentId = params.get('peer'),
    r = list.find((r) => r.peer === currentId) ?? (!currentId ? list[0] : undefined)
  const peers = visible(data)
  const peer = peers.find((p) => p.id === r?.peer)
  const messages = data.messages.filter((m) => m.owner === data.session)
  // Pages are tagged with the conversation they belong to, so switching threads
  // starts clean without an effect that resets state.
  const [pages, setPages] = useState<{ peer?: string; items: Message[]; exhausted: boolean }>({
    items: [],
    exhausted: false,
  })
  const [paging, setPaging] = useState(false)
  const older = pages.peer === peer?.id ? pages.items : []
  const exhausted = pages.peer === peer?.id && pages.exhausted
  const thread = [
    ...older.filter((m) => m.peer === peer?.id),
    ...messages.filter((m) => m.peer === peer?.id),
  ]
  const oldest = thread[0]
  const first = oldest?.createdAt
  const canPage = Boolean(first) && !exhausted && !paging && thread.length >= MESSAGE_PAGE
  const loadEarlier = async () => {
    if (!peer || !first) return
    const box = threadBox.current
    const before = box?.scrollHeight ?? 0
    setPaging(true)
    try {
      const page = await client.history(peer.id, first, oldest?.id)
      setPages((current) => {
        const mine = current.peer === peer.id ? current.items : []
        return {
          peer: peer.id,
          // A short page means the conversation has no older messages left.
          exhausted: page.length < MESSAGE_PAGE,
          items: [...page.filter((m) => !mine.some((o) => sameMessage(o, m))), ...mine],
        }
      })
      // Prepending pushes the text down; give the reader back the height the
      // new page added so their place in the thread does not move.
      if (box) requestAnimationFrame(() => {
        box.scrollTop += box.scrollHeight - before
      })
    } catch {
      /* client.history already reported the failure */
    } finally {
      setPaging(false)
    }
  }
  // Only a newly arrived message should pull the view to the bottom; loading
  // an earlier page must leave the reader where they were.
  const newest = messages.filter((m) => m.peer === peer?.id).length
  const box = useRef<HTMLDivElement>(null)
  const threadBox = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (box.current) box.current.scrollTop = box.current.scrollHeight
  }, [newest, peer])
  return (
    <Page
      title="Messages"
      description="Text messaging with accepted study connections only."
      actions={null}
      compact
    >
      <section className="grid lg:grid-cols-3 strong rounded-xl overflow-hidden bg-surface lg:min-h-[640px]">
        <div
          className={(currentId && peer ? 'hidden lg:block ' : '') + 'min-w-0 border-r border-line'}
        >
          <div className="p-4">
            <SearchBox value={query} set={search} label="Search conversations" />
          </div>
          {list
            .filter((r) =>
              peers
                .find((p) => p.id === r.peer)
                ?.name.toLowerCase()
                .includes(query.toLowerCase()),
            )
            .map((r) => {
              const p = peers.find((p) => p.id === r.peer)!,
                last = messages.filter((m) => m.peer === p.id).at(-1)
              return (
                <button
                  key={r.id}
                  className={
                    'flex gap-3 text-left w-full p-4 border-t border-line ' +
                    (peer === p ? 'bg-primary-soft' : 'hover:bg-container')
                  }
                  onClick={() => set({ peer: p.id })}
                >
                  <Avatar person={p} size={44} />
                  <span className="field flex-1">
                    <span className="between">
                      <b>{p.name}</b>
                      <small>{last?.time}</small>
                    </span>
                    <small>{r.subject}</small>
                    <small className="line-clamp-2">{last?.text || 'Start a conversation'}</small>
                  </span>
                </button>
              )
            })}
          {!list.length ? (
            <Empty>
              No accepted connections<Go to="/app/requests">Check requests</Go>
            </Empty>
          ) : (
            !list.some((r) =>
              peers
                .find((p) => p.id === r.peer)
                ?.name.toLowerCase()
                .includes(query.toLowerCase()),
            ) && <p className="p-4">No conversations found.</p>
          )}
        </div>
        {peer && r ? (
          <div
            className={
              (currentId ? '' : 'hidden lg:flex ') +
              'lg:col-span-2 flex flex-col bg-background min-w-0'
            }
          >
            <header className="between bg-surface p-4 border-b border-line">
              <div className="row">
                <button
                  aria-label="Back to inbox"
                  className="lg:hidden p-2"
                  onClick={() => set({})}
                >
                  <ArrowLeft />
                </button>
                <Avatar person={peer} size={44} />
                <div className="field">
                  <Link to={'/app/peers/' + peer.id} className="text-ink">
                    {peer.name}
                  </Link>
                  <small>{r.subject} · Accepted connection</small>
                </div>
              </div>
              <Safety peer={peer} context="Peer Messages" />
            </header>
            <div
              className="flex-1 p-4 md:p-6 stack gap-4 overflow-auto max-h-[60dvh] min-h-64"
              ref={(node) => {
                box.current = node
                threadBox.current = node
              }}
              aria-live="polite"
            >
              <small className="text-center">{dateLabel(today())}</small>
              {canPage && (
                <Button onClick={loadEarlier} disabled={paging}>
                  {paging ? 'Loading earlier messages…' : 'Load earlier messages'}
                </Button>
              )}
              {thread.map((m, i) => (
                <div
                  className={'field max-w-lg ' + (m.fromMe ? 'self-end items-end' : 'self-start')}
                  key={i}
                >
                  <div
                    className={
                      'rounded-lg p-4 ' +
                      (m.fromMe
                        ? 'bg-primary text-white border-2 border-ink'
                        : 'bg-surface border border-line')
                    }
                  >
                    {m.text}
                  </div>
                  <small>
                    {m.fromMe ? 'You' : firstName(peer.name)} · {m.time}
                  </small>
                </div>
              ))}
              {!thread.length && <p>Start your first conversation with {peer.name}.</p>}
            </div>
            <form
              key={peer.id}
              className="outlined flex items-end gap-2 bg-surface p-4 border-t border-line"
              onSubmit={async (e) => {
                e.preventDefault()
                const form = e.currentTarget
                const text = String(new FormData(form).get('message'))
                if (await client.send(peer.id, text)) form.reset()
              }}
            >
              <div className="flex-1 min-w-0">
                <Field label="Write a message">
                  <input name="message" required maxLength={1000} placeholder="Type your message" />
                </Field>
              </div>
              <Button type="submit" primary>
                Send <Send size={16} />
              </Button>
            </form>
          </div>
        ) : (
          <div className="lg:col-span-2 p-6">
            <p>Select an accepted connection to start messaging.</p>
          </div>
        )}
      </section>
    </Page>
  )
}
