export default function PageShell({ title, subtitle }: { title: string; subtitle: string }) {
  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-semibold">{title}</h1>
        <p className="text-slate-400">{subtitle}</p>
      </div>
      <div className="glass rounded-2xl p-8 text-slate-300">
        Module scaffolded. Functional implementation is in progress.
      </div>
    </div>
  )
}
