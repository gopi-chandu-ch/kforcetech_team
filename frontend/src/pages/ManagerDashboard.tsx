import React, { useState, useEffect, useMemo } from 'react';
import { useAuth } from '../context/AuthContext';
import { Candidate, RecruiterMetric, ApprovalHistoryRecord } from '../types';
import { api } from '../services/api';
import { StatusBadge, H1BBadge, StampingBadge } from '../components/common/Badge';
import { CandidateDetailModal } from '../components/common/CandidateDetailModal';
import {
  Users,
  Clock,
  CheckCircle2,
  XCircle,
  RefreshCw,
  FileText,
  FileCheck2,
  ShieldCheck,
  Search,
  ArrowRight,
  Info,
  Lock
} from 'lucide-react';

interface ManagerDashboardProps {
  onNavigateResumeReview: (candidateId?: string) => void;
  onNavigateCandidateDirectory: () => void;
  onNavigateApprovalHistory: () => void;
}

export const ManagerDashboard: React.FC<ManagerDashboardProps> = ({
  onNavigateResumeReview,
  onNavigateCandidateDirectory,
  onNavigateApprovalHistory,
}) => {
  const { currentUser, liveRevision } = useAuth();
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [metrics, setMetrics] = useState<RecruiterMetric[]>([]);
  const [history, setHistory] = useState<ApprovalHistoryRecord[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  const [selectedCandidate, setSelectedCandidate] = useState<Candidate | null>(null);
  const [isDetailModalOpen, setIsDetailModalOpen] = useState(false);

  useEffect(() => {
    const fetchData = async () => {
      if (!currentUser) return;
      setIsLoading(true);
      try {
        const [candList, recMetrics, histList] = await Promise.all([
          api.getCandidates(currentUser),
          api.getRecruiterMetrics(),
          api.getApprovalHistory(),
        ]);
        setCandidates(candList);
        // Scoped recruiters for this manager pod
        setMetrics(recMetrics);
        setHistory(histList);
      } finally {
        setIsLoading(false);
      }
    };
    fetchData();
  }, [currentUser, liveRevision]);

  // Scoped metrics
  const pendingApprovals = useMemo(() => {
    return candidates.filter((c) => c.approvalStatus === 'Pending Approval');
  }, [candidates]);

  const summary = useMemo(() => {
    return {
      total: candidates.length,
      pending: pendingApprovals.length,
      approved: candidates.filter((c) => c.approvalStatus === 'Approved').length,
      rejected: candidates.filter((c) => c.approvalStatus === 'Rejected').length,
    };
  }, [candidates, pendingApprovals]);

  if (!currentUser) return null;

  return (
    <div className="space-y-6">
      {/* 1. Manager Header per Prompt Requirement */}
      <div className="bg-gradient-to-r from-[#0B192C] to-slate-900 rounded-2xl p-6 sm:p-8 text-white shadow-lg border border-slate-800">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div>
            <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-md text-[11px] font-semibold bg-blue-500/20 text-blue-300 border border-blue-400/30 mb-2">
              <ShieldCheck className="w-3.5 h-3.5 text-blue-400" />
              <span>Assigned Management Scope: {currentUser.department}</span>
            </div>
            {/* Heading per requirement: "Welcome, [Manager Name]" */}
            <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-white">
              Welcome, {currentUser.name}
            </h1>
            <p className="text-sm text-blue-200/90 font-medium mt-0.5">
              Management Review Dashboard
            </p>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={() => onNavigateResumeReview()}
              className="px-4 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-semibold text-xs sm:text-sm shadow-md transition flex items-center gap-2 cursor-pointer"
            >
              <FileCheck2 className="w-4 h-4" />
              <span>Review Candidate Queue ({pendingApprovals.length})</span>
            </button>
          </div>
        </div>

        {/* Manager Privileges Notice Bar */}
        <div className="mt-5 pt-4 border-t border-slate-800 flex items-center gap-2 text-xs text-slate-400">
          <Info className="w-4 h-4 text-blue-400 shrink-0" />
          <span>
            Operating with Delivery Manager privileges assigned by Super Admin (Manohar). Access restricted to permitted recruiter pods and candidates.
          </span>
        </div>
      </div>

      {/* 2. Manager Summary Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-2xs">
          <span className="text-xs font-semibold text-slate-500 uppercase">Total Submissions</span>
          <div className="text-2xl font-black text-slate-900 mt-1">{summary.total}</div>
          <p className="text-[11px] text-slate-400 mt-0.5">Assigned recruiter pod</p>
        </div>

        <div className="bg-white p-4 rounded-xl border border-amber-200 bg-amber-50/20 shadow-2xs">
          <span className="text-xs font-semibold text-amber-700 uppercase">Pending Approvals</span>
          <div className="text-2xl font-black text-amber-900 mt-1">{summary.pending}</div>
          <p className="text-[11px] text-amber-700/80 mt-0.5">In your review queue</p>
        </div>

        <div className="bg-white p-4 rounded-xl border border-emerald-200 bg-emerald-50/20 shadow-2xs">
          <span className="text-xs font-semibold text-emerald-700 uppercase">Approved Candidates</span>
          <div className="text-2xl font-black text-emerald-900 mt-1">{summary.approved}</div>
          <p className="text-[11px] text-emerald-700/80 mt-0.5">Cleared for submission</p>
        </div>

        <div className="bg-white p-4 rounded-xl border border-rose-200 bg-rose-50/20 shadow-2xs">
          <span className="text-xs font-semibold text-rose-700 uppercase">Rejected Candidates</span>
          <div className="text-2xl font-black text-rose-900 mt-1">{summary.rejected}</div>
          <p className="text-[11px] text-rose-700/80 mt-0.5">Gaps / Ineligible</p>
        </div>
      </div>

      {/* 3. Candidate Review Queue */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-2xs overflow-hidden">
        <div className="p-4 sm:p-5 border-b border-slate-200 flex items-center justify-between bg-slate-50/50">
          <div>
            <h3 className="text-sm font-bold text-slate-900">Assigned Candidate Review Queue</h3>
            <p className="text-xs text-slate-500">Profiles awaiting your technical & immigration review</p>
          </div>
          <button
            onClick={() => onNavigateResumeReview()}
            className="text-xs font-semibold text-blue-600 hover:text-blue-800 flex items-center gap-1"
          >
            <span>Open Dedicated Review Screen</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="bg-slate-100/70 border-b border-slate-200 text-slate-600 font-semibold uppercase text-[11px] tracking-wider">
                <th className="py-3 px-4">Candidate</th>
                <th className="py-3 px-4">Recruiter</th>
                <th className="py-3 px-4">Skills</th>
                <th className="py-3 px-4">Experience</th>
                <th className="py-3 px-4">H1B Status</th>
                <th className="py-3 px-4">Stamping Status</th>
                <th className="py-3 px-4 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-slate-700">
              {pendingApprovals.length === 0 ? (
                <tr>
                  <td colSpan={7} className="py-8 text-center text-slate-500">
                    No pending candidate reviews in your assigned queue.
                  </td>
                </tr>
              ) : (
                pendingApprovals.map((c) => (
                  <tr key={c.id} className="hover:bg-slate-50 transition">
                    <td className="py-3 px-4">
                      <div className="font-semibold text-slate-900">{c.fullName}</div>
                      <div className="text-[11px] text-slate-500">{c.targetRole} • {c.targetClient}</div>
                    </td>
                    <td className="py-3 px-4 font-medium">{c.recruiterName}</td>
                    <td className="py-3 px-4">
                      <div className="flex flex-wrap gap-1 max-w-[180px]">
                        {c.primarySkills.slice(0, 2).map((s) => (
                          <span key={s} className="px-1.5 py-0.5 rounded text-[10px] bg-slate-100 text-slate-800">
                            {s}
                          </span>
                        ))}
                      </div>
                    </td>
                    <td className="py-3 px-4 whitespace-nowrap">{c.totalExperienceYears} yrs</td>
                    <td className="py-3 px-4 whitespace-nowrap"><H1BBadge status={c.h1bStatus} size="sm" /></td>
                    <td className="py-3 px-4 whitespace-nowrap"><StampingBadge status={c.stampingStatus} size="sm" /></td>
                    <td className="py-3 px-4 text-right whitespace-nowrap">
                      <button
                        onClick={() => onNavigateResumeReview(c.id)}
                        className="px-3 py-1 rounded-lg bg-blue-600 hover:bg-blue-700 text-white font-semibold text-xs transition"
                      >
                        Review
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* 4. Permitted Recruiter Activity */}
      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs">
        <h3 className="text-sm font-bold text-slate-900 mb-3">Recruiter Pod Activity</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          {metrics.slice(0, 6).map((rec) => (
            <div key={rec.recruiterId} className="p-3 rounded-lg border border-slate-200/80 bg-slate-50/50 text-xs space-y-1">
              <div className="flex items-center justify-between">
                <span className="font-bold text-slate-900">{rec.recruiterName}</span>
                <span className="font-mono text-[10px] text-slate-500">{rec.employeeId}</span>
              </div>
              <div className="flex items-center justify-between text-slate-600 pt-1">
                <span>Submissions: <strong>{rec.totalSubmissions}</strong></span>
                <span>Approval: <strong className="text-emerald-700">{rec.approvalRatePercentage}%</strong></span>
              </div>
              <div className="text-[10px] text-slate-400 pt-1 border-t border-slate-100">
                Last active: {rec.lastActivity}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Candidate Modal */}
      <CandidateDetailModal
        candidate={selectedCandidate}
        isOpen={isDetailModalOpen}
        onClose={() => setIsDetailModalOpen(false)}
        canReview={true}
        onOpenReview={onNavigateResumeReview}
      />
    </div>
  );
};
