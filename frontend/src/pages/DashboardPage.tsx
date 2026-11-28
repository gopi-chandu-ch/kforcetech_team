import { ArrowUpRight, Clock, FileUp, UserPlus } from 'lucide-react'
import { Area, AreaChart, Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis, PieChart, Pie, Cell } from 'recharts'

const stats = [
  { label: 'Total Candidates', value: '0', delta: 'From stored records' },
  { label: 'Pending Approvals', value: '0', delta: 'Awaiting review' },
  { label: 'Interviews Scheduled', value: '0', delta: 'Upcoming' },
  { label: 'Total Employees', value: '0', delta: 'Active accounts' },
]
const monthly = [{m:'Jan',v:0},{m:'Feb',v:0},{m:'Mar',v:0},{m:'Apr',v:0},{m:'May',v:0},{m:'Jun',v:0}]
const pipeline = [{name:'New',value:0},{name:'Review',value:0},{name:'Interview',value:0},{name:'Selected',value:0}]
const colors = ['#4f8cff','#7c5cff','#5eead4','#60a5fa']

export default function DashboardPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">KforceTech ATS Dashboard</h1>
        <p className="text-slate-400">Intelligent Recruitment. Centralized Management.</p>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
        {stats.map(s => (
          <div key={s.label} className="glass rounded-2xl p-5">
            <div className="text-slate-400 text-sm">{s.label}</div>
            <div className="mt-2 text-3xl font-semibold">{s.value}</div>
            <div className="mt-2 text-xs text-accent flex items-center gap-1"><ArrowUpRight size={14}/>{s.delta}</div>
          </div>
        ))}
      </div>
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <div className="glass rounded-2xl p-5 xl:col-span-2">
          <div className="font-medium mb-4">Monthly Candidate Registrations</div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={monthly}><defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#4f8cff" stopOpacity={0.5}/><stop offset="100%" stopColor="#4f8cff" stopOpacity={0}/></linearGradient></defs><CartesianGrid stroke="rgba(255,255,255,.06)" vertical={false}/><XAxis dataKey="m" stroke="#94a3b8"/><YAxis stroke="#94a3b8"/><Tooltip contentStyle={{background:'#0e1624',border:'1px solid rgba(255,255,255,.1)',borderRadius:12}}/><Area type="monotone" dataKey="v" stroke="#4f8cff" fill="url(#g)" /></AreaChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div className="glass rounded-2xl p-5">
          <div className="font-medium mb-4">Pipeline Distribution</div>
          <div className="h-72"><ResponsiveContainer width="100%" height="100%"><PieChart><Pie data={pipeline} dataKey="value" nameKey="name" innerRadius={60} outerRadius={90}>{pipeline.map((_,i)=><Cell key={i} fill={colors[i%colors.length]} />)}</Pie><Tooltip contentStyle={{background:'#0e1624',border:'1px solid rgba(255,255,255,.1)',borderRadius:12}}/></PieChart></ResponsiveContainer></div>
        </div>
      </div>
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <div className="glass rounded-2xl p-5 xl:col-span-2">
          <div className="font-medium mb-4">Employee-wise Candidate Submissions</div>
          <div className="h-64"><ResponsiveContainer width="100%" height="100%"><BarChart data={[{name:'No data',v:0}]}><CartesianGrid stroke="rgba(255,255,255,.06)" vertical={false}/><XAxis dataKey="name" stroke="#94a3b8"/><YAxis stroke="#94a3b8"/><Tooltip contentStyle={{background:'#0e1624',border:'1px solid rgba(255,255,255,.1)',borderRadius:12}}/><Bar dataKey="v" fill="#7c5cff" radius={[8,8,0,0]} /></BarChart></ResponsiveContainer></div>
        </div>
        <div className="glass rounded-2xl p-5">
          <div className="font-medium mb-4">Recent Activity</div>
          <div className="space-y-3 text-sm text-slate-300">
            <div className="flex gap-3"><UserPlus size={16} className="text-accent mt-0.5"/><div><div>No candidates yet</div><div className="text-xs text-slate-500">Records will appear from JSON storage</div></div></div>
            <div className="flex gap-3"><FileUp size={16} className="text-accent2 mt-0.5"/><div><div>No resumes uploaded</div><div className="text-xs text-slate-500">Uploads stored on local SSD</div></div></div>
            <div className="flex gap-3"><Clock size={16} className="text-glow mt-0.5"/><div><div>System initialized</div><div className="text-xs text-slate-500">Phase 1 scaffolding</div></div></div>
          </div>
        </div>
      </div>
    </div>
  )
}
