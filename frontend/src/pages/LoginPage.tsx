import { Lock, User } from 'lucide-react'

export default function LoginPage() {
  return (
    <div className="min-h-screen bg-radial-grid grid place-items-center p-6">
      <div className="w-full max-w-md glass rounded-3xl p-8 glow-border">
        <div className="flex items-center gap-3 mb-8">
          <div className="h-11 w-11 rounded-xl bg-gradient-to-br from-accent to-accent2 grid place-items-center font-bold">K</div>
          <div>
            <div className="text-xl font-semibold">KforceTech ATS</div>
            <div className="text-sm text-slate-400">Intelligent Recruitment. Centralized Management.</div>
          </div>
        </div>
        <form className="space-y-4" onSubmit={(e)=>e.preventDefault()}>
          <label className="block">
            <span className="text-sm text-slate-300">Employee ID / Email</span>
            <div className="mt-1 relative"><User size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"/><input className="w-full bg-white/5 border border-white/10 rounded-xl pl-9 pr-3 py-2.5 outline-none focus:border-accent/50" /></div>
          </label>
          <label className="block">
            <span className="text-sm text-slate-300">Password</span>
            <div className="mt-1 relative"><Lock size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"/><input type="password" className="w-full bg-white/5 border border-white/10 rounded-xl pl-9 pr-3 py-2.5 outline-none focus:border-accent/50" /></div>
          </label>
          <button className="w-full py-2.5 rounded-xl bg-gradient-to-r from-accent to-accent2 font-medium hover:opacity-95">Sign In</button>
        </form>
        <p className="text-xs text-slate-500 mt-6">Secure role-based access. Administrator-managed accounts only.</p>
      </div>
    </div>
  )
}
