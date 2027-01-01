import { useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import {
  ArrowUp,
  ArrowDown,
  ArrowLeft,
  Bookmark,
  Info,
  SlidersHorizontal,
  GraduationCap,
} from 'lucide-react'
import { Page } from '../layouts'
import { Go, Button, Empty, Field, Select, SearchBox, Tabs, Steps, Confirm } from '../ui'
import { client, current, useData } from '../services/client'
import { available, institution, assess } from '../services/recommendations'
import {
  type Academic,
  type RecordEntry,
  emptyAcademic,
  studyLevels,
  types,
  qualifications,
  streams,
  feeLabel,
  annualFee,
} from '../model'
const base = '/app/education',
  preferences = base + '/preferences',
  saved = base + '/saved'
const programme = (id: string) => base + '/programmes/' + id
const school = (id: string) => base + '/institutions/' + id
const districtOptions = (records: RecordEntry[]) => [
  ...new Set([
    ...records
      .filter((r) => r.kind === 'Institutions' && available(records, r))
      .map((r) => r.location.split(',').at(-1)?.trim() ?? '')
      .filter(Boolean),
  ]),
]
const sorts = ['Eligibility first', 'Alphabetical', 'Duration']
const tabs = ['Recommended for you', 'Explore']
function Demo() {
  const data = useData(),
    fees = data.records.some((r) => r.kind === 'Programmes and Offerings' && r.fee !== null)
  return (
    <div className="banner">
      <Info size={18} className="text-primary" />
      Illustrative catalogue and rules.{' '}
      {fees
        ? 'Fees are copied from sample prospectuses; confirm them with the institution.'
        : 'Fees are unknown.'}{' '}
      Check official sources before applying.
    </div>
  )
}
function Verdict({ status }: { status: string }) {
  return (
    <span
      className={
        'tag ' +
        (status === 'Eligible'
          ? 'tag-success'
          : status === 'Ineligible'
            ? 'tag-danger'
            : 'tag-warning')
      }
    >
      {status}
    </span>
  )
}
function Save({ entry: r }: { entry: RecordEntry }) {
  const data = useData(),
    isSaved = current(data).saved.includes(r.id)
  return isSaved ? (
    <Go to={saved}>Saved choices</Go>
  ) : (
    <Button
      disabled={!available(data.records, r) || assess(r, data.academic).status !== 'Eligible'}
      onClick={() => client.save(r.id)}
    >
      <Bookmark size={16} />
      Save choice
    </Button>
  )
}
function ProgrammeCard({ entry: r }: { entry: RecordEntry }) {
  const data = useData(),
    parent = institution(data.records, r),
    v = assess(r, data.academic)
  return (
    <article className="panel justify-between">
      <div className="between">
        <h2>{r.name}</h2>
        <Verdict status={v.status} />
      </div>
      <Link to={school(r.institution)} className="text-muted text-sm">
        {parent?.name} · {parent?.location}
      </Link>
      <div className="soft grid grid-cols-2 gap-2 text-sm">
        <div className="field">
          <small>Duration</small>
          {r.duration}
        </div>
        <div className="field">
          <small>Tuition fee</small>
          {feeLabel(r)}
          {r.fee === null && r.feeNotes && <small className="block">{r.feeNotes}</small>}
        </div>
      </div>
      <p className="text-sm">{v.reason}</p>
      <small>
        Academic year: {r.year} · Demo source: {r.source}
      </small>
      <div className="rule row">
        <Go to={programme(r.id)} primary className="flex-1">
          View details
        </Go>
        {v.status === 'Eligible' ? (
          <Save entry={r} />
        ) : (
          <Go to={preferences}>Update qualifications</Go>
        )}
      </div>
    </article>
  )
}
const initial = { query: '', level: '', subject: '', district: '', type: '', budget: '' }
export function Discovery() {
  const data = useData(),
    [params, setParams] = useSearchParams(),
    explore = params.get('tab') === 'explore'
  const [filters, set] = useState(initial),
    [applied, apply] = useState(initial),
    [sort, order] = useState(sorts[0])
  const change = (key: keyof typeof initial) => (v: string) => set({ ...filters, [key]: v })
  const list = data.records
    .filter((r) => r.kind === 'Programmes and Offerings' && available(data.records, r))
    .filter((r) => {
      const parent = institution(data.records, r)!
      const { query, level, subject, district, type, budget } = applied
      return (
        (!level || r.level === level) &&
        (!budget || annualFee(r) === null || annualFee(r)! <= Number(budget)) &&
        (!subject || r.name.includes(subject) || r.subjects.includes(subject)) &&
        (!district || parent.location.includes(district)) &&
        (!type || parent.type === type) &&
        [r.name, parent.name, parent.location].join(' ').toLowerCase().includes(query.toLowerCase())
      )
    })
    .map((r) => ({ entry: r, ...assess(r, data.academic) }))
    .sort((a, b) =>
      sort === sorts[1]
        ? a.entry.name.localeCompare(b.entry.name)
        : sort === sorts[2]
          ? a.entry.duration.localeCompare(b.entry.duration, undefined, { numeric: true })
          : b.fit.length - a.fit.length,
    )
  const statuses = explore
    ? ['Eligible', 'Needs information', 'Ineligible']
    : ['Eligible', 'Needs information']
  const count = list.filter((r) => statuses.includes(r.status)).length
  return (
    <Page
      title="Higher education discovery"
      description="Explore colleges and degree programmes matched to your qualifications, location, and preferences."
      actions={
        <Go to={preferences}>
          <SlidersHorizontal size={16} />
          Edit academic preferences
        </Go>
      }
      compact
    >
      <form
        className="panel gap-5"
        onSubmit={(e) => {
          e.preventDefault()
          apply(filters)
        }}
      >
        <div className="between">
          <Tabs
            label="Discovery"
            items={tabs}
            value={tabs[+explore]}
            onChange={(s) => setParams({ tab: s === tabs[0] ? 'recommended' : 'explore' })}
          />
          <div className="w-full xl:max-w-sm">
            <SearchBox
              label="Search programmes or institutions"
              value={filters.query}
              set={change('query')}
            />
          </div>
        </div>
        <div className="rule grid sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5 gap-3 items-end">
          <Select
            label="Study level"
            options={studyLevels}
            empty="All levels"
            value={filters.level}
            set={change('level')}
          />
          <Select
            label="Subject"
            options={[
              ...new Set(
                data.records
                  .filter(
                    (r) => r.kind === 'Programmes and Offerings' && available(data.records, r),
                  )
                  .flatMap((r) => r.subjects.split(',').map((s) => s.trim())),
              ),
            ]}
            empty="All subjects"
            value={filters.subject}
            set={change('subject')}
          />
          <Select
            label="District"
            options={districtOptions(data.records)}
            empty="All districts"
            value={filters.district}
            set={change('district')}
          />
          <Select
            label="Institution type"
            options={types}
            empty="All institutions"
            value={filters.type}
            set={change('type')}
          />
          <Field label="Annual budget (₹)">
            <input
              inputMode="numeric"
              placeholder="Any budget"
              value={filters.budget}
              onChange={(e) => change('budget')(e.target.value.replace(/\D/g, ''))}
            />
          </Field>
        </div>
        <div className="between">
          <div className="row">
            {Object.values(applied)
              .filter(Boolean)
              .map((s) => (
                <span key={s} className="tag">
                  {s}
                </span>
              ))}
          </div>
          <div className="row">
            <Button type="submit" primary className="whitespace-nowrap">
              {explore ? 'Apply filters' : 'Get recommendations'}
            </Button>
            <button
              type="button"
              className="quiet whitespace-nowrap"
              onClick={() => {
                set(initial)
                apply(initial)
              }}
            >
              Clear filters
            </button>
          </div>
        </div>
      </form>
      <Demo />
      {applied.budget && (
        <small>
          Budget excludes only programmes whose published fee is above ₹
          {Number(applied.budget).toLocaleString('en-IN')}. Programmes without a published fee
          stay visible.
        </small>
      )}
      <div className="between">
        <small>
          {count} programmes shown · {list.length - count} ineligible excluded
        </small>
        <Select label="Sort" options={sorts} value={sort} set={order} />
      </div>
      {statuses.map((s) => {
        const group = list.filter((r) => r.status === s)
        return (
          group.length > 0 && (
            <section key={s} className="stack gap-4">
              <h2>
                {s === 'Needs information'
                  ? 'Programmes requiring additional information'
                  : s + ' programmes'}{' '}
                ({group.length})
              </h2>
              <div className="two">
                {group.map(({ entry }) => (
                  <ProgrammeCard entry={entry} key={entry.id} />
                ))}
              </div>
            </section>
          )
        )
      })}
      {!count && (
        <Empty>
          No programmes found. Try widening your filters or updating qualifications.
          <Go to={preferences}>Edit academic preferences</Go>
        </Empty>
      )}
      {explore && (
        <section className="stack gap-4">
          <h2>Institutions</h2>
          <div className="three">
            {data.records
              .filter(
                (r) =>
                  r.kind === 'Institutions' &&
                  available(data.records, r) &&
                  (!applied.district || r.location.includes(applied.district)) &&
                  (!applied.type || r.type === applied.type) &&
                  r.name.toLowerCase().includes(applied.query.toLowerCase()),
              )
              .map((r) => (
                <Go key={r.id} to={school(r.id)}>
                  {r.name}
                </Go>
              ))}
          </div>
        </section>
      )}
    </Page>
  )
}
export function Qualifications() {
  const data = useData(),
    [a, set] = useState(data.academic),
    navigate = useNavigate()
  const change = (key: keyof Academic) => (value: string) => set({ ...a, [key]: value })
  const fields = (key: keyof Academic, label: string, options: string[]) => (
    <Select label={label} value={a[key]} options={options} set={change(key)} empty="Select" />
  )
  const text = (key: keyof Academic, label: string, placeholder = '') => (
    <Field label={label}>
      <input
        placeholder={placeholder}
        value={a[key]}
        maxLength={140}
        onChange={(e) => change(key)(e.target.value)}
      />
    </Field>
  )
  const missing = ['qualification', 'stream', 'marks', 'subjects', 'exam'].filter(
    (k) => !a[k as keyof Academic].trim(),
  )
  return (
    <Page
      title="Academic qualifications and preferences"
      description="Used only for higher-education eligibility and course discovery. Kept private from peer profiles."
      actions={<Go to={base}>Back to discovery</Go>}
    >
      <Steps items={['Academic background', 'Education preferences', 'Review & find']} />
      <form
        className="panel strong md:p-8 gap-6"
        onSubmit={(e) => {
          e.preventDefault()
          client.academic(a)
          navigate(base)
        }}
      >
        <section id="step-0" className="stack gap-4 outlined">
          <h2>Step 1 — Academic background</h2>
          <p>
            Use fictional values. Missing fields may leave eligibility undetermined. These details
            are stored on your account and never shown on your peer profile.
          </p>
          <div className="three">
            {fields('qualification', 'Current or completed qualification', qualifications)}
            {fields('stream', 'Academic stream', streams)}
            <Field label="Marks or percentage">
              <input
                type="number"
                min={0}
                max={100}
                step=".01"
                value={a.marks}
                onChange={(e) => change('marks')(e.target.value)}
              />
            </Field>
            <div className="md:col-span-2">
              {text('subjects', 'Relevant subjects', 'Mathematics, Computer Science, Physics')}
            </div>
            {text('exam', 'Entrance exam details (if applicable)', 'Entrance assessment')}
          </div>
        </section>
        <section id="step-1" className="rule stack gap-4">
          <h2>Step 2 — Higher education preferences</h2>
          <p>Optional preferences help order eligible programmes.</p>
          <div className="three">
            {fields('level', 'Intended study level', studyLevels)}
            {text('course', 'Preferred courses & subjects')}
            {text('interest', 'Areas of interest')}
            {fields('district', 'Preferred district', districtOptions(data.records))}
            <Field label="Annual tuition budget (₹)">
              <input
                inputMode="numeric"
                placeholder="e.g. 60000"
                value={a.budget}
                onChange={(e) => change('budget')(e.target.value.replace(/\D/g, ''))}
              />
            </Field>
            {fields('type', 'Institution type', types)}
          </div>
        </section>
        <section id="step-2" className="rule stack gap-4">
          <div className="between">
            <h2>Step 3 — Review</h2>
            <a href="#step-0" className="quiet">
              Edit
            </a>
          </div>
          <div className="two">
            <div className="soft field">
              <b>Summary of qualifications &amp; preferences</b>
              <small>
                {[a.qualification, a.stream, a.marks && a.marks + '%', a.subjects, a.exam]
                  .filter(Boolean)
                  .join(' · ') || 'No qualifications yet'}
              </small>
              <small>
                {[a.level, a.course, a.interest, a.district, a.budget, a.type]
                  .filter(Boolean)
                  .join(' · ') || 'No preferences yet'}
              </small>
            </div>
            <div className="soft field">
              <b>{missing.length ? 'Missing info' : 'Ready to check'}</b>
              <p>{missing.join(', ')}</p>
            </div>
          </div>
        </section>
        <div className="rule between">
          <Go to={base}>Back</Go>
          <div className="row">
            <Button onClick={() => set(emptyAcademic)}>Clear draft</Button>
            <Button primary type="submit">
              Save &amp; find recommendations
            </Button>
          </div>
        </div>
      </form>
    </Page>
  )
}
function Unavailable() {
  return (
    <Page title="Record unavailable">
      <Empty>
        Check the current catalogue for available programmes.<Go to={base}>Back to discovery</Go>
      </Empty>
    </Page>
  )
}
export function Institution() {
  const { id } = useParams(),
    data = useData(),
    [query, search] = useState(''),
    [level, set] = useState('')
  const r = data.records.find(
    (x) => x.id === id && x.kind === 'Institutions' && available(data.records, x),
  )
  if (!r) return <Unavailable />
  const rows = data.records.filter(
    (x) =>
      x.institution === id &&
      available(data.records, x) &&
      (!level || x.level === level) &&
      x.name.toLowerCase().includes(query.toLowerCase()),
  )
  return (
    <Page
      title="Institution details"
      actions={
        <Go to={base}>
          <ArrowLeft size={16} />
          Back to discovery
        </Go>
      }
    >
      <Demo />
      <section className="strong bg-surface rounded-xl overflow-hidden grid lg:grid-cols-12">
        {r.id === 'bridge' && (
          <div className="lg:col-span-5 relative min-h-64">
            <img
              alt="Illustrative campus courtyard"
              className="absolute inset-0 w-full h-full object-cover"
              src="/campus.webp"
            />
          </div>
        )}
        <div
          className={
            'p-6 md:p-8 stack gap-4 ' + (r.id === 'bridge' ? 'lg:col-span-7' : 'lg:col-span-12')
          }
        >
          <div className="row">
            <span className="tag">{r.type}</span>
            <small>{r.location}</small>
          </div>
          <h2 className="display">{r.name}</h2>
          <p>Affiliation: {r.affiliation || 'Unknown'}</p>
          <p>{r.description}</p>
        </div>
      </section>
      <section className="panel">
        <h2>Sample academic information</h2>
        <div className="three">
          <div className="soft field">
            <small>Academic year</small>
            <b>{r.year}</b>
          </div>
          <div className="soft field">
            <small>Source</small>
            <b>{r.source}</b>
          </div>
          <div className="soft field">
            <small>Website reference</small>
            <b>{r.website}</b>
          </div>
        </div>
      </section>
      <section className="stack">
        <div className="between">
          <h2>Available programmes ({rows.length})</h2>
          <div className="row">
            <SearchBox label="Search programmes" value={query} set={search} />
            <Select
              label="Study level"
              options={studyLevels}
              value={level}
              set={set}
              empty="All study levels"
            />
          </div>
        </div>
        <div className="three">
          {rows.map((p) => (
            <article key={p.id} className="panel justify-between">
              <span className="tag">{p.level}</span>
              <h2>{p.name}</h2>
              <p>Duration: {p.duration}</p>
              <small>Fees: Unknown</small>
              <Go to={programme(p.id)}>View programme</Go>
            </article>
          ))}
        </div>
        {!rows.length && <Empty>No matching programmes.</Empty>}
      </section>
    </Page>
  )
}
export function Programme() {
  const { id } = useParams(),
    data = useData(),
    r = data.records.find((x) => x.id === id && x.kind === 'Programmes and Offerings')
  if (!r || !available(data.records, r)) return <Unavailable />
  const parent = institution(data.records, r)!,
    v = assess(r, data.academic)
  return (
    <Page
      title="Programme details"
      actions={
        <div className="row">
          <Go to={school(parent.id)}>
            <ArrowLeft size={16} />
            Back to institution
          </Go>
          <Save entry={r} />
        </div>
      }
    >
      <Demo />
      <div className="panel strong md:p-8 gap-6">
        <div className="between">
          <div className="field gap-2">
            <div className="row">
              <span className="tag">{r.level}</span>
              <small>Academic year: {r.year}</small>
            </div>
            <h2 className="display">{r.name}</h2>
            <Link to={school(parent.id)}>
              {parent.name} · {parent.location}
            </Link>
          </div>
          <Verdict status={v.status} />
        </div>
        <div className="rule grid grid-cols-2 md:grid-cols-4 gap-4">
          {[
            ['Qualification level', r.level],
            ['Duration', r.duration],
            ['Tuition fee', feeLabel(r)],
            ['Demo information source', r.source],
          ].map(([label, value]) => (
            <div className="soft field" key={label}>
              <small>{label}</small>
              <b>{value}</b>
            </div>
          ))}
        </div>
        {r.fee === null && r.feeNotes && <small>{r.feeNotes}</small>}
      </div>
      <div className="grid lg:grid-cols-12 gap-6">
        <article className="panel lg:col-span-7 md:p-8 gap-6">
          <h2>Course overview</h2>
          <p>{r.description || 'No overview supplied.'}</p>
          <h2 className="rule">Eligibility requirements</h2>
          <p>
            {r.qualification}
            {r.marks ? ` with at least ${r.marks}%` : ''}
          </p>
          <p>Required subjects: {r.subjects}</p>
          {r.exam && <p>Entrance examination: {r.exam}</p>}
          {r.ruleText && <blockquote className="soft">{r.ruleText}</blockquote>}
          <small>Sample source — {r.url}</small>
        </article>
        <article className="panel lg:col-span-5 md:p-8">
          <h2>
            {v.status === 'Eligible' ? 'Why this programme is recommended' : 'Eligibility check'}
          </h2>
          <p>{v.reason}</p>
          <div className="soft field">
            <b>Eligibility state guide</b>
            <div className="row">
              {['Eligible', 'Needs information', 'Ineligible'].map((s) => (
                <Verdict status={s} key={s} />
              ))}
            </div>
          </div>
          <Go to={preferences}>
            {v.status === 'Needs information' ? 'Complete missing info' : 'Check eligibility'}
          </Go>
          <Go to={'/app/peers?programme=' + id}>
            <GraduationCap size={18} />
            Find peers associated with this programme
          </Go>
        </article>
      </div>
    </Page>
  )
}
export function Saved() {
  const data = useData(),
    me = current(data),
    [ids, set] = useState(me.saved),
    [remove, ask] = useState('')
  const move = (i: number, d: number) => {
    const next = [...ids]
    ;[next[i], next[i + d]] = [next[i + d], next[i]]
    set(next)
  }
  return (
    <Page
      title="Saved choices"
      description="Organise your personal higher-education shortlist by priority."
      actions={
        <div className="row">
          <Go to={base}>Explore more programmes</Go>
          <Button
            primary
            disabled={ids.join() === me.saved.join()}
            onClick={() => client.reorder(ids)}
          >
            Save preference order
          </Button>
        </div>
      }
      compact
    >
      <div className="banner">
        <Info size={18} />
        This is a personal preference shortlist for planning. Submit applications through the
        institution’s official admissions portal.
      </div>
      {ids.map((id, i) => {
        const r = data.records.find((x) => x.id === id)!,
          parent = institution(data.records, r),
          live = available(data.records, r)
        return (
          <article key={id} className="panel md:flex-row md:items-center">
            <span className="tag !bg-primary !text-white !py-3">#{i + 1}</span>
            <div className="field flex-1">
              <div className="row">
                <h2>{r.name}</h2>
                <Verdict status={live ? assess(r, data.academic).status : 'Eligibility outdated'} />
              </div>
              <p>
                {parent?.name} · {parent?.location}
              </p>
              <small>
                Demo academic year: {r.year} · Fee {feeLabel(r).toLowerCase()}
              </small>
            </div>
            <div className="row gap-2">
              <Button
                disabled={!i}
                aria-label={'Move ' + r.name + ' up'}
                onClick={() => move(i, -1)}
              >
                <ArrowUp size={17} />
              </Button>
              <Button
                disabled={i === ids.length - 1}
                aria-label={'Move ' + r.name + ' down'}
                onClick={() => move(i, 1)}
              >
                <ArrowDown size={17} />
              </Button>
              {live && <Go to={programme(id)}>View details</Go>}
              <button className="quiet text-danger" onClick={() => ask(id)}>
                Remove
              </button>
            </div>
          </article>
        )
      })}
      {!ids.length && (
        <Empty>
          <h2>No saved programmes in your shortlist</h2>
          <p>
            Save eligible programmes from Higher Education Discovery to arrange your preferred
            order.
          </p>
          <Go primary to={base}>
            Explore programmes
          </Go>
        </Empty>
      )}
      {remove && (
        <Confirm
          title="Remove programme"
          text="Remove this choice from your saved preferences?"
          close={() => ask('')}
          action={() => {
            set(ids.filter((id) => id !== remove))
            client.unsave(remove)
          }}
        />
      )}
    </Page>
  )
}
