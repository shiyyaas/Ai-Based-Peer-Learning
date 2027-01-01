import { useState, type ReactNode } from 'react'
import { Link, NavLink, Navigate, Outlet, useLocation } from 'react-router-dom'
import {
  Menu,
  LayoutDashboard,
  Users,
  UserPlus,
  MessageSquare,
  GraduationCap,
  Bookmark,
  UserCircle,
  Settings,
  LogOut,
  Shield,
  Boxes,
  PanelLeftClose,
  X,
} from 'lucide-react'
import { client, current, connections, useData, visible } from './services/client'
import { Avatar, Go } from './ui'
function Brand({ admin = false, recovery = false }: { admin?: boolean; recovery?: boolean }) {
  return (
    <Link
      to={admin ? '/admin' : '/'}
      className="flex flex-nowrap items-center gap-2 min-w-0 text-ink hover:no-underline"
    >
      <span
        className={
          'w-3.5 h-3.5 shrink-0 rounded-full border border-ink ' +
          (admin ? 'bg-inverse' : 'bg-primary')
        }
      />
      <span className="flex flex-col leading-none min-w-0">
        <h2 className="whitespace-nowrap leading-6">{recovery ? 'EduMatch' : 'CampusBridge'}</h2>
        {admin && (
          <span className="text-[11px] font-semibold uppercase tracking-wider text-muted">
            Admin
          </span>
        )}
      </span>
    </Link>
  )
}
export function PublicLayout() {
  const { pathname } = useLocation()
  const [open, set] = useState(false)
  const recovery = pathname === '/recover'
  const nav = (
    <>
      <NavLink to="/" className={pathname === '/' ? 'text-primary' : 'text-muted'}>
        Home
      </NavLink>
      {recovery && (
        <>
          <Link to="/app/peers">Peers</Link>
          <Link to="/app/education">Colleges</Link>
        </>
      )}
      <Link to="/#how-it-works" className="text-muted">
        How it works
      </Link>
    </>
  )
  const actions = (
    <>
      <Link
        className={pathname === '/login' ? 'px-3 py-2 text-primary' : 'px-3 py-2 text-ink'}
        to="/login"
      >
        Sign in
      </Link>
      {!recovery && (
        <Go to="/register" primary className="!px-6">
          Get started
        </Go>
      )}
    </>
  )
  const legal = (
    <>
      <Link to="/privacy">Privacy</Link>
      <Link to="/privacy?tab=terms">Terms</Link>
    </>
  )
  return (
    <div className="min-h-screen flex flex-col justify-between">
      <header className="w-full max-w-screen-xl mx-auto px-4 md:px-8 pt-6 text-sm">
        <nav
          aria-label="Primary"
          className="between gap-1 rounded-full bg-surface strong px-5 md:px-6 py-3"
        >
          <div className="row gap-8">
            <Brand recovery={recovery} />
            <div className="hidden md:flex gap-6 items-center">{nav}</div>
          </div>
          <div className="hidden md:flex items-center gap-4">{actions}</div>
          <button
            type="button"
            aria-label="Toggle navigation"
            aria-expanded={open}
            onClick={() => set(!open)}
            className="md:hidden p-2"
          >
            {open ? <X /> : <Menu />}
          </button>
        </nav>
        {open && (
          <nav
            aria-label="Mobile"
            className="md:hidden panel strong mt-2 items-start"
            onClick={() => set(false)}
          >
            {nav}
            {actions}
          </nav>
        )}
      </header>
      <Outlet />
      <footer className={'bg-inverse text-white text-sm ' + (recovery ? 'rounded-t-xl' : '')}>
        <div
          className={
            'max-w-screen-xl mx-auto px-4 md:px-8 stack ' +
            (pathname === '/' || recovery ? 'py-8' : 'py-6')
          }
        >
          {recovery && (
            <div className="three">
              <div className="field">
                <b>Platform</b>
                <Link to="/app/peers">Find peers</Link>
                <Link to="/app/education">Higher Ed</Link>
              </div>
              <div className="field">
                <b>Resources</b>
                <Link to="/#how-it-works">How it works</Link>
                <Link to="/login">Sign in</Link>
              </div>
              <div className="field">
                <b>Legal</b>
                {legal}
              </div>
            </div>
          )}
          <div className="between">
            <div className="field">
              {pathname === '/' && <h2>CampusBridge</h2>}
              <span className="text-primary-soft">
                © 2026 {recovery ? 'EduMatch Platform' : 'CampusBridge'} Inc. All rights reserved.
              </span>
            </div>
            {!recovery && (
              <div className="row gap-6">
                {pathname === '/' && (
                  <>
                    <Link to="/#how-it-works">How it works</Link>
                    <Link to="/login">Sign in</Link>
                  </>
                )}
                {legal}
              </div>
            )}
          </div>
        </div>
      </footer>
    </div>
  )
}
export function Workspace({ admin = false }: { admin?: boolean }) {
  const data = useData(),
    me = current(data)
  const [open, set] = useState(false),
    [collapsed, collapse] = useState(false)
  const location = useLocation()
  if (!data.ready)
    return (
      <div className="grid min-h-screen place-items-center bg-canvas">
        <p role="status" className="text-muted">
          Loading your workspace…
        </p>
      </div>
    )
  if (!me)
    return (
      <Navigate
        to="/login"
        state={data.signedOut ? undefined : { from: location.pathname + location.search }}
        replace
      />
    )
  if ((me.role === 'admin') !== admin) return <Navigate to={admin ? '/app' : '/admin'} replace />
  const pending = admin
    ? data.reports.filter((r) => ['Pending', 'In Review'].includes(r.status)).length
    : connections(data).filter(
        (r) =>
          r.sender === 'peer' &&
          r.status === 'Pending' &&
          visible(data).some((p) => p.id === r.peer),
      ).length
  const links = admin
    ? [
        [Shield, 'Overview', '/admin'],
        [Boxes, 'Catalogue Management', '/admin/catalogue'],
        [Shield, 'Reports and Moderation', '/admin/reports'],
      ]
    : [
        [LayoutDashboard, 'Overview', '/app'],
        [Users, 'Find peers', '/app/peers'],
        [UserPlus, 'Requests', '/app/requests'],
        [MessageSquare, 'Messages', '/app/messages'],
        [GraduationCap, 'Higher education', '/app/education'],
        [Bookmark, 'Saved choices', '/app/education/saved'],
        [UserCircle, 'Profile', '/app/profile'],
        [Settings, 'Settings', '/app/settings'],
      ]
  const signOut = () => {
    client.logout()
  }
  const link = ([Icon, label, to]: [typeof Users, string, string]) => (
    <NavLink
      to={to}
      end={
        to === '/app' ||
        to === '/admin' ||
        (to === '/app/education' && location.pathname.endsWith('/saved'))
      }
      className="navlink"
      key={to}
      onClick={() => set(false)}
    >
      <Icon size={20} />
      <span>{label}</span>
      {pending > 0 && ['Requests', 'Reports and Moderation'].includes(label) && (
        <span className="ml-auto rounded-full px-2 bg-primary text-white">{pending}</span>
      )}
    </NavLink>
  )
  const navigation = (
    <nav className="flex flex-col gap-1 flex-1" aria-label={admin ? 'Administration' : 'Workspace'}>
      {(links as [typeof Users, string, string][]).slice(0, admin ? 3 : 6).map(link)}
      <div className="mt-auto pt-6">
        <div className="rule">
          {admin ? (
            <button className="navlink w-full" onClick={signOut}>
              <LogOut size={20} />
              Sign out
            </button>
          ) : (
            (links as [typeof Users, string, string][]).slice(6).map(link)
          )}
        </div>
      </div>
    </nav>
  )
  return (
    <div className="flex min-h-screen">
      {!collapsed && (
        <aside className="hidden lg:flex flex-col sticky top-0 h-screen overflow-auto w-64 shrink-0 bg-surface border-r border-line p-6 gap-8">
          <div className="flex items-center justify-between">
            <Brand admin={admin} />
            <button
              aria-label="Collapse sidebar"
              onClick={() => collapse(true)}
              className="p-1 text-muted"
            >
              <PanelLeftClose size={18} />
            </button>
          </div>
          {navigation}
        </aside>
      )}
      <div className="flex-1 min-w-0">
        <div
          className={(collapsed ? '' : 'lg:hidden ') + 'bg-surface px-4 py-3 border-b border-line'}
        >
          <div className="between">
            <Brand admin={admin} />
            <button
              aria-label="Workspace menu"
              aria-expanded={open}
              onClick={() => set(!open)}
              className="p-2"
            >
              {open ? <X /> : <Menu />}
            </button>
          </div>
          {open && (
            <div className="pt-4">
              {navigation}
              {collapsed && (
                <button
                  onClick={() => {
                    set(false)
                    collapse(false)
                  }}
                  className="quiet hidden lg:block"
                >
                  Expand sidebar
                </button>
              )}
            </div>
          )}
        </div>
        <Outlet />
      </div>
    </div>
  )
}
export function Page({
  title,
  description,
  actions,
  children,
  compact = false,
}: {
  title: string
  description?: string
  actions?: ReactNode
  children: ReactNode
  compact?: boolean
}) {
  const me = current(useData())

  return (
    <>
      <header className="bg-surface border-b border-line px-4 md:px-8 py-4">
        <div className="max-w-screen-xl mx-auto between">
          <div className="field">
            <h1>{title}</h1>
            {description && <small>{description}</small>}
          </div>
          {actions !== undefined
            ? actions
            : me.role === 'student' && (
                <div className="row">
                  <Link
                    to="/app/profile"
                    className="row gap-2 rounded-full border border-line bg-background p-1.5 pr-4 text-ink text-sm"
                  >
                    <Avatar person={me} size={32} />
                    {me.name}
                  </Link>
                  <button
                    className="quiet"
                    onClick={() => {
                      client.logout()
                    }}
                  >
                    Sign out
                  </button>
                </div>
              )}
        </div>
      </header>
      <main
        className={
          'max-w-screen-xl mx-auto px-4 md:px-8 py-6 md:py-8 stack ' +
          (compact ? 'gap-6' : 'md:gap-8')
        }
      >
        {children}
      </main>
    </>
  )
}
