import { NavLink, Outlet } from 'react-router-dom'
import { Bell, LayoutDashboard, LogOut, Menu, Search, Settings, Shield, Users, Briefcase, Calendar, FileText } from 'lucide-react'
import { useState } from 'react'

const nav = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/candidates', label: 'Candidates', icon: Users },
  { to: '/pipeline', label: 'Pipeline', icon: Briefcase },
  { to: '/interviews', label: 'Interviews', icon: Calendar },
  { to: '/reports', label: 'Reports', icon: FileText },
  { to: '/employees', label: 'Employees', icon: Shield },
  { to: '/settings', label: 'Settings', icon: Settings },
]

export default function AppShell() {
  const [collapsed, setCollapsed] = useState(false)
  return (
    <div className="min-h-screen bg-radial-grid bg-base text-slate-100">
      <div className="flex min-h-screen">
        <aside className={`${collapsed ? 'w-20' : 'w-72'} transition-all duration-300 border-r border-white/10 bg-panel/60 backdrop-blur-xl`}>
          <div className="h-16 px-4 flex items-center justify-between border-b border-white/10">
            <div className="flex items-center gap-3">
              <div className="h-9 w-9 rounded-xl bg-gradient-to-br from-accent to-accent2 grid place-items-center font-bold">K</div>
              {!collapsed && <div><div className="font-semibold">KforceTech ATS</div><div className="text-xs text-slate-400">Intelligent Recruitment</div></div>}
            </div>
            <button onClick={() => setCollapsed(v => !v)} className="p-2 rounded-lg hover:bg-white/5"><Menu size={18} /></button>
          </div>
          <nav className="p-3 space-y-1">
            {nav.map(({ to, label, icon: Icon }) => (
              <NavLink key={to} to={to} end={to === '/'} className={({ isActive }) => `flex items-center gap-3 px-3 py-2.5 rounded-xl transition ${isActive ? 'bg-accent/15 text-white glow-border' : 'text-slate-300 hover:bg-white/5 hover:text-white'}`}>
                <Icon size={18} />
                {!collapsed && <span>{label}</span>}
              </NavLink>
            ))}
          </nav>
        </aside>
        <div className="flex-1 min-w-0">
          <header className="h-16 border-b border-white/10 bg-panel/40 backdrop-blur-xl px-6 flex items-center gap-4">
            <div className="flex-1 max-w-xl relative">
              <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
              <input className="w-full bg-white/5 border border-white/10 rounded-xl pl-9 pr-3 py-2 text-sm outline-none focus:border-accent/50" placeholder="Search candidates, employees, interviews..." />
            </div>
            <button className="relative p-2 rounded-xl hover:bg-white/5 border border-white/10"><Bell size={18} /><span className="absolute -top-1 -right-1 text-[10px] bg-accent px-1.5 rounded-full">3</span></button>
            <div className="px-3 py-2 rounded-xl border border-white/10 bg-white/5 text-sm">Super Admin</div>
            <button className="p-2 rounded-xl hover:bg-white/5 border border-white/10 text-slate-300"><LogOut size={18} /></button>
          </header>
          <main className="p-6"><Outlet /></main>
        </div>
      </div>
    </div>
  )
}
