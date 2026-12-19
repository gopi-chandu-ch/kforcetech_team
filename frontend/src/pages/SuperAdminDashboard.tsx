import React, { useState, useEffect, useMemo } from 'react';
import { useAuth } from '../context/AuthContext';
import { Candidate, RecruiterMetric, ApprovalHistoryRecord } from '../types';
import { api } from '../services/api';
import { StatusBadge, H1BBadge, StampingBadge } from '../components/common/Badge';
import { EnterpriseAnalytics } from '../components/charts/EnterpriseCharts';
import { CandidateDetailModal } from '../components/common/CandidateDetailModal';
import { ExcelCandidateGrid } from '../components/excel/ExcelCandidateGrid';
import { downloadCandidateResume, downloadH1BCopy } from '../utils/downloadResume';
import {
  Users,
  Clock,
  CheckCircle2,
  XCircle,
  RefreshCw,
  FileText,
  TrendingUp,
  Search,
  ArrowRight,
  ShieldCheck,
  FileCheck2,
  ChevronRight,
  Filter,
  BarChart3,
  Activity,
  UserCheck,
  Download,
  FileSpreadsheet,
  LayoutGrid,
  Eye
} from 'lucide-react';

interface SuperAdminDashboardProps {
  onNavigateResumeReview: (candidateId?: string) => void;
  onNavigateCandidateDirectory: () => void;
  onNavigateUserManagement: () => void;
  onNavigateApprovalHistory: () => void;
}

