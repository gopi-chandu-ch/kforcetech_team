import React from 'react';
import { RecruiterMetric } from '../../types';

interface ChartsProps {
  metrics: RecruiterMetric[];
}

export const EnterpriseAnalytics: React.FC<ChartsProps> = ({ metrics }) => {
  // Sort top recruiters by submissions
  const topRecruiters = [...metrics]
    .sort((a, b) => b.totalSubmissions - a.totalSubmissions)
    .slice(0, 8);

  const maxSubmissions = Math.max(...topRecruiters.map((r) => r.totalSubmissions), 40);

  // Totals for donut breakdown
  const totalApproved = metrics.reduce((acc, m) => acc + m.approvedCount, 0);
  const totalPending = metrics.reduce((acc, m) => acc + m.pendingApprovals, 0);
  const totalRejected = metrics.reduce((acc, m) => acc + m.rejectedCount, 0);
  const totalChanges = metrics.reduce((acc, m) => acc + m.changesRequestedCount, 0);
  const totalOverall = totalApproved + totalPending + totalRejected + totalChanges || 1;

  const pctApproved = Math.round((totalApproved / totalOverall) * 100);
  const pctPending = Math.round((totalPending / totalOverall) * 100);
  const pctRejected = Math.round((totalRejected / totalOverall) * 100);
  const pctChanges = 100 - pctApproved - pctPending - pctRejected;

  // Daily submissions data (last 7 days)
  const dailyData = [
    { day: 'Mon', count: 18 },
    { day: 'Tue', count: 24 },
    { day: 'Wed', count: 31 },
    { day: 'Thu', count: 27 },
    { day: 'Fri', count: 35 },
    { day: 'Sat', count: 14 },
    { day: 'Today', count: 22 },
  ];
  const maxDaily = 40;

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      {/* 1. Recruiter-wise Submissions (Horizontal Bar Chart) */}
      <div className="lg:col-span-2 bg-white rounded-xl border border-slate-200 p-5 shadow-xs">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h3 className="text-sm font-bold text-slate-900">Recruiter-wise Submissions (Top Performers)</h3>
            <p className="text-xs text-slate-500">Live submission throughput across the 20 active recruiters</p>
          </div>
          <span className="text-[11px] font-semibold text-blue-600 bg-blue-50 px-2.5 py-1 rounded-md border border-blue-200/60">
            20 Recruiters Tracked
          </span>
        </div>

        <div className="space-y-3 pt-1">
          {topRecruiters.map((rec) => {
            const widthPct = Math.round((rec.totalSubmissions / maxSubmissions) * 100);
            return (
              <div key={rec.recruiterId} className="flex items-center gap-3 text-xs">
                <span className="w-28 font-medium text-slate-700 truncate">{rec.recruiterName}</span>
                <div className="flex-1 bg-slate-100 rounded-full h-3 overflow-hidden flex">
                  <div
                    style={{ width: `${(rec.approvedCount / maxSubmissions) * 100}%` }}
                    className="bg-emerald-500 h-full"
                    title={`Approved: ${rec.approvedCount}`}
                  />
                  <div
                    style={{ width: `${(rec.pendingApprovals / maxSubmissions) * 100}%` }}
                    className="bg-amber-400 h-full"
                    title={`Pending: ${rec.pendingApprovals}`}
                  />
                  <div
                    style={{ width: `${(rec.rejectedCount / maxSubmissions) * 100}%` }}
                    className="bg-rose-400 h-full"
                    title={`Rejected: ${rec.rejectedCount}`}
                  />
                </div>
                <div className="w-16 text-right font-mono text-[11px] font-semibold text-slate-900">
                  {rec.totalSubmissions} subs
                </div>
              </div>
            );
          })}
        </div>

        {/* Legend */}
        <div className="mt-5 pt-3 border-t border-slate-100 flex items-center justify-center gap-6 text-[11px] text-slate-500">
          <div className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-500" />
            <span>Approved</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-amber-400" />
            <span>Pending Review</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-rose-400" />
            <span>Rejected</span>
          </div>
        </div>
      </div>

      {/* 2. Approval vs Rejection Breakdown */}
      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs flex flex-col justify-between">
        <div>
          <h3 className="text-sm font-bold text-slate-900">Approval vs. Rejection Ratio</h3>
          <p className="text-xs text-slate-500">Enterprise recruitment conversion rate</p>

          <div className="my-6 flex items-center justify-center">
            {/* Minimal Circular Metric Display */}
            <div className="relative w-40 h-40 flex items-center justify-center">
              <svg className="w-full h-full transform -rotate-90" viewBox="0 0 36 36">
                {/* Background Ring */}
                <circle cx="18" cy="18" r="14" fill="none" stroke="#F1F5F9" strokeWidth="4" />
                {/* Approved Ring */}
                <circle
                  cx="18"
                  cy="18"
                  r="14"
                  fill="none"
                  stroke="#10B981"
                  strokeWidth="4"
                  strokeDasharray={`${pctApproved * 0.88} 100`}
                  strokeDashoffset="0"
                  strokeLinecap="round"
                />
                {/* Pending Ring */}
                <circle
                  cx="18"
                  cy="18"
                  r="14"
                  fill="none"
                  stroke="#F59E0B"
                  strokeWidth="4"
                  strokeDasharray={`${pctPending * 0.88} 100`}
                  strokeDashoffset={`-${pctApproved * 0.88}`}
                  strokeLinecap="round"
                />
              </svg>
              <div className="absolute flex flex-col items-center">
                <span className="text-2xl font-black text-slate-900">{pctApproved}%</span>
                <span className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                  Approved
                </span>
              </div>
            </div>
          </div>
        </div>

        {/* Legend stats */}
        <div className="grid grid-cols-2 gap-2 text-xs pt-3 border-t border-slate-100">
          <div className="p-2 rounded bg-emerald-50 text-emerald-800">
            <span className="block text-[10px] font-medium text-emerald-600">Approved</span>
            <span className="font-bold text-sm">{totalApproved} candidates ({pctApproved}%)</span>
          </div>
          <div className="p-2 rounded bg-amber-50 text-amber-800">
            <span className="block text-[10px] font-medium text-amber-600">Pending Review</span>
            <span className="font-bold text-sm">{totalPending} candidates ({pctPending}%)</span>
          </div>
          <div className="p-2 rounded bg-rose-50 text-rose-800">
            <span className="block text-[10px] font-medium text-rose-600">Rejected</span>
            <span className="font-bold text-sm">{totalRejected} candidates ({pctRejected}%)</span>
          </div>
          <div className="p-2 rounded bg-purple-50 text-purple-800">
            <span className="block text-[10px] font-medium text-purple-600">Changes Req</span>
            <span className="font-bold text-sm">{totalChanges} candidates ({pctChanges}%)</span>
          </div>
        </div>
      </div>

      {/* 3. Daily Submissions Trend (Full width on bottom) */}
      <div className="lg:col-span-3 bg-white rounded-xl border border-slate-200 p-5 shadow-xs">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h3 className="text-sm font-bold text-slate-900">Weekly Candidate Submissions Velocity</h3>
            <p className="text-xs text-slate-500">Day-by-day submission volume to US IT client requisitions</p>
          </div>
          <span className="text-xs text-slate-500 font-medium">Average: 24 submissions / day</span>
        </div>

        {/* Bar chart visualization */}
        <div className="h-44 flex items-end justify-between gap-4 pt-4 px-2">
          {dailyData.map((item) => {
            const heightPct = Math.round((item.count / maxDaily) * 100);
            return (
              <div key={item.day} className="flex-1 flex flex-col items-center gap-2 group">
                <span className="text-[11px] font-bold text-slate-700 opacity-0 group-hover:opacity-100 transition">
                  {item.count}
                </span>
                <div className="w-full bg-slate-100 rounded-t-lg h-32 flex items-end overflow-hidden">
                  <div
                    style={{ height: `${heightPct}%` }}
                    className="w-full bg-gradient-to-t from-blue-700 to-blue-500 rounded-t-md transition-all duration-300 group-hover:from-blue-800 group-hover:to-blue-600"
                  />
                </div>
                <span className="text-xs font-semibold text-slate-600">{item.day}</span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
