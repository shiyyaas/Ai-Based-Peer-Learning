import { useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { Plus, ArrowLeft } from 'lucide-react'
import { Page } from '../layouts'
import { Button, Go, Field, Select, SearchBox, Empty, Confirm, Modal, Tabs } from '../ui'
import { client, useData, validateRecord, directory } from '../services/client'
import {
  type RecordEntry,
  type Report,
  type Kind,
  type Status,
  blankRecord,
  kinds,
  statuses,
  types,
  studyLevels,
  qualifications,
  dateLabel,
  feeLabel,
} from '../model'

const catalogue = '/admin/catalogue',
  reports = '/admin/reports'
const create = (k: Kind) => catalogue + '/new?kind=' + encodeURIComponent(k)
const route = (r: RecordEntry) => catalogue + '/' + r.id
const pending = (r: Report) => r.status === 'Pending' || r.status === 'In Review'
const name = (r: Report) =>
  directory(client.snapshot()).find((p) => p.id === r.peer)?.name ?? 'Deleted account'
function StatusTag({ status }: { status: string }) {
  return (
    <span
      className={
        'tag ' +
        (status === 'Verified'
          ? 'tag-success'
          : status === 'Expired'
            ? 'tag-danger'
            : status.includes('Pending')
              ? 'tag-warning'
              : '')
      }
    >
      {status}
    </span>
  )
}
export function AdminDashboard() {
  const data = useData(),
    queue = data.records.filter((r) => ['Pending Review', 'Expired'].includes(r.status)),
    open = data.reports.filter(pending)
  const metrics = [
    'Total institutions',
    'Programme offerings',
    'Verified records',
    'Records awaiting review',
    'Expired records',
    'Pending user reports',
  ]
  const counts = [
    ...kinds.slice(0, 2).map((k) => data.records.filter((r) => r.kind === k).length),
    ...(['Verified', 'Pending Review', 'Expired'] as const).map(
      (s) => data.records.filter((r) => r.status === s).length,
    ),
    open.length,
  ]
  return (
    <Page
      title="Administration overview"
      description="Demo catalogue verification status and peer moderation queue."
      actions={
        <div className="row">
          <Go to={create(kinds[0])}>
            <Plus size={16} />
            Add institution
          </Go>
          <Go primary to={create(kinds[1])}>
            <Plus size={16} />
            Add programme
          </Go>
        </div>
      }
    >
      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {metrics.map((s, i) => (
          <article key={s} className="panel gap-1">
            <small>{s}</small>
            <h2 className={'display ' + (i === 2 ? 'text-success' : i === 5 ? 'text-danger' : '')}>
              {counts[i]}
            </h2>
          </article>
        ))}
      </div>
      <div className="two">
        <section className="panel">
          <h2>Catalogue records requiring attention</h2>
          <Link
            to={
              catalogue +
              '?status=Pending+Review&kind=' +
              encodeURIComponent(queue.find((r) => r.status === 'Pending Review')?.kind ?? kinds[0])
            }
          >
            Review pending records
          </Link>
          {queue.slice(0, 3).map((r) => (
            <Link key={r.id} to={route(r)} className="soft between text-ink">
              <div className="field">
                <b>{r.name}</b>
                <small>
                  {r.location} · {r.source}
                </small>
              </div>
              <StatusTag status={r.status} />
            </Link>
          ))}
          {!queue.length && <p>No records to review.</p>}
        </section>
        <section className="panel">
          <h2>Pending moderation reports</h2>
          <Link to={reports}>View reports</Link>
          {open.slice(0, 3).map((r) => (
            <Link to={reports + '?id=' + r.id} className="soft between text-ink" key={r.id}>
              <div className="field">
                <b>
                  Report #{r.id} · {r.category}
                </b>
                <small>
                  Reported in {r.context} · {dateLabel(r.date)}
                </small>
              </div>
              <StatusTag status={r.status} />
            </Link>
          ))}
          {!open.length && <p>No pending reports.</p>}
        </section>
      </div>
      <section className="panel">
        <h2>Recent verification activity</h2>
        <div className="three">
          {data.records
            .filter((r) => r.verified)
            .sort((a, b) => b.verified.localeCompare(a.verified))
            .slice(0, 3)
            .map((r) => (
              <Link to={route(r)} key={r.id} className="soft field text-ink">
                <small>
                  {r.status} · {dateLabel(r.verified)}
                </small>
                {r.name}
              </Link>
            ))}
        </div>
      </section>
    </Page>
  )
}
const sorts = ['Last verified', 'Name (A–Z)', 'Status']
export function Catalogue() {
  const data = useData(),
    [params, setParams] = useSearchParams(),
    [query, search] = useState(''),
    [district, location] = useState(''),
    [year, setYear] = useState(''),
    [sort, order] = useState(sorts[0])
  const kind = kinds.find((k) => k === params.get('kind')) ?? kinds[0],
    status = params.get('status') ?? ''
  const [selected, select] = useState<RecordEntry>(),
    [action, choose] = useState('')
  const close = () => {
    select(undefined)
    choose('')
  }
  const rows = data.records
    .filter(
      (r) =>
        r.kind === kind &&
        (!status || r.status === status) &&
        (!district || r.location.includes(district)) &&
        (!year || r.year === year) &&
        [r.name, r.location, r.source].join(' ').toLowerCase().includes(query.toLowerCase()),
    )
    .sort((a, b) =>
      sort === sorts[0]
        ? b.verified.localeCompare(a.verified)
        : sort === sorts[1]
          ? a.name.localeCompare(b.name)
          : a.status.localeCompare(b.status),
    )
  const districts = [
    ...new Set(data.records.map((r) => r.location.split(', ').at(-1)!).filter(Boolean)),
  ]
  return (
    <Page
      title="Catalogue management"
      description="Review, update and expire sample institutions, programmes, and information sources."
      actions={
        <Go primary to={create(kind)}>
          <Plus size={16} />
          Add record
        </Go>
      }
      compact
    >
      <div className="panel gap-5">
        <div className="between">
          <Tabs
            items={kinds}
            value={kind}
            onChange={(k) => setParams({ kind: k })}
            label="Record type"
          />
          <div className="w-full xl:max-w-sm">
            <SearchBox label="Search records" value={query} set={search} />
          </div>
        </div>
        <div className="rule grid sm:grid-cols-2 lg:grid-cols-4 items-end gap-3">
          <Select
            label="District"
            options={districts}
            value={district}
            set={location}
            empty="All districts"
          />
          <Select
            label="Academic year"
            options={[...new Set(data.records.map((r) => r.year))]}
            value={year}
            set={setYear}
            empty="All years"
          />
          <Select
            label="Status"
            options={statuses}
            empty="All statuses"
            value={status}
            set={(s) => setParams({ kind, status: s })}
          />
          <Select label="Sort" options={sorts} value={sort} set={order} />
        </div>
      </div>
      {rows.length ? (
        <div className="rounded-xl border border-line overflow-hidden bg-surface">
          <table className="w-full text-left text-sm table-fixed">
            <thead className="hidden xl:table-header-group">
              <tr className="bg-background text-muted">
                {[
                  'Institution / Programme',
                  'Location',
                  'Academic year',
                  'Source',
                  'Last verified',
                  'Status',
                  'Actions',
                ].map((s, i) => (
                  <th className={'p-3 ' + (i === 0 || i === 6 ? 'w-1/5' : '')} key={s}>
                    {s}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="block xl:table-row-group">
              {rows.map((r) => (
                <tr
                  className="grid sm:grid-cols-2 xl:table-row border-t border-line p-3"
                  key={r.id}
                >
                  {[
                    <b>{r.name}</b>,
                    r.location || '—',
                    r.year,
                    r.source || '—',
                    r.verified ? dateLabel(r.verified) : 'Not yet verified',
                    <StatusTag status={r.status} />,
                    <div className="row gap-2">
                      <button
                        className="quiet"
                        onClick={() => {
                          select(r)
                          choose('View')
                        }}
                      >
                        View
                      </button>
                      <Link className="quiet" to={route(r)}>
                        Edit
                      </Link>
                      {r.status === 'Pending Review' && (
                        <button
                          className="quiet"
                          onClick={() => {
                            select(r)
                            choose('Verify')
                          }}
                        >
                          Verify
                        </button>
                      )}
                      {r.status === 'Verified' && (
                        <button
                          className="quiet text-danger"
                          onClick={() => {
                            select(r)
                            choose('Expire')
                          }}
                        >
                          Expire
                        </button>
                      )}
                    </div>,
                  ].map((value, i) => (
                    <td key={i} className="block xl:table-cell p-2 xl:p-3">
                      <small className="block xl:hidden">
                        {
                          [
                            'Name',
                            'Location',
                            'Academic year',
                            'Source',
                            'Last verified',
                            'Status',
                            'Actions',
                          ][i]
                        }
                      </small>
                      {value}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <Empty>
          No matching records.
          <Button
            onClick={() => {
              search('')
              location('')
              setYear('')
              setParams({ kind })
            }}
          >
            Clear filters
          </Button>
        </Empty>
      )}
      {selected &&
        (action === 'View' ? (
          <Modal title={selected.name} close={close}>
            <StatusTag status={selected.status} />
            <p>
              {selected.location} · {selected.year}
            </p>
            <p>
              {selected.source} · {selected.url}
            </p>
            <p>{selected.description}</p>
            {selected.institution && (
              <p>
                {selected.qualification} · {selected.subjects} · {selected.marks}%
              </p>
            )}
            <Go to={route(selected)}>Edit record</Go>
          </Modal>
        ) : (
          <Confirm
            title={action + ' record'}
            text={action + ' ' + selected.name + '? This changes the demo catalogue.'}
            close={close}
            action={() =>
              client.transition(selected.id, action === 'Verify' ? 'verify' : 'expire')
            }
          />
        ))}
    </Page>
  )
}
export function Editor() {
  const data = useData(),
    { id } = useParams(),
    [params] = useSearchParams(),
    navigate = useNavigate()
  const record = data.records.find((r) => r.id === id),
    kind = kinds.find((k) => k === params.get('kind')) ?? kinds[0]
  const [r, set] = useState(record ?? blankRecord(kind)),
    [error, issue] = useState(''),
    [confirm, ask] = useState<Status>()
  const isProgramme = r.kind === kinds[1],
    isSchool = r.kind === kinds[0]
  const schools = data.records.filter((s) => s.kind === kinds[0]),
    parent = schools.find((s) => s.id === r.institution)
  const change = (k: keyof RecordEntry) => (v: string) => {
    set({ ...r, [k]: v })
    issue('')
  }
  const field = (k: TextField, label: string, type = 'text') => (
    <Field label={label}>
      <input
        type={type}
        value={r[k]}
        min={type === 'number' ? 0 : undefined}
        max={type === 'number' ? 100 : undefined}
        maxLength={200}
        onChange={(e) => change(k)(e.target.value)}
      />
    </Field>
  )
  const select = (k: TextField, label: string, options: readonly string[]) => (
    <Select label={label} value={r[k]} set={change(k)} options={options} />
  )
  async function save(status: Status) {
    const next = {
      ...r,
      status,
      location: parent?.location ?? r.location,
      type: parent?.type ?? r.type,
    }
    const problem = validateRecord(next, data.records)
    if (problem) return issue(problem)
    if (await client.record(next))
      navigate(catalogue + '?kind=' + encodeURIComponent(r.kind))
  }
  if (!record && id !== 'new')
    return (
      <Page title="Record unavailable">
        <Go to={catalogue}>Back to catalogue</Go>
      </Page>
    )
  return (
    <Page
      title="Record editor"
      actions={
        <div className="row">
          <Go to={catalogue}>
            <ArrowLeft size={16} />
            Catalogue
          </Go>
          <StatusTag status={r.status} />
        </div>
      }
    >
      <div className="grid xl:grid-cols-12 gap-8 items-start">
        <form
          className="panel strong outlined md:p-8 gap-8 xl:col-span-8"
          onSubmit={(e) => e.preventDefault()}
        >
          {(isSchool || isProgramme) && (
            <section className="stack gap-4">
              <h2>1. Institution details</h2>
              {isSchool ? (
                <div className="grid md:grid-cols-2 gap-4">
                  {field('name', 'Institution name *')}
                  {select('type', 'Institution type *', types)}
                  {field('affiliation', 'University affiliation')}
                  {field('location', 'District and location *')}
                  {field('website', 'Website *', 'url')}
                </div>
              ) : (
                <>
                  <Field label="Institution *">
                    <select
                      value={r.institution}
                      onChange={(e) => change('institution')(e.target.value)}
                    >
                      <option value="">Choose institution</option>
                      {schools.map((s) => (
                        <option key={s.id} value={s.id}>
                          {s.name}
                        </option>
                      ))}
                    </select>
                  </Field>
                  {parent && (
                    <p>
                      {parent.type} · {parent.location} · {parent.status}
                    </p>
                  )}
                </>
              )}
            </section>
          )}
          {isProgramme && (
            <>
              <section className="rule stack gap-4">
                <h2>2. Programme details</h2>
                <div className="grid md:grid-cols-2 gap-4">
                  {field('name', 'Programme name *')}
                  {select('level', 'Qualification level *', studyLevels)}
                  {field('duration', 'Course duration *')}
                  {field('feePeriod', 'Fee period (e.g. per year)')}
                  {field('feeNotes', 'Fee notes')}
                  <Field label="Tuition fee (₹)">
                    <input
                      type="number"
                      min={0}
                      value={r.fee ?? ''}
                      onChange={(e) => {
                        set({ ...r, fee: e.target.value === '' ? null : Number(e.target.value) })
                        issue('')
                      }}
                    />
                  </Field>
                </div>
              </section>
              <section className="rule stack gap-4">
                <h2>3. Eligibility requirements</h2>
                <div className="grid md:grid-cols-2 gap-4">
                  {select('qualification', 'Required academic qualifications *', qualifications)}
                  {field('subjects', 'Required subjects * (comma-separated)')}
                  {field('marks', 'Minimum marks * (%)', 'number')}
                  {field('exam', 'Entrance examination requirements')}
                </div>
              </section>
            </>
          )}
          <section className="rule stack gap-4">
            <h2>{isProgramme ? '4. ' : isSchool ? '2. ' : ''}Source and verification</h2>
            <div className="grid md:grid-cols-2 gap-4">
              {!isSchool && !isProgramme && field('name', 'Source name *')}
              {field('source', 'Source reference *')}
              {field('url', 'Source URL *', 'url')}
              {field('year', 'Academic year *')}
              {field('expiry', 'Expiry date *', 'date')}
              <div className="field">
                <b>Verification status</b>
                <StatusTag status={r.status} />
              </div>
              <div className="field">
                <b>Verification date</b>
                {r.verified || 'Not yet verified'}
              </div>
            </div>
            <Field label="Description">
              <textarea
                value={r.description}
                onChange={(e) => change('description')(e.target.value)}
              />
            </Field>
            <small>
              Use fictional records. Review requires all starred fields. Publication changes only
              the demo catalogue.
            </small>
          </section>
          {error && (
            <p role="alert" className="text-danger">
              {error}
            </p>
          )}
          <div className="between rule">
            <div className="row">
              <Go to={catalogue}>Cancel</Go>
              {record && r.status !== 'Expired' && (
                <Button onClick={() => ask('Expired')}>Expire record</Button>
              )}
            </div>
            <div className="row">
              <Button onClick={() => save('Draft')}>Save draft</Button>
              <Button onClick={() => save('Pending Review')}>Submit for review</Button>
              <Button
                primary
                disabled={r.status !== 'Pending Review'}
                onClick={() => ask('Verified')}
              >
                Verify and publish
              </Button>
            </div>
          </div>
        </form>
        <aside className="xl:col-span-4 panel gap-4">
          <h2>Student view preview</h2>
          <p>Live card preview for the sample catalogue.</p>
          <div className="soft stack gap-4">
            <h2>{r.name || 'Untitled record'}</h2>
            <small>
              {parent?.name} · {parent?.location || r.location}
            </small>
            <StatusTag status={r.status} />
            {isProgramme && (
              <div className="soft field">
                <b>Duration</b>
                {r.duration || 'Unknown'}
                <b>Tuition fee</b>
                {feeLabel(r)}
              </div>
            )}
            <small>
              Academic year: {r.year} · Source: {r.source}
            </small>
          </div>
        </aside>
      </div>
      {confirm && (
        <Confirm
          title={confirm === 'Verified' ? 'Verify and publish' : 'Expire record'}
          text={'Change ' + r.name + ' to ' + confirm + ' in the demo catalogue?'}
          close={() => ask(undefined)}
          action={() => save(confirm)}
        />
      )}
    </Page>
  )
}
/** Record fields the editor renders as plain text inputs. */
type TextField = {
  [K in keyof RecordEntry]-?: RecordEntry[K] extends string ? K : never
}[keyof RecordEntry]

const tabs = ['Pending', 'Resolved', 'Dismissed']
function Review({ report: r }: { report: Report }) {
  const [notes, set] = useState(r.notes),
    [decision, choose] = useState(''),
    [error, issue] = useState('')
  const close = () => choose('')
  const act = (action: string) => {
    if (!notes.trim()) return issue('Enter moderator notes before recording a decision.')
    issue('')
    if (action === 'Review report') client.moderate(r.id, 'In Review', notes, false)
    else choose(action)
  }
  return (
    <article className="panel strong outlined md:p-8 lg:col-span-7">
      <div className="between">
        <h2>Report #{r.id}</h2>
        <StatusTag status={r.status} />
      </div>
      <p>
        Reported student: {name(r)} · Category: {r.category}
      </p>
      <small>Submitted {dateLabel(r.date)}</small>
      <div className="soft field">
        <small>Reported context ({r.context})</small>“{r.text}”
      </div>
      <Field label="Moderator notes">
        <textarea
          rows={3}
          value={notes}
          readOnly={!pending(r)}
          placeholder="Record findings and rationale…"
          onChange={(e) => set(e.target.value)}
        />
      </Field>
      <h3>Action history</h3>
      <div className="soft field">
        {r.history.map((h, i) => (
          <small key={i}>{h}</small>
        ))}
      </div>
      {error && (
        <p role="alert" className="text-danger">
          {error}
        </p>
      )}
      {pending(r) && (
        <div className="rule row">
          {r.status === 'Pending' && (
            <Button onClick={() => act('Review report')}>Review report</Button>
          )}
          <Button primary onClick={() => act('Resolve report')}>
            Resolve report
          </Button>
          <Button onClick={() => act('Dismiss report')}>Dismiss report</Button>
          <Button className="text-danger" onClick={() => act('Restrict account')}>
            Restrict account
          </Button>
        </div>
      )}
      {decision && (
        <Confirm
          title={decision}
          text={'Record this decision for report #' + r.id + '?'}
          close={close}
          action={() =>
            client.moderate(
              r.id,
              decision === 'Dismiss report' ? 'Dismissed' : 'Resolved',
              notes,
              decision === 'Restrict account',
            )
          }
        />
      )}
    </article>
  )
}
export function Moderation() {
  const data = useData(),
    [params, set] = useSearchParams(),
    [query, search] = useState(''),
    [category, filter] = useState('')
  const tab = tabs.includes(params.get('tab') ?? '') ? params.get('tab')! : tabs[0]
  const group = (t: string) =>
    data.reports.filter((r) => (t === tabs[0] ? pending(r) : r.status === t))
  const labels = tabs.map((t) => t + ' (' + group(t).length + ')')
  const list = group(tab).filter(
    (r) =>
      (!category || r.category === category) &&
      [r.id, name(r), r.category].join(' ').toLowerCase().includes(query.toLowerCase()),
  )
  const current = list.find((r) => r.id === params.get('id')) ?? list[0]
  return (
    <Page
      title="Reports and moderation"
      description="Review student safety reports, document moderator notes, and enforce account restrictions."
      compact
    >
      <section className="panel">
        <Tabs
          label="Report status"
          items={labels}
          value={labels[tabs.indexOf(tab)]}
          onChange={(s) => set({ tab: tabs[labels.indexOf(s)] })}
        />
        <div className="rule grid md:grid-cols-2 gap-4 items-end">
          <SearchBox label="Search reports" value={query} set={search} />
          <Select
            label="Category"
            options={[...new Set(data.reports.map((r) => r.category))]}
            value={category}
            set={filter}
            empty="All categories"
          />
        </div>
      </section>
      {current ? (
        <div className="grid lg:grid-cols-12 gap-6 items-start">
          <div className="bg-surface rounded-xl border border-line overflow-hidden lg:col-span-5">
            {list.map((r) => (
              <button
                key={r.id}
                className={
                  'w-full text-left p-5 field gap-2 border-b border-line ' +
                  (r === current ? 'bg-primary-soft' : 'hover:bg-container')
                }
                onClick={() => set({ tab, id: r.id })}
              >
                <span className="between">
                  <b>
                    Report #{r.id} · {name(r)}
                  </b>
                  <StatusTag status={r.status} />
                </span>
                <small>Category: {r.category}</small>
                <small>Submitted: {dateLabel(r.date)}</small>
              </button>
            ))}
          </div>
          <Review report={current} key={current.id} />
        </div>
      ) : (
        <Empty>No matching reports.</Empty>
      )}
    </Page>
  )
}