export const SuperAdminDashboard: React.FC<SuperAdminDashboardProps> = ({
  onNavigateResumeReview,
  onNavigateCandidateDirectory,
  onNavigateUserManagement,
  onNavigateApprovalHistory,
}) => {
  const { currentUser, liveRevision } = useAuth();
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [metrics, setMetrics] = useState<RecruiterMetric[]>([]);
  const [history, setHistory] = useState<ApprovalHistoryRecord[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  // View mode switcher: Overview vs Master Excel Sheet
  const [viewMode, setViewMode] = useState<'overview' | 'excel'>('overview');

  // Filter & Search state for Recruiter table
  const [recruiterSearch, setRecruiterSearch] = useState('');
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
        setMetrics(recMetrics);
        setHistory(histList);
      } finally {
        setIsLoading(false);
      }
    };
    fetchData();
  }, [currentUser, liveRevision]);

  // Pending Approvals Queue
  const pendingQueue = useMemo(() => {
    return candidates.filter((c) => c.approvalStatus === 'Pending Approval');
  }, [candidates]);

  // Overall summary metrics
  const summary = useMemo(() => {
    const totalRecruiters = metrics.length || 20;
    const totalCandidates = candidates.length;
    const pendingApprovals = pendingQueue.length;
    const approvedCandidates = candidates.filter((c) => c.approvalStatus === 'Approved').length;
    const rejectedCandidates = candidates.filter((c) => c.approvalStatus === 'Rejected').length;
    const changesRequested = candidates.filter((c) => c.approvalStatus === 'Changes Requested').length;

    return {
      totalRecruiters,
      totalCandidates,
      pendingApprovals,
      approvedCandidates,
      rejectedCandidates,
      changesRequested,
    };
  }, [candidates, metrics, pendingQueue]);

  // Filtered 20 Recruiters list
  const filteredRecruiters = useMemo(() => {
    return metrics.filter(
      (m) =>
        m.recruiterName.toLowerCase().includes(recruiterSearch.toLowerCase()) ||
        m.employeeId.toLowerCase().includes(recruiterSearch.toLowerCase())
    );
  }, [metrics, recruiterSearch]);

  const handleOpenCandidate = (candidate: Candidate) => {
    setSelectedCandidate(candidate);
    setIsDetailModalOpen(true);
  };

  return (
    <div className="space-y-7">
      {/* Admin welcome heading */}
      <div className="bg-gradient-to-r from-[#1D0E47] via-[#2D186B] to-[#3B2384] rounded-2xl p-6 sm:p-8 text-white shadow-xl border-b-4 border-[#F57C00] relative overflow-hidden">
        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div>
            <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded-md text-[11px] font-bold bg-[#F57C00] text-white mb-2 shadow-xs">
              <ShieldCheck className="w-3.5 h-3.5 text-white" />
              <span>Admin Executive Command Center</span>
            </div>
            <h1 className="text-2xl sm:text-3xl font-black tracking-tight text-white">
              Welcome, {currentUser?.name ?? 'Admin'}
            </h1>
            <p className="text-sm text-purple-200 font-medium mt-1">
              Admin Control Center – KforceTech ATS
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            {/* View Switcher: Overview vs Shared Excel Sheet */}
            <div className="bg-[#170B38] p-1 rounded-xl border border-purple-700/60 flex items-center">
              <button
                onClick={() => setViewMode('overview')}
                className={`px-3 py-1.5 rounded-lg text-xs font-bold transition flex items-center gap-1.5 ${
                  viewMode === 'overview'
                    ? 'bg-[#3B2384] text-white shadow-xs'
                    : 'text-purple-200 hover:text-white'
                }`}
              >
                <LayoutGrid className="w-3.5 h-3.5" />
                <span>Executive Overview</span>
              </button>
              <button
                onClick={() => setViewMode('excel')}
                className={`px-3 py-1.5 rounded-lg text-xs font-bold transition flex items-center gap-1.5 ${
                  viewMode === 'excel'
                    ? 'bg-[#F57C00] text-white shadow-xs'
                    : 'text-purple-200 hover:text-white'
                }`}
              >
                <FileSpreadsheet className="w-3.5 h-3.5" />
                <span>Master Excel Sheet</span>
              </button>
            </div>

            <button
              onClick={() => onNavigateResumeReview()}
              className="px-4 py-2.5 rounded-xl bg-[#F57C00] hover:bg-[#E65100] text-white font-bold text-xs sm:text-sm shadow-md transition flex items-center gap-2 cursor-pointer"
            >
              <FileCheck2 className="w-4 h-4" />
              <span>Review Queue ({pendingQueue.length})</span>
            </button>
            <button
              onClick={onNavigateUserManagement}
              className="px-4 py-2.5 rounded-xl bg-[#170B38] hover:bg-[#251259] text-purple-100 border border-purple-700/70 font-bold text-xs sm:text-sm transition flex items-center gap-2"
            >
              <Users className="w-4 h-4" />
              <span>Manage 20 Recruiters</span>
            </button>
          </div>
        </div>
      </div>

      {/* Admin summary cards */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 sm:gap-4">
        {/* Total Recruiters */}
        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-2xs">
          <div className="flex items-center justify-between text-slate-500 mb-2">
            <span className="text-[11px] font-bold uppercase tracking-wider text-[#3B2384]">Total Recruiters</span>
            <Users className="w-4 h-4 text-[#F57C00]" />
          </div>
          <div className="text-2xl font-black text-slate-900">{summary.totalRecruiters}</div>
          <p className="text-[11px] text-emerald-600 font-medium mt-1">20 active desks</p>
        </div>

        {/* Total Candidates */}
        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-2xs">
          <div className="flex items-center justify-between text-slate-500 mb-2">
            <span className="text-[11px] font-bold uppercase tracking-wider text-[#3B2384]">Total Candidates</span>
            <TrendingUp className="w-4 h-4 text-slate-600" />
          </div>
          <div className="text-2xl font-black text-slate-900">{summary.totalCandidates}</div>
          <p className="text-[11px] text-slate-500 mt-1">Cross-platform total</p>
        </div>

        {/* Pending Approvals */}
        <div className="bg-white p-4 rounded-xl border border-amber-200 bg-amber-50/20 shadow-2xs">
          <div className="flex items-center justify-between text-amber-700 mb-2">
            <span className="text-[11px] font-bold uppercase tracking-wider">Pending Approvals</span>
            <Clock className="w-4 h-4 text-amber-600 animate-pulse" />
          </div>
          <div className="text-2xl font-black text-amber-900">{summary.pendingApprovals}</div>
          <p className="text-[11px] text-amber-700 mt-1">Requires your sign-off</p>
        </div>

        {/* Approved Candidates */}
        <div className="bg-white p-4 rounded-xl border border-emerald-200 bg-emerald-50/20 shadow-2xs">
          <div className="flex items-center justify-between text-emerald-700 mb-2">
            <span className="text-[11px] font-bold uppercase tracking-wider">Approved</span>
            <CheckCircle2 className="w-4 h-4 text-emerald-600" />
          </div>
          <div className="text-2xl font-black text-emerald-900">{summary.approvedCandidates}</div>
          <p className="text-[11px] text-emerald-700 mt-1">Deployable to clients</p>
        </div>

        {/* Rejected Candidates */}
        <div className="bg-white p-4 rounded-xl border border-rose-200 bg-rose-50/20 shadow-2xs">
          <div className="flex items-center justify-between text-rose-700 mb-2">
            <span className="text-[11px] font-bold uppercase tracking-wider">Rejected</span>
            <XCircle className="w-4 h-4 text-rose-600" />
          </div>
          <div className="text-2xl font-black text-rose-900">{summary.rejectedCandidates}</div>
          <p className="text-[11px] text-rose-700 mt-1">Quality/Visa filtered</p>
        </div>

        {/* Changes Requested */}
        <div className="bg-white p-4 rounded-xl border border-purple-200 bg-purple-50/20 shadow-2xs">
          <div className="flex items-center justify-between text-purple-700 mb-2">
            <span className="text-[11px] font-bold uppercase tracking-wider">Changes Req.</span>
            <RefreshCw className="w-4 h-4 text-purple-600" />
          </div>
          <div className="text-2xl font-black text-purple-900">{summary.changesRequested}</div>
          <p className="text-[11px] text-purple-700 mt-1">In recruiter revision</p>
        </div>
      </div>

      {/* 3. CONDITIONAL MAIN VIEW: EXCEL SPREADSHEET VIEW vs EXECUTIVE OVERVIEW */}
      {viewMode === 'excel' ? (
        <ExcelCandidateGrid
          candidates={candidates}
          onAddCandidate={() => onNavigateResumeReview()}
          onOpenCandidateDetail={handleOpenCandidate}
          onCandidateAdded={(newCand) => setCandidates((prev) => [newCand, ...prev])}
          userRole="super_admin"
          userName={currentUser?.name ?? 'Admin'}
        />
      ) : (
        <div className="space-y-7">
          {/* SECTION B: Pending Approval Queue (High Priority Review) */}
          <div className="bg-white rounded-xl border border-slate-200 shadow-2xs overflow-hidden">
            <div className="p-4 sm:p-5 border-b border-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3 bg-slate-50/50">
              <div>
                <div className="flex items-center gap-2">
                  <h3 className="text-sm font-bold text-slate-900">Pending Approval Queue</h3>
                  <span className="px-2 py-0.5 rounded-full text-xs font-bold bg-amber-100 text-amber-800">
                    {pendingQueue.length} Awaiting Action
                  </span>
                </div>
                <p className="text-xs text-slate-500 mt-0.5">
                  Candidate profiles and resumes awaiting Admin review
                </p>
              </div>

              <button
                onClick={() => onNavigateResumeReview()}
                className="text-xs font-semibold text-[#3B2384] hover:text-[#28165F] flex items-center gap-1"
              >
                <span>Open Dedicated Review Workspace</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </button>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-xs">
                <thead>
                  <tr className="bg-[#2D186B] text-white font-bold uppercase text-[11px] tracking-wider">
                    <th className="py-3 px-4">Candidate Name</th>
                    <th className="py-3 px-4">Recruiter Name</th>
                    <th className="py-3 px-4">Skills</th>
                    <th className="py-3 px-4">Experience</th>
                    <th className="py-3 px-4">H1B Status</th>
                    <th className="py-3 px-4">Resume Download</th>
                    <th className="py-3 px-4">Submission Date</th>
                    <th className="py-3 px-4 text-right">Review Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 text-slate-700">
                  {pendingQueue.length === 0 ? (
                    <tr>
                      <td colSpan={8} className="py-8 text-center text-slate-500">
                        <CheckCircle2 className="w-6 h-6 text-emerald-500 mx-auto mb-1" />
                        All candidate submissions have been reviewed. Queue is clear!
                      </td>
                    </tr>
                  ) : (
                    pendingQueue.map((c) => (
                      <tr key={c.id} className="hover:bg-amber-50/30 transition">
                        <td className="py-3 px-4">
                          <div className="font-bold text-slate-900">{c.fullName}</div>
                          <div className="text-[11px] text-slate-500">{c.targetRole} • {c.targetClient}</div>
                        </td>
                        <td className="py-3 px-4">
                          <span className="font-medium text-slate-800">{c.recruiterName}</span>
                        </td>
                        <td className="py-3 px-4">
                          <div className="flex flex-wrap gap-1 max-w-[180px]">
                            {c.primarySkills.slice(0, 2).map((s) => (
                              <span key={s} className="px-1.5 py-0.5 rounded text-[10px] bg-slate-100 text-slate-800 border border-slate-200">
                                {s}
                              </span>
                            ))}
                          </div>
                        </td>
                        <td className="py-3 px-4 whitespace-nowrap">
                          {c.totalExperienceYears} yrs ({c.usItExperienceYears} yrs US)
                        </td>
                        <td className="py-3 px-4 whitespace-nowrap">
                          <H1BBadge status={c.h1bStatus} size="sm" />
                        </td>
                        {/* REAL LOCAL FILE DOWNLOAD FOR MANOHAR */}
                        <td className="py-3 px-4 whitespace-nowrap">
                          <div className="flex items-center gap-1.5">
                            <button
                              onClick={() => downloadCandidateResume(c)}
                              className="inline-flex items-center gap-1 text-[11px] font-bold text-[#3B2384] hover:text-[#F57C00] hover:underline bg-purple-50 px-2.5 py-1 rounded border border-purple-200"
                              title="Download verified resume file directly to local computer"
                            >
                              <Download className="w-3.5 h-3.5 text-[#F57C00]" />
                              <span>Download PDF</span>
                            </button>
                            <button
                              onClick={() => handleOpenCandidate(c)}
                              className="p-1 text-slate-400 hover:text-slate-600 rounded"
                              title="Inspect details modal"
                            >
                              <Eye className="w-3.5 h-3.5" />
                            </button>
                          </div>
                        </td>
                        <td className="py-3 px-4 whitespace-nowrap font-mono text-slate-500 text-[11px]">
                          {c.submissionDate}
                        </td>
                        <td className="py-3 px-4 text-right whitespace-nowrap">
                          <button
                            onClick={() => onNavigateResumeReview(c.id)}
                            className="px-3.5 py-1.5 rounded-lg bg-[#F57C00] hover:bg-[#E65100] text-white font-bold text-xs transition shadow-2xs flex items-center gap-1.5 ml-auto cursor-pointer"
                          >
                            <FileCheck2 className="w-3.5 h-3.5" />
                            <span>Review Now</span>
                          </button>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>

          {/* SECTION A: Recruiter Performance (Display all 20 recruiters in professional table) */}
          <div className="bg-white rounded-xl border border-slate-200 shadow-2xs overflow-hidden">
            <div className="p-4 sm:p-5 border-b border-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3 bg-slate-50/50">
              <div>
                <div className="flex items-center gap-2">
                  <h3 className="text-sm font-bold text-slate-900">Recruiter Performance Table</h3>
                  <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-purple-100 text-[#3B2384]">
                    All 20 Recruiters
                  </span>
                </div>
                <p className="text-xs text-slate-500 mt-0.5">
                  Comprehensive operational scorecard across all 20 US IT recruitment desks
                </p>
              </div>

              <div className="relative">
                <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  placeholder="Search recruiter name, ID..."
                  value={recruiterSearch}
                  onChange={(e) => setRecruiterSearch(e.target.value)}
                  className="pl-8 pr-3 py-1.5 text-xs bg-white rounded-lg border border-slate-300 focus:outline-hidden focus:ring-1 focus:ring-[#3B2384] w-56"
                />
              </div>
            </div>

            <div className="overflow-x-auto max-h-[460px]">
              <table className="w-full text-left border-collapse text-xs">
                <thead className="sticky top-0 z-10">
                  <tr className="bg-[#2D186B] text-white font-bold uppercase text-[11px] tracking-wider">
                    <th className="py-3 px-4">Recruiter Name</th>
                    <th className="py-3 px-4">Recruiter ID</th>
                    <th className="py-3 px-4 text-center">Total Submissions</th>
                    <th className="py-3 px-4 text-center">Pending</th>
                    <th className="py-3 px-4 text-center">Approved</th>
                    <th className="py-3 px-4 text-center">Rejected</th>
                    <th className="py-3 px-4 text-center">Approval Rate</th>
                    <th className="py-3 px-4">Last Activity</th>
                    <th className="py-3 px-4 text-right">View Profile</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 text-slate-700">
                  {filteredRecruiters.map((rec) => (
                    <tr key={rec.recruiterId} className="hover:bg-slate-50 transition">
                      <td className="py-3 px-4">
                        <div className="flex items-center gap-2.5">
                          <div className="w-7 h-7 rounded-full bg-[#3B2384] text-white flex items-center justify-center font-bold text-xs shrink-0">
                            {rec.initials}
                          </div>
                          <div>
                            <div className="font-semibold text-slate-900">{rec.recruiterName}</div>
                            <div className="text-[11px] text-slate-400 truncate">{rec.recruiterEmail}</div>
                          </div>
                        </div>
                      </td>

                      <td className="py-3 px-4 whitespace-nowrap font-mono text-[11px] font-semibold text-slate-600">
                        {rec.employeeId}
                      </td>

                      <td className="py-3 px-4 text-center whitespace-nowrap font-bold text-slate-900">
                        {rec.totalSubmissions}
                      </td>

                      <td className="py-3 px-4 text-center whitespace-nowrap">
                        <span className="px-2 py-0.5 rounded-full text-[11px] font-bold bg-amber-50 text-amber-700 border border-amber-200">
                          {rec.pendingApprovals}
                        </span>
                      </td>

                      <td className="py-3 px-4 text-center whitespace-nowrap">
                        <span className="px-2 py-0.5 rounded-full text-[11px] font-bold bg-emerald-50 text-emerald-700 border border-emerald-200">
                          {rec.approvedCount}
                        </span>
                      </td>

                      <td className="py-3 px-4 text-center whitespace-nowrap">
                        <span className="px-2 py-0.5 rounded-full text-[11px] font-bold bg-rose-50 text-rose-700 border border-rose-200">
                          {rec.rejectedCount}
                        </span>
                      </td>

                      <td className="py-3 px-4 text-center whitespace-nowrap">
                        <span className="font-semibold text-slate-800">{rec.approvalRatePercentage}%</span>
                      </td>

                      <td className="py-3 px-4 whitespace-nowrap text-slate-500 text-[11px]">
                        {rec.lastActivity}
                      </td>

                      <td className="py-3 px-4 text-right whitespace-nowrap">
                        <button
                          onClick={() => onNavigateUserManagement()}
                          className="px-2.5 py-1 rounded bg-slate-100 hover:bg-slate-200 text-slate-700 font-medium text-[11px] transition inline-flex items-center gap-1"
                        >
                          <UserCheck className="w-3 h-3 text-slate-500" />
                          <span>Profile</span>
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* SECTION D: Analytics (Clean, readable enterprise charts) */}
          <div>
            <div className="flex items-center justify-between mb-3">
              <h2 className="text-sm font-bold text-slate-900 flex items-center gap-1.5">
                <BarChart3 className="w-4 h-4 text-[#3B2384]" />
                <span>Recruitment Analytics & Funnel Velocity</span>
              </h2>
              <span className="text-xs text-slate-500">Live system telemetry</span>
            </div>
            <EnterpriseAnalytics metrics={metrics} />
          </div>

          {/* SECTION C: Recent Activity & Approval Stream */}
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs">
            <div className="flex items-center justify-between mb-4 border-b border-slate-100 pb-3">
              <div className="flex items-center gap-2">
                <Activity className="w-4 h-4 text-[#F57C00]" />
                <h3 className="text-sm font-bold text-slate-900">Recent System Activity Stream</h3>
              </div>
              <button
                onClick={onNavigateApprovalHistory}
                className="text-xs font-semibold text-[#3B2384] hover:text-[#28165F] flex items-center gap-1"
              >
                <span>View Full Audit History</span>
                <ChevronRight className="w-3.5 h-3.5" />
              </button>
            </div>

            <div className="space-y-3">
              {history.map((record) => (
                <div
                  key={record.id}
                  className="p-3 rounded-lg border border-slate-100 bg-slate-50/60 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs"
                >
                  <div className="flex items-start gap-3">
                    <div className="mt-0.5">
                      <StatusBadge status={record.decision} size="sm" />
                    </div>
                    <div>
                      <p className="font-semibold text-slate-900">
                        {record.candidateName} for {record.targetClient} ({record.requisitionId})
                      </p>
                      <p className="text-slate-600 mt-0.5">
                        "{record.comments}"
                      </p>
                      <p className="text-[10px] text-slate-400 mt-1">
                        Submitted by {record.recruiterName} • Decision recorded by {record.decisionBy} ({record.reviewerRole})
                      </p>
                    </div>
                  </div>

                  <span className="font-mono text-[11px] text-slate-500 whitespace-nowrap sm:self-center">
                    {record.timestamp}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Candidate Detail Modal */}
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
