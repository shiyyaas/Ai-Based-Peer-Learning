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
  PanelLeftOpen,
  X,
} from 'lucide-react'
import { client, current, connections, useData, visible } from './services/client'
import { Avatar, Go, useShellHeight } from './ui'
function Brand({ admin = false, recovery = false, compact = false }: { admin?: boolean; recovery?: boolean; compact?: boolean }) {
  return (
    <Link
      to={admin ? '/admin' : '/'}
      className="flex flex-nowrap items-center gap-2 min-w-0 text-ink hover:no-underline"
      title={compact ? (admin ? 'CampusBridge Admin' : 'CampusBridge') : undefined}
    >
      <span
        className={
          (compact ? 'w-7 h-7 ' : 'w-3.5 h-3.5 ') +
          'shrink-0 rounded-full border border-ink ' +
          (admin ? 'bg-inverse' : 'bg-primary')
        }
      />
      <span className={compact ? 'sr-only' : 'flex flex-col leading-none min-w-0'}>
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
    [collapsed, collapse] = useState(() => {
      try {
        return localStorage.getItem('campusbridge.sidebar.collapsed') === 'true'
      } catch {
        return false
      }
    })
  const toggleSidebar = () => {
    const next = !collapsed
    collapse(next)
    try {
      localStorage.setItem('campusbridge.sidebar.collapsed', String(next))
    } catch {
      // The sidebar still works when browser storage is unavailable.
    }
  }
  const location = useLocation()
  // The messaging workspace owns the viewport height instead of growing the
  // document, so its header and composer stay put while the thread scrolls.
  const fill = location.pathname === '/app/messages'
  const shellHeight = useShellHeight()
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
  const badgeFor = (label: string) =>
    admin
      ? ['Reports and Moderation'].includes(label)
        ? pending
        : 0
      : label === 'Requests'
        ? pending
        : label === 'Messages'
          ? data.unread
          : 0
  const links = admin
    ? [
        [LayoutDashboard, 'Overview', '/admin'],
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
  const link = ([Icon, label, to]: [typeof Users, string, string], compact: boolean) => {
    const count = badgeFor(label)
    const hasBadge = count > 0
    return (
      <NavLink
        to={to}
        end={
          to === '/app' ||
          to === '/admin' ||
          (to === '/app/education' && location.pathname.endsWith('/saved'))
        }
        className={'navlink' + (compact ? ' relative justify-center !gap-0 !px-0' : '')}
        key={to}
        onClick={() => set(false)}
        aria-label={compact ? label + (hasBadge ? ' (' + count + ' new)' : '') : undefined}
        title={compact ? label + (hasBadge ? ' (' + count + ' new)' : '') : undefined}
      >
        <Icon size={20} aria-hidden="true" />
        {!compact && <span>{label}</span>}
        {hasBadge && (
          <span
            className={compact
              ? 'absolute -top-0.5 -right-0.5 rounded-full min-w-5 px-1 text-[10px] leading-5 text-center bg-primary text-white'
              : 'ml-auto rounded-full px-2 bg-primary text-white'}
          >
            {count > 99 ? '99+' : count}
            <span className="sr-only"> new</span>
          </span>
        )}
      </NavLink>
    )
  }
  const navigation = (compact = false) => (
    <nav className="flex flex-col gap-1 flex-1" aria-label={admin ? 'Administration' : 'Workspace'}>
      {(links as [typeof Users, string, string][]).slice(0, admin ? 3 : 6).map((item) => link(item, compact))}
      <div className="mt-auto pt-6">
        <div className="rule">
          {admin ? (
            <button
              className={'navlink w-full' + (compact ? ' justify-center !gap-0 !px-0' : '')}
              onClick={signOut}
              aria-label={compact ? 'Sign out' : undefined}
              title={compact ? 'Sign out' : undefined}
            >
              <LogOut size={20} aria-hidden="true" />
              {!compact && 'Sign out'}
            </button>
          ) : (
            (links as [typeof Users, string, string][]).slice(6).map((item) => link(item, compact))
          )}
        </div>
      </div>
    </nav>
  )
  return (
    <div
      className={'flex ' + (fill ? 'h-dvh overflow-hidden' : 'min-h-screen')}
      style={fill && shellHeight ? { height: shellHeight } : undefined}
    >
      <aside
        id="workspace-sidebar"
        data-collapsed={collapsed}
        className={'hidden lg:flex flex-col overflow-y-auto shrink-0 bg-surface border-r border-line ' +
          (fill ? 'h-full ' : 'sticky top-0 h-screen ') +
          (collapsed ? 'w-20 p-3 gap-6' : 'w-64 p-6 gap-8')}
      >
        <div className={'flex items-center ' + (collapsed ? 'flex-col gap-3' : 'justify-between')}>
          <Brand admin={admin} compact={collapsed} />
          <button
            type="button"
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            aria-expanded={!collapsed}
            aria-controls="workspace-sidebar"
            title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            onClick={toggleSidebar}
            className="p-2 rounded-md text-muted hover:bg-container"
          >
            {collapsed ? <PanelLeftOpen size={18} /> : <PanelLeftClose size={18} />}
          </button>
        </div>
        {navigation(collapsed)}
      </aside>
      <div className={'flex-1 min-w-0 ' + (fill ? 'flex min-h-0 flex-col' : '')}>
        <div className="shrink-0 lg:hidden bg-surface px-4 py-3 border-b border-line">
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
          {open && <div className="pt-4">{navigation()}</div>}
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
  fill = false,
}: {
  title: string
  description?: string
  actions?: ReactNode
  children: ReactNode
  compact?: boolean
  /** Own the viewport height instead of growing the document (messaging). */
  fill?: boolean
}) {
  const me = current(useData())

  return (
    <>
      <header className="shrink-0 bg-surface border-b border-line px-4 md:px-8 py-4">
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
          fill
            ? 'flex w-full max-w-[1400px] mx-auto flex-1 min-h-0 flex-col px-2 py-2 md:px-4 md:py-3 ' +
              (compact ? 'gap-4' : 'gap-6')
            : 'max-w-screen-xl mx-auto px-4 md:px-8 py-6 md:py-8 stack ' +
              (compact ? 'gap-6' : 'md:gap-8')
        }
      >
        {children}
      </main>
    </>
  )
}
