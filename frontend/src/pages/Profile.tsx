import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { Plus, X, Eye, Check, Download, Camera } from 'lucide-react'
import { Page } from '../layouts'
import {
  Avatar,
  Button,
  Go,
  Field,
  Select,
  Modal,
  Steps,
  Confirm,
  Password,
  validPassword,
  formValues,
} from '../ui'
import { client, current, connections, useData } from '../services/client'
import { levels, slots, languages, formats, visibility, type Profile, type Subject } from '../model'

const roles = ['Can teach', 'Want to learn'] as const
const years = ['Year 1', 'Year 2', 'Year 3', 'Year 4', 'Postgraduate']
function SubjectForm({ initial, save }: { initial?: Subject; save: (s: Subject) => void }) {
  const catalogue = useData().subjects
  const [role, setRole] = useState<Subject['role']>(initial?.role ?? roles[0])
  const [level, setLevel] = useState(initial?.level ?? levels[0])
  const [name, setName] = useState(initial?.name ?? '')
  return (
    <form
      className="grid sm:grid-cols-2 xl:grid-cols-[2fr_1fr_1fr_auto] gap-4 items-end soft"
      onSubmit={(e) => {
        e.preventDefault()
        save({ name: name.trim(), role, level })
        setName('')
      }}
    >
      <Field label="Search subject or skill">
        <input
          required
          list="subjects"
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="e.g. Linear Algebra"
          maxLength={60}
        />
      </Field>
      <datalist id="subjects">
        {catalogue.map((s) => (
          <option key={s}>{s}</option>
        ))}
      </datalist>
      <Select
        label="Role"
        value={role}
        set={(v) => setRole(v as Subject['role'])}
        options={roles}
      />
      <Select label="Proficiency level" value={level} set={setLevel} options={levels} />
      <Button type="submit" primary disabled={!name.trim()}>
        {initial ? (
          'Save subject'
        ) : (
          <>
            <Plus size={16} />
            Add subject
          </>
        )}
      </Button>
    </form>
  )
}
function ContextFields({ p, change }: { p: Profile; change: (values: Partial<Profile>) => void }) {
  return (
    <div className="three">
      {(['school', 'course', 'year'] as const).map((k, i) =>
        k === 'year' ? (
          <Select
            key={k}
            label="Academic year"
            options={years}
            value={p.year}
            set={(year) => change({ year })}
            empty="Select year"
          />
        ) : (
          <Field key={k} label={i ? 'Course or major' : 'College or university'}>
            <input value={p[k]} maxLength={80} onChange={(e) => change({ [k]: e.target.value })} />
          </Field>
        ),
      )}
    </div>
  )
}
function Preferences({ p, change }: { p: Profile; change: (values: Partial<Profile>) => void }) {
  return (
    <div className="three">
      <Select
        label="Preferred language"
        options={languages}
        value={p.language}
        set={(language) => change({ language })}
      />
      <Select
        label="Weekly availability"
        options={slots}
        value={p.slot}
        set={(slot) => change({ slot })}
        empty="Not specified"
      />
      <Select
        label="Session format"
        options={formats}
        value={p.format}
        set={(format) => change({ format })}
      />
    </div>
  )
}
function addSubject(list: Subject[], s: Subject) {
  return [
    ...list.filter((t) => t.name.toLowerCase() !== s.name.toLowerCase() || t.role !== s.role),
    s,
  ]
}
export function Onboarding() {
  const me = current(useData()),
    [p, set] = useState<Profile>(me),
    [error, issue] = useState('')
  const navigate = useNavigate()
  const change = (v: Partial<Profile>) => {
    set({ ...p, ...v })
    issue('')
  }
  function finish() {
    if (!p.subjects.length) return issue('Add at least one teaching or learning subject.')
    client.update({ ...p, setup: true })
    navigate('/app/profile')
  }
  return (
    <Page
      title="Learning profile setup"
      description="Tell peers what you can teach, what you want to learn, and when you are available."
      actions={<Go to="/app">Back to overview</Go>}
    >
      <Steps items={['Academic info', 'Subjects & skills', 'Preferences', 'Visibility']} />
      <div className="panel strong md:p-8 gap-6 outlined">
        <section id="step-0" className="stack gap-4">
          <h2>1. College, course, and academic year</h2>
          <p>
            Help peers see your current study context. Academic grades and college recommendation
            marks stay private and separate.
          </p>
          <ContextFields p={p} change={change} />
        </section>
        <section id="step-1" className="rule stack gap-4">
          <h2>2. Subjects and skills</h2>
          <p>
            Search for subjects you can teach others or want help learning, and select your current
            proficiency level.
          </p>
          <SubjectForm save={(s) => change({ subjects: addSubject(p.subjects, s) })} />
          <div className="two">
            {roles.map((role, i) => (
              <div key={role} className="field gap-2">
                <b>Subjects I {role.toLowerCase()}</b>
                <div className="row">
                  {p.subjects
                    .filter((s) => s.role === role)
                    .map((s) => (
                      <button
                        className={'tag gap-2 py-2 ' + (i ? '' : 'bg-primary-soft')}
                        key={s.role + s.name}
                        onClick={() => change({ subjects: p.subjects.filter((t) => t !== s) })}
                        aria-label={'Remove ' + s.name}
                      >
                        {s.name} · {s.level}
                        <X size={14} />
                      </button>
                    ))}
                </div>
              </div>
            ))}
          </div>
        </section>
        <section id="step-2" className="rule stack gap-4">
          <h2>3. Language, availability, and learning preferences</h2>
          <p>
            Optional preferences help surface study partners who share your schedule and session
            format.
          </p>
          <Preferences p={p} change={change} />
        </section>
        <section id="step-3" className="rule stack gap-4">
          <h2>4. Profile visibility</h2>
          <p>
            Choose who can discover your learning profile and send you study connection requests.
          </p>
          <div className="three">
            {visibility.map((v, i) => (
              <label
                className={
                  'soft flex items-start gap-2 cursor-pointer ' +
                  (p.visibility === v ? '!bg-primary-soft !border-primary' : '')
                }
                key={v}
              >
                <input
                  type="radio"
                  name="visibility"
                  checked={p.visibility === v}
                  onChange={() => change({ visibility: v })}
                />
                <span>
                  {v}
                  <small className="block font-normal">
                    {
                      [
                        'Visible across demo universities.',
                        'Only students at your institution.',
                        'Browse peers privately.',
                      ][i]
                    }
                  </small>
                </span>
              </label>
            ))}
          </div>
        </section>
        {error && (
          <p role="alert" className="text-danger">
            {error}
          </p>
        )}
        <div className="rule between">
          <div className="row">
            <Go to="/app">Back</Go>
            <button className="quiet" onClick={finish}>
              Skip optional fields
            </button>
          </div>
          <div className="row">
            <Button
              onClick={() => {
                client.update(p)
                navigate('/app')
              }}
            >
              Save draft
            </Button>
            <Button primary onClick={finish}>
              Finish setup <Check size={16} />
            </Button>
          </div>
        </div>
      </div>
    </Page>
  )
}
async function preparePhoto(file: File): Promise<string> {
  if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type))
    throw new Error('Choose a JPG, PNG or WebP image.')
  if (file.size > 10 * 1024 * 1024)
    throw new Error('Choose an image smaller than 10 MB.')
  const image = await createImageBitmap(file)
  try {
    if (!image.width || !image.height || image.width * image.height > 40_000_000)
      throw new Error('Choose a smaller image.')
    const canvas = document.createElement('canvas')
    canvas.width = canvas.height = 256
    const context = canvas.getContext('2d')
    if (!context) throw new Error('This browser could not prepare the image.')
    const side = Math.min(image.width, image.height)
    context.fillStyle = '#ffffff'
    context.fillRect(0, 0, 256, 256)
    context.drawImage(image, (image.width - side) / 2, (image.height - side) / 2,
      side, side, 0, 0, 256, 256)
    // Send a small cropped thumbnail, not the original photo or metadata.
    const result = canvas.toDataURL('image/jpeg', 0.82)
    if (!result.startsWith('data:image/jpeg;base64,') || result.length > 100_000)
      throw new Error('Could not prepare the image. Choose another photo.')
    return result
  } finally {
    image.close()
  }
}

