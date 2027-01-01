import { useState, type FormEvent } from 'react'
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router-dom'
import { ArrowRight, Users, GraduationCap, Info, CheckCircle2 } from 'lucide-react'
import { client, current } from '../services/client'
import { demoPassword } from '../mock/fixtures'
import { Button, Go, Password, Field, Tabs, formValues, validPassword } from '../ui'
const modules = [
  [
    Users,
    'Peer learning network',
    'Find compatible students to teach or learn specific subjects. Share study goals and exchange notes in one-on-one conversations.',
    'Teach & learn subjects',
    'Direct peer requests',
  ],
  [
    GraduationCap,
    'Higher education discovery',
    'Discover suitable colleges and degree courses based on your academic qualifications, subject interests, preferred location, and tuition budget.',
    'Qualification filters',
    'Location & budget',
  ],
] as const
const steps = [
  [
    'Create your account',
    'Register with your email and set up your learning subjects, academic background, and study preferences inside your dashboard.',
  ],
  [
    'Browse peers and courses',
    'Filter compatible study partners by subject or explore universities by entry requirements and location.',
  ],
  [
    'Connect and shortlist',
    'Send peer connection requests, message study partners, and keep your saved college choices organised in one workspace.',
  ],
]
export function Landing() {
  return (
    <main className="max-w-screen-xl w-full mx-auto px-4 md:px-8 py-12 stack gap-12">
      <section className="grid lg:grid-cols-2 items-center gap-8">
        <div className="stack items-start">
          <h1 className="text-[32px] leading-[38px] md:text-[48px] md:leading-[54px] tracking-[-.75px] text-balance">
            Master any subject and discover your ideal university
          </h1>
          <p className="text-lg text-pretty">
            Connect with compatible peers to teach or learn subjects, and explore higher education
            courses tailored to your academic qualifications, interests, location, and budget.
          </p>
          <div className="row gap-4">
            <Go to="/register" primary className="!px-6 !py-3 !text-base">
              Get started <ArrowRight size={18} />
            </Go>
            <a className="pill !px-6 !py-3 !text-base !border" href="#how-it-works">
              How it works
            </a>
          </div>
        </div>
        <div className="strong rounded-xl p-2 bg-surface">
          <img
            className="w-full h-80 md:h-96 object-cover rounded-lg"
            src="/hero.webp"
            alt="University students studying together at a library table"
          />
        </div>
      </section>
      <section className="stack">
        <div className="field">
          <h2 className="display">Core platform modules</h2>
          <p>
            Two focused tools designed to support collaborative study and transparent university
            planning.
          </p>
        </div>
        <div className="two">
          {modules.map(([Icon, title, desc, x, y], i) => (
            <article key={title} className="panel md:p-8 gap-6 justify-between">
              <div
                className={
                  'w-12 h-12 rounded-md grid place-items-center ' +
                  (i ? 'bg-secondary' : 'bg-primary-soft text-primary')
                }
              >
                <Icon />
              </div>
              <div className="field">
                <h2>{title}</h2>
                <p>{desc}</p>
              </div>
              <div className="row gap-2">
                <span className="tag">{x}</span>
                <span className="tag">{y}</span>
              </div>
            </article>
          ))}
        </div>
      </section>
      <section id="how-it-works" className="panel md:p-8 gap-6">
        <div className="field">
          <h2 className="display">How CampusBridge works</h2>
          <p>Start in three straightforward steps without clutter or guesswork.</p>
        </div>
        <div className="three md:gap-6">
          {steps.map(([title, desc], i) => (
            <article key={title} className="soft md:p-6 field gap-2">
              <span className="grid place-items-center w-9 h-9 rounded-full bg-primary text-white text-sm font-semibold">
                {i + 1}
              </span>
              <h3 className="heading">{title}</h3>
              <p>{desc}</p>
            </article>
          ))}
        </div>
      </section>
    </main>
  )
}
export function Auth({ mode }: { mode: 'login' | 'register' | 'recover' }) {
  const register = mode === 'register',
    recover = mode === 'recover'
  const [params] = useSearchParams()
  const token = recover ? (params.get('token') ?? '') : ''
  const [error, setError] = useState(''),
    [sent, setSent] = useState(''),
    [busy, setBusy] = useState(false)
  const navigate = useNavigate(),
    location = useLocation()
  const title = register ? 'Create account' : recover ? 'Reset Your Password' : 'Sign in'
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const values = formValues(e.currentTarget)
    setError('')
    if (recover && !token) {
      const email = values.email.trim().toLowerCase()
      if (!email) return setError('Enter the email address for your account.')
      if (email !== values.confirmEmail.trim().toLowerCase())
        return setError('The email addresses must match.')
      setBusy(true)
      const ok = await client.recover(email)
      setBusy(false)
      if (ok) setSent(email)
      return
    }
    if (recover) {
      if (!validPassword(values.password))
        return setError('Use at least 8 characters (72 at most), an uppercase letter and a number.')
      if (values.password !== values.confirm) return setError('Passwords must match.')
      setBusy(true)
      const ok = await client.reset(token, values.password)
      setBusy(false)
      if (ok) navigate('/login', { replace: true })
      return
    }
    const email = values.email.trim().toLowerCase(),
      password = values.password
    if (register && !values.name.trim()) return setError('Enter a display name.')
    if (register) {
      if (!validPassword(password))
        return setError('Use at least 8 characters (72 at most), an uppercase letter and a number.')
      if (password !== values.confirm) return setError('Passwords must match.')
    }
    setBusy(true)
    const ok = register
      ? await client.register(values.name, { email, password })
      : await client.login({ email, password })
    setBusy(false)
    if (!ok) return
    if (register) return navigate('/app/onboarding', { replace: true })
    const me = current(client.snapshot())
    navigate(location.state?.from || (me?.role === 'admin' ? '/admin' : '/app'), { replace: true })
  }
  return (
    <main
      className={
        'max-w-screen-xl w-full mx-auto px-4 md:px-8 flex justify-center items-center ' +
        (recover ? 'py-6 flex-1' : 'py-12')
      }
    >
      <section
        className={
          'auth panel strong outlined ' + (register ? '!max-w-lg' : recover ? '!max-w-none' : '')
        }
      >
        <header className="field">
          <h1 className="display">{title}</h1>
          <p className="max-w-prose">
            {register
              ? 'Join CampusBridge to connect with learning peers and discover higher education courses.'
              : recover
                ? token
                  ? 'Choose a new password for your CampusBridge account.'
                  : 'Enter the email address for your account and we will send reset instructions.'
                : 'Enter your student credentials to access your CampusBridge workspace.'}
          </p>
        </header>
        <form key={token} className="flex flex-col gap-4" onSubmit={submit}>
          {recover && (
            <>
              <h2 className="text-[26px] leading-8">Account Recovery</h2>
              <div role="status" className="banner">
                <Info className="text-primary" size={20} />
                {token
                  ? 'Reset link verified. Choose a new password below.'
                  : sent
                    ? 'If ' + sent + ' has an account, reset instructions are on their way.'
                    : 'Enter your account email to receive reset instructions.'}
              </div>
            </>
          )}
          {(register || token) && (
            <small>Use a password you do not use anywhere else.</small>
          )}
          {error && (
            <div className="banner text-danger" role="alert">
              {error}
            </div>
          )}
          {register && (
            <Field label="Display name" hint="Name shown to other students">
              <input name="name" required maxLength={50} placeholder="Your name" />
            </Field>
          )}
          {!token && !sent && (
            <Field
              label={register ? 'Email address' : recover ? 'Email Address' : 'Email'}
              hint={
                register
                  ? 'You will use this address to sign in'
                  : 'Use the email associated with your account'
              }
            >
              <input
                name="email"
                type="email"
                required
                placeholder="you@example.com"
                autoComplete="email"
              />
            </Field>
          )}
          {recover && !token && !sent ? (
            <Field label="Confirm Email" hint="Re-enter your email to prevent typos">
              <input type="email" name="confirmEmail" required placeholder="you@example.com" />
            </Field>
          ) : sent ? null : (
            <>
              {!register && !recover && (
                <Link to="/recover" className="self-end text-sm">
                  Forgot password?
                </Link>
              )}
              <Password
                current={!register && !recover}
                label={token ? 'New password' : 'Password'}
              />
              {(register || token) && (
                <>
                  <div className="field text-sm text-muted">
                    {['At least 8 characters', 'Includes an uppercase letter and a number'].map(
                      (s) => (
                        <span key={s} className="row gap-2">
                          <CheckCircle2 size={16} />
                          {s}
                        </span>
                      ),
                    )}
                  </div>
                  <Password label="Confirm password" name="confirm" />
                </>
              )}
            </>
          )}
          {register && (
            <>
              <label className="flex gap-2 items-start">
                <input type="checkbox" required />I confirm that I am 18 years of age or older.
              </label>
              <label className="flex gap-2 items-start">
                <input type="checkbox" required />
                <span>
                  I acknowledge and agree to the <Link to="/privacy">Privacy Policy</Link> and{' '}
                  <Link to="/privacy?tab=terms">Terms of Service</Link>.
                </span>
              </label>
            </>
          )}
          <div className={recover ? 'row' : 'grid'}>
            <Button type="submit" primary disabled={busy}>
              {busy
                ? 'Please wait…'
                : recover
                  ? token
                    ? 'Reset password'
                    : 'Send reset link'
                  : title}
              <ArrowRight size={18} />
            </Button>
            {recover && <Go to="/login">Cancel</Go>}
          </div>
        </form>
        {recover ? (
          <div className="between">
            <small>
              Remembered your credentials? Head back to sign in to access your peer study sessions
              and saved college recommendations.
            </small>
            <Link to="/login">Back to sign in</Link>
          </div>
        ) : (
          <>
            <p className="text-center text-sm">
              {register ? 'Already have an account? ' : 'New to CampusBridge? '}
              <Link to={register ? '/login' : '/register'}>
                {register ? 'Sign in' : 'Create account'}
              </Link>
            </p>
            {!register && import.meta.env.DEV && (
              <details className="text-sm">
                <summary className="font-semibold text-primary">Seeded test accounts</summary>
                <p>Student — student@example.test</p>
                <p>Admin — admin@example.test</p>
                <p>Seeded password — {demoPassword}</p>
              </details>
            )}
          </>
        )}
      </section>
    </main>
  )
}
const privacy = [
  [
    'Student profile visibility',
    'Students control whether their peer-learning profile is visible to all demo students, restricted to their own university, or hidden from search results.',
  ],
  [
    'Academic data & qualifications',
    'Marks, examination details and budget preferences stay in memory for this visit and are separate from your public peer-learning profile.',
  ],
  [
    'Peer messaging & safety',
    'Direct messaging requires an accepted connection. You may block or report another account from a profile or conversation header.',
  ],
  [
    'Account deletion & data export',
    'Export your demo data or delete your account from Settings. Deletion removes your profile, saved preferences and connection history.',
  ],
]
const terms = [
  [
    'Eligibility (18+)',
    'Accounts are available to learners aged 18 or older. Use fictional profiles and qualifications in this demo.',
  ],
  [
    'Responsible usage',
    'Peer learning is intended for collaborative study, concept review and academic support. Harassment, academic dishonesty and spam are prohibited.',
  ],
  [
    'Higher-education guidance',
    'Course listings and eligibility checks are illustrative. CampusBridge does not submit university applications or guarantee admission outcomes.',
  ],
]
export function Legal() {
  const [params, set] = useSearchParams(),
    isTerms = params.get('tab') === 'terms',
    sections = isTerms ? terms : privacy
  return (
    <main className="max-w-screen-xl w-full mx-auto px-4 md:px-8 py-12 stack gap-8">
      <header className="stack gap-3">
        <h1 className="display">Privacy Policy &amp; Terms of Service</h1>
        <p className="max-w-prose">
          Demo documentation outlining how CampusBridge handles student profiles, academic
          qualifications, peer messaging and account controls.
        </p>
        <Tabs
          label="Legal documents"
          items={['Privacy Policy', 'Terms of Service']}
          value={isTerms ? 'Terms of Service' : 'Privacy Policy'}
          onChange={(v) => set(v === 'Privacy Policy' ? {} : { tab: 'terms' })}
        />
      </header>
      <div className="grid lg:grid-cols-3 gap-8 items-start">
        <nav className="panel gap-2" aria-label="Table of contents">
          <h2>Table of contents</h2>
          {sections.map(([s], i) => (
            <a key={s} className="text-sm text-ink py-2" href={'#section-' + i}>
              {i + 1}. {s}
            </a>
          ))}
        </nav>
        <article className="panel lg:col-span-2 md:p-8 gap-8">
          {sections.map(([s, body], i) => (
            <section key={s} id={'section-' + i} className={'field ' + (i ? 'rule' : '')}>
              <h2>
                {i + 1}. {s}
              </h2>
              <p className="max-w-prose">{body}</p>
            </section>
          ))}
        </article>
      </div>
    </main>
  )
}
