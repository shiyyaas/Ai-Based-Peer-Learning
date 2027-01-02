import {
  useEffect,
  useRef,
  useState,
  cloneElement,
  useId,
  type ReactElement,
  type ReactNode,
  type ComponentProps,
} from 'react'
import { Link, useLocation } from 'react-router-dom'
import { X, Eye, EyeOff, Search, CheckCircle2, AlertCircle } from 'lucide-react'
import { client, useData } from './services/client'
import type { Profile } from './model'
export function Button({
  primary = false,
  className = '',
  ...props
}: ComponentProps<'button'> & { primary?: boolean }) {
  return (
    <button type="button" className={'pill ' + (primary ? 'solid ' : '') + className} {...props} />
  )
}
export function Go({
  primary = false,
  className = '',
  ...props
}: ComponentProps<typeof Link> & { primary?: boolean }) {
  return <Link className={'pill ' + (primary ? 'solid ' : '') + className} {...props} />
}
export function Avatar({ person, size = 56 }: { person: Profile; size?: number }) {
  const style = { width: size, height: size }
  const photo = person.photo
  const src = photo?.startsWith('data:image/jpeg;base64,')
    ? photo
    : photo && /^[a-zA-Z0-9_-]+$/.test(photo) ? '/' + photo + '.webp' : undefined
  return src ? (
    <img
      style={style}
      className="rounded-full object-cover border border-line shrink-0"
      src={src}
      alt=""
    />
  ) : (
    <span
      style={style}
      className="grid place-items-center shrink-0 rounded-full bg-primary-soft font-bold"
    >
      {person.name
        .split(' ')
        .slice(0, 2)
        .map((n) => n[0])}
    </span>
  )
}
export function Field({
  label,
  children,
  hint,
}: {
  label: string
  children: ReactElement<{ id?: string; 'aria-describedby'?: string }>
  hint?: string
}) {
  const id = useId()
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      {cloneElement(children, { id, 'aria-describedby': hint ? id + '-hint' : undefined })}
      {hint && <small id={id + '-hint'}>{hint}</small>}
    </div>
  )
}
export function Select({
  label,
  value,
  set,
  options,
  empty,
}: {
  label: string
  value: string
  set: (v: string) => void
  options: readonly string[]
  empty?: string
}) {
  return (
    <Field label={label}>
      <select value={value} onChange={(e) => set(e.target.value)}>
        {empty && <option value="">{empty}</option>}
        {options.map((o) => (
          <option key={o}>{o}</option>
        ))}
      </select>
    </Field>
  )
}
export function SearchBox({
  value,
  set,
  label,
}: {
  value: string
  set: (v: string) => void
  label: string
}) {
  return (
    <label className="relative block flex-1 min-w-0">
      <Search className="absolute top-3 left-3 text-muted" size={19} />
      <input
        type="search"
        aria-label={label}
        placeholder={label}
        className="!pl-10 !rounded-full"
        value={value}
        onChange={(e) => set(e.target.value)}
      />
    </label>
  )
}
export function Tabs({
  items,
  value,
  onChange,
  label,
}: {
  items: readonly string[]
  value: string
  onChange: (s: string) => void
  label: string
}) {
  return (
    <div role="group" aria-label={label} className="row gap-2">
      {items.map((s) => (
        <Button
          key={s}
          primary={value === s}
          aria-pressed={value === s}
          onClick={() => onChange(s)}
        >
          {s}
        </Button>
      ))}
    </div>
  )
}
export function Steps({ items }: { items: string[] }) {
  return (
    <nav
      aria-label="Sections"
      className="panel grid gap-3 grid-cols-2 md:grid-cols-[repeat(auto-fit,minmax(160px,1fr))]"
    >
      {items.map((s, i) => (
        <a key={s} href={'#step-' + i} className="soft row text-ink text-sm hover:bg-primary-soft">
          <span className="grid place-items-center w-8 h-8 rounded-full bg-primary text-white">
            {i + 1}
          </span>
          {s}
        </a>
      ))}
    </nav>
  )
}
export function Password({
  label = 'Password',
  name = 'password',
  current = false,
}: {
  label?: string
  name?: string
  current?: boolean
}) {
  const [show, set] = useState(false)
  return (
    <div className="relative">
      <Field label={label}>
        <input
          required
          name={name}
          type={show ? 'text' : 'password'}
          autoComplete={current ? 'current-password' : 'new-password'}
          className="!pr-12"
          placeholder={current ? 'Enter your current password' : 'Enter a password'}
        />
      </Field>
      <button
        type="button"
        className="absolute right-1 bottom-1 p-3 text-muted"
        aria-label={(show ? 'Hide ' : 'Show ') + label}
        aria-pressed={show}
        onClick={() => set(!show)}
      >
        {show ? <EyeOff size={18} /> : <Eye size={18} />}
      </button>
    </div>
  )
}
export function Modal({
  title,
  close,
  children,
}: {
  title: string
  close: () => void
  children: ReactNode
}) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const el = ref.current!
    el.showModal()
    return () => el.close()
  }, [])
  return (
    <dialog
      ref={ref}
      aria-labelledby="dialog-heading"
      onCancel={close}
      className="panel strong w-[480px] not-open:hidden"
    >
      <div className="between">
        <h2 id="dialog-heading">{title}</h2>
        <button type="button" aria-label="Close" className="p-2" onClick={close}>
          <X />
        </button>
      </div>
      {children}
      <Feedback inline />
    </dialog>
  )
}
export function Confirm({
  title,
  text,
  action,
  close,
}: {
  title: string
  text: string
  action: () => void
  close: () => void
}) {
  return (
    <Modal title={title} close={close}>
      <p>{text}</p>
      <div className="row justify-end">
        <Button onClick={close}>Cancel</Button>
        <Button
          primary
          onClick={() => {
            close()
            action()
          }}
        >
          Confirm
        </Button>
      </div>
    </Modal>
  )
}
export function Feedback({ inline = false }) {
  const { notice, error } = useData()
  useEffect(() => {
    if (!notice || inline) return
    const id = setTimeout(() => client.dismiss(), 4500)
    return () => clearTimeout(id)
  }, [notice, inline])
  if (!error && (!notice || inline)) return null
  return (
    <div
      role={error ? 'alert' : 'status'}
      className={
        'banner bg-surface ' +
        (inline ? '' : 'fixed z-50 bottom-4 left-4 right-4 max-w-lg mx-auto shadow-lg ') +
        (error ? 'text-danger' : 'text-success')
      }
    >
      {error ? <AlertCircle size={18} /> : <CheckCircle2 size={18} />}
      <span className="flex-1">{error || notice}</span>
      <button aria-label="Dismiss" onClick={() => client.dismiss()}>
        <X size={18} />
      </button>
    </div>
  )
}
export function Empty({ children }: { children: ReactNode }) {
  return <div className="panel items-center text-center py-8">{children}</div>
}
export function Scroll() {
  const { pathname, hash } = useLocation()
  useEffect(() => {
    if (hash) document.getElementById(hash.slice(1))?.scrollIntoView()
    else window.scrollTo(0, 0)
  }, [pathname, hash])
  return null
}
/**
 * Height of the visible viewport in pixels.
 *
 * `100dvh` handles a collapsing address bar, but a browser that overlays the
 * on-screen keyboard (iOS Safari) leaves the layout viewport at full height, so
 * a bottom-anchored composer would sit under the keyboard. The visual viewport
 * shrinks in both cases, so the shell uses it as its pixel height.
 */
export function useShellHeight(): number | undefined {
  const [height, setHeight] = useState<number>()
  useEffect(() => {
    const viewport = window.visualViewport
    if (!viewport) return
    const sync = () => setHeight(Math.round(viewport.height))
    sync()
    viewport.addEventListener('resize', sync)
    viewport.addEventListener('scroll', sync)
    return () => {
      viewport.removeEventListener('resize', sync)
      viewport.removeEventListener('scroll', sync)
    }
  }, [])
  return height
}
// bcrypt truncates at 72 bytes, so the API rejects anything longer; the form
// checks the same byte count to avoid a server round trip for a lost cause.
export const PASSWORD_MAX_BYTES = 72
export const validPassword = (s: string) =>
  s.length >= 8 &&
  new TextEncoder().encode(s).length <= PASSWORD_MAX_BYTES &&
  /[A-Z]/.test(s) &&
  /\d/.test(s)
export const formValues = (form: HTMLFormElement) =>
  Object.fromEntries(new FormData(form)) as Record<string, string>