function PhotoEditor({ person, close }: { person: Profile; close: () => void }) {
  const [pending, setPending] = useState<string | null | undefined>(undefined)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const photo = pending === undefined ? person.photo : pending ?? undefined
  return (
    <Modal title="Profile photo" close={close}>
      <div className="flex flex-col items-center gap-3">
        <Avatar person={{ ...person, photo }} size={112} />
        <small>Preview</small>
      </div>
      <Field label="Choose profile photo" hint="JPG, PNG or WebP. Up to 10 MB. The image is cropped to a square.">
        <input type="file" accept="image/jpeg,image/png,image/webp" disabled={busy}
          onChange={async (event) => {
            const file = event.target.files?.[0]
            event.target.value = ''
            if (!file) return
            setBusy(true)
            setError('')
            try {
              setPending(await preparePhoto(file))
            } catch (reason) {
              setError(reason instanceof Error ? reason.message : 'Could not read the image.')
            } finally {
              setBusy(false)
            }
          }}
        />
      </Field>
      {error && <p role="alert" className="text-danger">{error}</p>}
      <small>Your profile visibility also applies to your photo.</small>
      <div className="row justify-between">
        <Button disabled={busy || !photo} onClick={() => { setPending(null); setError('') }}>
          Remove photo
        </Button>
        <Button primary disabled={busy || pending === undefined} onClick={async () => {
          if (pending === undefined) return
          setBusy(true)
          try {
            if (await client.updatePhoto(pending)) close()
          } finally {
            setBusy(false)
          }
        }}>
          {busy ? 'Please wait…' : 'Save photo'}
        </Button>
      </div>
    </Modal>
  )
}

export function MyProfile() {
  const me = current(useData()),
    [dialog, set] = useState(''),
    [draft, edit] = useState<Profile>(me),
    [photoOpen, setPhotoOpen] = useState(false),
    [subject, select] = useState<Subject>()
  function open(title: string, s?: Subject) {
    edit(me)
    select(s)
    set(title)
  }
  const close = () => set('')
  const change = (values: Partial<Profile>) => edit({ ...draft, ...values })
  const save = (values: Partial<Profile>) => {
    const current = me as unknown as Record<string, unknown>,
      changed: Record<string, unknown> = {}
    for (const [key, value] of Object.entries(values))
      if (JSON.stringify(value) !== JSON.stringify(current[key])) changed[key] = value
    const subjects = (values.subjects ?? me.subjects).length
    if (subjects !== me.subjects.length) changed.setup = subjects > 0
    client.update(changed)
    close()
  }
  return (
    <Page
      title="My learning profile"
      description="Manage your peer-learning subjects, schedule, and visibility."
      actions={
        <Button primary onClick={() => open('Edit profile')}>
          Edit profile
        </Button>
      }
    >
      <section className="panel md:p-8 gap-6">
        <div className="between">
          <div className="row gap-6">
            <div className="flex flex-col items-center gap-1">
              <Avatar person={me} size={80} />
              <button type="button" className="quiet row gap-1"
                onClick={() => setPhotoOpen(true)}>
                <Camera size={15} />
                {me.photo ? 'Change photo' : 'Add photo'}
              </button>
            </div>
            <div className="field">
              <h2 className="text-[26px] leading-8">{me.name}</h2>
              <p>{[me.school, me.course, me.year].filter(Boolean).join(' · ')}</p>
              <span className="tag gap-2">
                <Eye size={15} />
                {me.visibility}
              </span>
            </div>
          </div>
          <button className="quiet" onClick={() => open('Edit profile')}>
            Edit
          </button>
        </div>
        <div className="rule field">
          <h2>Biography</h2>
          <p className="max-w-prose">
            {me.bio || 'Add a short introduction for your study partners.'}
          </p>
        </div>
      </section>
      <div className="two">
        {roles.map((role, i) => (
          <section key={role} className="panel">
            <div className="between">
              <h2>Subjects I {role.toLowerCase()}</h2>
              <button
                className="quiet row gap-1"
                onClick={() => open('Add subject', { role, name: '', level: levels[0] })}
              >
                <Plus size={16} />
                Add subject
              </button>
            </div>
            {me.subjects
              .filter((s) => s.role === role)
              .map((s) => (
                <div className="soft between" key={s.name}>
                  <div className="field">
                    <b>{s.name}</b>
                    <small>
                      {i ? 'Current level' : 'Proficiency'}: {s.level}
                    </small>
                  </div>
                  <div className="row">
                    <button className="quiet" onClick={() => open('Edit subject', s)}>
                      Edit
                    </button>
                    <button className="quiet text-danger" onClick={() => open('Remove subject', s)}>
                      Remove
                    </button>
                  </div>
                </div>
              ))}
            {!me.subjects.some((s) => s.role === role) && <p>No subjects added yet.</p>}
          </section>
        ))}
      </div>
      <div className="three">
        {['Availability schedule', 'Learning preferences', 'Profile visibility'].map((title, i) => (
          <section key={title} className="panel">
            <h2>{title}</h2>
            <p>{[me.slot || 'Not specified', me.language + ' · ' + me.format, me.visibility][i]}</p>
            {i === 2 && <small>Academic details stay private.</small>}
            <button className="quiet mt-auto self-start" onClick={() => open(title)}>
              {i ? 'Edit' : 'Manage availability'}
            </button>
          </section>
        ))}
      </div>
      {photoOpen && <PhotoEditor person={me} close={() => setPhotoOpen(false)} />}
      {dialog === 'Remove subject' ? (
        <Confirm
          title={dialog}
          text={'Remove ' + subject?.name + '?'}
          close={close}
          action={() => save({ subjects: me.subjects.filter((t) => t !== subject) })}
        />
      ) : (
        dialog && (
          <Modal title={dialog} close={close}>
            {subject ? (
              <SubjectForm
                initial={subject}
                save={(s) =>
                  save({
                    subjects: addSubject(
                      me.subjects.filter((t) => t !== subject),
                      s,
                    ),
                  })
                }
              />
            ) : (
              <>
                {dialog === 'Edit profile' ? (
                  <>
                    <Field label="Display name">
                      <input
                        value={draft.name}
                        maxLength={50}
                        onChange={(e) => change({ name: e.target.value })}
                      />
                    </Field>
                    <ContextFields p={draft} change={change} />
                    <Field label="Biography">
                      <textarea
                        value={draft.bio}
                        maxLength={500}
                        onChange={(e) => change({ bio: e.target.value })}
                      />
                    </Field>
                  </>
                ) : dialog === 'Profile visibility' ? (
                  <Select
                    label="Visibility level"
                    value={draft.visibility}
                    options={visibility}
                    set={(visibility) => change({ visibility })}
                  />
                ) : (
                  <Preferences p={draft} change={change} />
                )}
                <Button
                  primary
                  disabled={!draft.name.trim()}
                  onClick={() => save({ ...draft, name: draft.name.trim() })}
                >
                  Save changes
                </Button>
              </>
            )}
          </Modal>
        )
      )}
    </Page>
  )
}
export function Settings() {
  const data = useData(),
    me = current(data)

  const [remove, set] = useState(false),
    [error, issue] = useState('')
  async function password(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const form = e.currentTarget
    const v = formValues(form)
    if (!validPassword(v.password) || v.password !== v.confirm)
      return issue(
        'Use matching passwords with at least 8 characters (72 at most), an uppercase letter and a number.',
      )
    issue('')
    if (await client.password(v.current, v.password)) form.reset()
  }
  function download() {
    const blob = new Blob(
      [
        JSON.stringify(
          {
            account: me,
            requests: connections(data),
            messages: data.messages.filter((m) => m.owner === me.id),
            academic: data.academic,
          },
          null,
          2,
        ),
      ],
      { type: 'application/json' },
    )
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = 'campusbridge-demo.json'
    a.click()
    setTimeout(() => URL.revokeObjectURL(a.href), 1000)
  }
  const logout = () => {
    client.logout()
  }
  return (
    <Page
      title="Settings"
      description="Manage your account security, privacy, blocked peers, and personal data."
      actions={<Button onClick={logout}>Sign out</Button>}
      compact
    >
      <div className="two outlined">
        <form
          className="panel"
          onSubmit={(e) => {
            e.preventDefault()
            const v = formValues(e.currentTarget)
            if (v.name.trim()) client.update({ name: v.name.trim(), email: v.email.toLowerCase() })
          }}
        >
          <h2>Account information</h2>
          <div className="grid gap-4">
            <Field label="Display name">
              <input name="name" required pattern=".*\S.*" defaultValue={me.name} maxLength={50} />
            </Field>
            <Field label="Email address">
              <input
                name="email"
                type="email"
                required
                pattern=".+@example[.]test"
                defaultValue={me.email}
              />
            </Field>
          </div>
          <Button primary type="submit" className="self-start">
            Save changes
          </Button>
        </form>
        <form className="panel" onSubmit={password}>
          <h2>Change password</h2>
          <Password current label="Current password" name="current" />
          <div className="grid sm:grid-cols-2 gap-4">
            <Password label="New password" />
            <Password label="Confirm new password" name="confirm" />
          </div>
          {error && (
            <p role="alert" className="text-danger">
              {error}
            </p>
          )}
          <Button type="submit" className="self-start">
            Update password
          </Button>
        </form>
      </div>
      <div className="two outlined">
        <div className="panel">
          <h2>Profile visibility</h2>
          <p>Control who can find your peer-learning profile in search results.</p>
          <Select
            label="Visibility level"
            value={me.visibility}
            set={(visibility) => client.update({ visibility })}
            options={visibility}
          />
        </div>
        <div className="panel">
          <h2>Learning preferences</h2>
          <p>
            {me.language} · {me.format} · {me.slot || 'No availability set'}
          </p>
          <Go className="self-start" to="/app/profile">
            Manage learning preferences
          </Go>
        </div>
      </div>
      <div className="two">
        <div className="panel">
          <h2>Blocked accounts</h2>
          <p>Blocked students cannot view your profile or send you connection requests.</p>
          {me.blocked.length ? (
            me.blocked.map((peer) => (
              <div className="between soft" key={peer.id}>
                {peer.name}
                <Button onClick={() => client.block(peer.id, false)}>Unblock</Button>
              </div>
            ))
          ) : (
            <div className="soft field">
              <b>No blocked accounts</b>
              <small>You have not blocked any students.</small>
            </div>
          )}
        </div>
        <div className="panel">
          <h2>Privacy and data management</h2>
          <p>Export your learning profile, saved choices and message history in JSON format.</p>
          <Button className="self-start" onClick={download}>
            <Download size={16} />
            Export personal data
          </Button>
        </div>
      </div>
      <div className="panel border-danger md:flex-row md:items-center md:justify-between">
        <div className="field">
          <h2 className="text-danger">Delete account</h2>
          <p>
            Permanently remove your demo profile, peer connections, and saved programme preferences.
          </p>
        </div>
        <div className="row">
          <Button onClick={logout}>Sign out</Button>
          <Button className="!bg-danger !text-white !border-ink" onClick={() => set(true)}>
            Delete account
          </Button>
        </div>
      </div>
      {remove && <DeleteAccount close={() => set(false)} />}
    </Page>
  )
}

function DeleteAccount({ close }: { close: () => void }) {
  const [error, issue] = useState('')
  return (
    <Modal title="Delete account" close={close}>
      <form
        className="stack gap-4"
        onSubmit={async (e) => {
          e.preventDefault()
          const password = String(formValues(e.currentTarget).password)
          if (!password) return issue('Enter your password to confirm deletion.')
          issue('')
          if (!(await client.remove(password))) return
          close()
        }}
      >
        <p>
          This removes your profile, connections, messages you can see and saved choices. It cannot
          be undone.
        </p>
        <Field label="Confirm your password">
          <input name="password" type="password" required autoComplete="current-password" />
        </Field>
        {error && (
          <p role="alert" className="text-danger">
            {error}
          </p>
        )}
        <div className="row justify-end">
          <Button onClick={close}>Cancel</Button>
          <Button type="submit" primary className="!bg-danger !text-white !border-ink">
            Delete my account
          </Button>
        </div>
      </form>
    </Modal>
  )
}
