import React, { useState, useEffect, useMemo } from 'react';
import { useAuth } from '../context/AuthContext';
import { Candidate, CandidateStatus } from '../types';
import { api } from '../services/api';
import { StatusBadge, H1BBadge, StampingBadge } from '../components/common/Badge';
import { CandidateDetailModal } from '../components/common/CandidateDetailModal';
import { ExcelCandidateGrid } from '../components/excel/ExcelCandidateGrid';
import { downloadCandidateResume } from '../utils/downloadResume';
import {
  UserPlus,
  Search,
  Filter,
  Calendar,
  FileText,
  ExternalLink,
  AlertCircle,
  Clock,
  CheckCircle2,
  XCircle,
  RefreshCw,
  Eye,
  SlidersHorizontal,
  ChevronLeft,
  ChevronRight,
  TrendingUp,
  MessageSquare,
  FileSpreadsheet,
  LayoutGrid,
  Download,
  Sparkles
} from 'lucide-react';

interface RecruiterDashboardProps {
  onNavigateAddCandidate: () => void;
  onNavigateCandidateDirectory: () => void;
  onNavigateNotifications: () => void;
}

export const RecruiterDashboard: React.FC<RecruiterDashboardProps> = ({
  onNavigateAddCandidate,
  onNavigateCandidateDirectory,
  onNavigateNotifications,
}) => {
  const { currentUser, greeting, liveRevision } = useAuth();
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  // View mode: 'excel' (Spreadsheet view per user request) vs 'overview' (Summary cards & table)
  const [viewMode, setViewMode] = useState<'excel' | 'overview'>('excel');

  // Search & Filter state
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('ALL');
  const [selectedCandidate, setSelectedCandidate] = useState<Candidate | null>(null);
  const [isDetailModalOpen, setIsDetailModalOpen] = useState(false);

  // Pagination
  const [currentPage, setCurrentPage] = useState(1);
  const itemsPerPage = 6;

  useEffect(() => {
    const fetchData = async () => {
      if (!currentUser) return;
      setIsLoading(true);
      try {
        const list = await api.getCandidates(currentUser);
        setCandidates(list);
      } finally {
        setIsLoading(false);
      }
    };
    fetchData();
  }, [currentUser, liveRevision]);

  // Handle candidate added from Excel auto-parser
  const handleCandidateAdded = (newCand: Candidate) => {
    setCandidates((prev) => [newCand, ...prev]);
  };

  // Compute dynamic KPI metrics for this specific logged-in recruiter
  const kpis = useMemo(() => {
    const total = candidates.length;
    const pending = candidates.filter((c) => c.approvalStatus === 'Pending Approval').length;
    const approved = candidates.filter((c) => c.approvalStatus === 'Approved').length;
    const rejected = candidates.filter((c) => c.approvalStatus === 'Rejected').length;
    const changesRequested = candidates.filter((c) => c.approvalStatus === 'Changes Requested').length;
    return { total, pending, approved, rejected, changesRequested };
  }, [candidates]);

  // Filtered & Searched Candidate List
  const filteredCandidates = useMemo(() => {
    return candidates.filter((c) => {
      const matchesSearch =
        c.fullName.toLowerCase().includes(searchQuery.toLowerCase()) ||
        c.primarySkills.some((s) => s.toLowerCase().includes(searchQuery.toLowerCase())) ||
        c.targetClient.toLowerCase().includes(searchQuery.toLowerCase()) ||
        c.requisitionId.toLowerCase().includes(searchQuery.toLowerCase());

      const matchesStatus = statusFilter === 'ALL' || c.approvalStatus === statusFilter;

      return matchesSearch && matchesStatus;
    });
  }, [candidates, searchQuery, statusFilter]);

  // Paginated candidates
  const totalPages = Math.ceil(filteredCandidates.length / itemsPerPage) || 1;
  const paginatedCandidates = useMemo(() => {
    const start = (currentPage - 1) * itemsPerPage;
    return filteredCandidates.slice(start, start + itemsPerPage);
  }, [filteredCandidates, currentPage]);

  const handleOpenCandidate = (candidate: Candidate) => {
    setSelectedCandidate(candidate);
    setIsDetailModalOpen(true);
  };

  const formattedDate = new Intl.DateTimeFormat('en-US', {
    weekday: 'long',
    month: 'long',
    day: 'numeric',
    year: 'numeric',
  }).format(new Date());

  if (!currentUser) return null;

  return (
    <div className="space-y-6">
      {/* 1. Recruiter Dynamic Hero Identity Banner (Official KforceTech Purple & Orange Theme) */}
      <div className="bg-gradient-to-r from-[#1D0E47] via-[#2D186B] to-[#3B2384] rounded-2xl p-6 sm:p-7 text-white shadow-xl relative overflow-hidden border-b-4 border-[#F57C00]">
        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="flex items-start gap-4">
            {/* Recruiter Initials in Orange */}
            <div className="w-14 h-14 rounded-2xl bg-[#F57C00] text-white flex items-center justify-center font-black text-xl shadow-md ring-4 ring-white/10 shrink-0">
              {currentUser.initials}
            </div>

            <div className="space-y-1">
              <h1 className="text-2xl sm:text-3xl font-black tracking-tight text-white">
                {greeting}
              </h1>
              <p className="text-sm text-purple-200 font-medium">
                Welcome to your KforceTech Recruitment Dashboard.
              </p>

              <div className="flex flex-wrap items-center gap-2.5 pt-2 text-xs text-purple-200">
                <span className="inline-flex items-center gap-1.5 bg-[#170B38]/80 px-2.5 py-1 rounded-md border border-purple-700 font-mono text-[11px]">
                  Recruiter ID: <strong className="text-white">{currentUser.employeeId}</strong>
                </span>
                <span className="inline-flex items-center gap-1 bg-[#170B38]/80 px-2.5 py-1 rounded-md border border-purple-700">
                  <span>Role:</span>
                  <strong className="text-white">{currentUser.designation}</strong>
                </span>
                <span className="hidden sm:inline-flex items-center gap-1.5 text-purple-300">
                  <Calendar className="w-3.5 h-3.5 text-[#F57C00]" />
                  {formattedDate}
                </span>
              </div>
            </div>
          </div>

          {/* View Mode Toggle (Excel Sheet vs Cards) & Primary Action */}
          <div className="flex flex-wrap items-center gap-2.5">
            <div className="bg-[#170B38] p-1 rounded-xl border border-purple-700/60 flex items-center">
              <button
                onClick={() => setViewMode('excel')}
                className={`px-3 py-1.5 rounded-lg text-xs font-bold transition flex items-center gap-1.5 ${
                  viewMode === 'excel'
                    ? 'bg-[#F57C00] text-white shadow-xs'
                    : 'text-purple-200 hover:text-white'
                }`}
              >
                <FileSpreadsheet className="w-3.5 h-3.5" />
                <span>Excel Spreadsheet View</span>
              </button>
              <button
                onClick={() => setViewMode('overview')}
                className={`px-3 py-1.5 rounded-lg text-xs font-bold transition flex items-center gap-1.5 ${
                  viewMode === 'overview'
                    ? 'bg-[#3B2384] text-white shadow-xs'
                    : 'text-purple-200 hover:text-white'
                }`}
              >
                <LayoutGrid className="w-3.5 h-3.5" />
                <span>Cards & Table</span>
              </button>
            </div>

            <button
              onClick={onNavigateAddCandidate}
              className="px-4 py-2 rounded-xl bg-[#F57C00] hover:bg-[#E65100] text-white font-bold text-xs shadow-md transition flex items-center gap-1.5 cursor-pointer"
            >
              <UserPlus className="w-4 h-4" />
              <span>+ Add Candidate</span>
            </button>
          </div>
        </div>
      </div>

      {/* 2. Top Summary Cards (Always Visible) */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3 sm:gap-4">
        {/* Total Candidates */}
        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-2xs">
          <div className="flex items-center justify-between text-slate-500 mb-2">
            <span className="text-xs font-bold uppercase tracking-wider text-[#3B2384]">Total Candidates</span>
            <div className="p-1.5 rounded-lg bg-purple-50 text-[#3B2384]">
              <TrendingUp className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-black text-slate-900">{kpis.total}</div>
          <p className="text-[11px] text-slate-500 mt-1">In your active pipeline</p>
        </div>

        {/* Pending Approval */}
        <div className="bg-white p-4 rounded-xl border border-amber-200 bg-amber-50/20 shadow-2xs">
          <div className="flex items-center justify-between text-amber-700 mb-2">
            <span className="text-xs font-bold uppercase tracking-wider">Pending Approval</span>
            <div className="p-1.5 rounded-lg bg-amber-100 text-amber-700">
              <Clock className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-black text-amber-900">{kpis.pending}</div>
          <p className="text-[11px] text-amber-700 mt-1">Awaiting management review</p>
        </div>

        {/* Approved */}
        <div className="bg-white p-4 rounded-xl border border-emerald-200 bg-emerald-50/20 shadow-2xs">
          <div className="flex items-center justify-between text-emerald-700 mb-2">
            <span className="text-xs font-bold uppercase tracking-wider">Approved</span>
            <div className="p-1.5 rounded-lg bg-emerald-100 text-emerald-700">
              <CheckCircle2 className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-black text-emerald-900">{kpis.approved}</div>
          <p className="text-[11px] text-emerald-700 mt-1">Ready for US client submit</p>
        </div>

        {/* Rejected */}
        <div className="bg-white p-4 rounded-xl border border-rose-200 bg-rose-50/20 shadow-2xs">
          <div className="flex items-center justify-between text-rose-700 mb-2">
            <span className="text-xs font-bold uppercase tracking-wider">Rejected</span>
            <div className="p-1.5 rounded-lg bg-rose-100 text-rose-700">
              <XCircle className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-black text-rose-900">{kpis.rejected}</div>
          <p className="text-[11px] text-rose-700 mt-1">Visa / screening gaps</p>
        </div>

        {/* Changes Requested */}
        <div className="bg-white p-4 rounded-xl border border-purple-200 bg-purple-50/20 shadow-2xs col-span-2 sm:col-span-1">
          <div className="flex items-center justify-between text-purple-700 mb-2">
            <span className="text-xs font-bold uppercase tracking-wider">Changes Req.</span>
            <div className="p-1.5 rounded-lg bg-purple-100 text-purple-700">
              <RefreshCw className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-black text-purple-900">{kpis.changesRequested}</div>
          <p className="text-[11px] text-purple-700 mt-1">Needs resume resubmission</p>
        </div>
      </div>

      {/* 3. CONDITIONAL MAIN VIEW: EXCEL SPREADSHEET VIEW vs OVERVIEW TABLE */}
      {viewMode === 'excel' ? (
        /* SPREADSHEET WORKBOOK VIEW (Exact layout from user screenshot) */
        <ExcelCandidateGrid
          candidates={candidates}
          onAddCandidate={onNavigateAddCandidate}
          onOpenCandidateDetail={handleOpenCandidate}
          onCandidateAdded={handleCandidateAdded}
          userRole={currentUser.role}
          userName={currentUser.name}
        />
      ) : (
        /* STANDARD OVERVIEW TABLE VIEW */
        <div className="space-y-6">
          {/* Recent Management Feedback */}
          {candidates.some((c) => c.reviewerComments) && (
            <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-2xs">
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-bold uppercase tracking-wider text-[#3B2384] flex items-center gap-1.5">
                  <MessageSquare className="w-4 h-4 text-[#F57C00]" />
                  <span>Recent Feedback from Management</span>
                </span>
                <span className="text-[11px] text-slate-400">Live decision stream</span>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {candidates
                  .filter((c) => c.reviewerComments)
                  .slice(0, 2)
                  .map((c) => (
                    <div
                      key={c.id}
                      onClick={() => handleOpenCandidate(c)}
                      className="p-3 rounded-lg border border-slate-200 hover:border-[#3B2384] bg-slate-50/70 hover:bg-white transition cursor-pointer text-xs space-y-1"
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-slate-900">{c.fullName}</span>
                        <StatusBadge status={c.approvalStatus} size="sm" />
                      </div>
                      <p className="text-slate-600 line-clamp-2 italic">
                        "{c.reviewerComments}"
                      </p>
                      <p className="text-[10px] text-slate-400">
                        Reviewed by {c.reviewedBy} • {c.reviewDate}
                      </p>
                    </div>
                  ))}
              </div>
            </div>
          )}

          {/* Candidate Table Section */}
          <div className="bg-white rounded-xl border border-slate-200 shadow-2xs overflow-hidden">
            <div className="p-4 sm:p-5 border-b border-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3 bg-slate-50/50">
              <div>
                <h3 className="text-sm font-bold text-slate-900">Recent Candidate Submissions</h3>
                <p className="text-xs text-slate-500">
                  Showing candidates submitted under your recruiter account ({currentUser.name})
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <div className="relative">
                  <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                  <input
                    type="text"
                    placeholder="Search candidate, skills, client..."
                    value={searchQuery}
                    onChange={(e) => {
                      setSearchQuery(e.target.value);
                      setCurrentPage(1);
                    }}
                    className="pl-8 pr-3 py-1.5 text-xs bg-white rounded-lg border border-slate-300 focus:outline-hidden focus:ring-1 focus:ring-[#3B2384] w-48 sm:w-64"
                  />
                </div>

                <select
                  value={statusFilter}
                  onChange={(e) => {
                    setStatusFilter(e.target.value);
                    setCurrentPage(1);
                  }}
                  className="py-1.5 px-2.5 text-xs bg-white rounded-lg border border-slate-300 text-slate-700 focus:outline-hidden font-medium"
                >
                  <option value="ALL">All Statuses</option>
                  <option value="Pending Approval">Pending Approval</option>
                  <option value="Approved">Approved</option>
                  <option value="Rejected">Rejected</option>
                  <option value="Changes Requested">Changes Requested</option>
                </select>
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-xs">
                <thead>
                  <tr className="bg-[#2D186B] text-white font-bold uppercase text-[11px] tracking-wider">
                    <th className="py-3 px-4">Candidate Name</th>
                    <th className="py-3 px-4">Primary Skills</th>
                    <th className="py-3 px-4">Experience</th>
                    <th className="py-3 px-4">H1B Status</th>
                    <th className="py-3 px-4">Stamping Status</th>
                    <th className="py-3 px-4">Submission Date</th>
                    <th className="py-3 px-4">Resume</th>
                    <th className="py-3 px-4">Approval Status</th>
                    <th className="py-3 px-4 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 text-slate-700">
                  {isLoading ? (
                    <tr>
                      <td colSpan={9} className="py-8 text-center text-slate-500">
                        Loading your candidate submissions...
                      </td>
                    </tr>
                  ) : paginatedCandidates.length === 0 ? (
                    <tr>
                      <td colSpan={9} className="py-12 text-center">
                        <AlertCircle className="w-8 h-8 text-slate-300 mx-auto mb-2" />
                        <p className="text-sm font-semibold text-slate-700">No candidates found</p>
                      </td>
                    </tr>
                  ) : (
                    paginatedCandidates.map((c) => (
                      <tr
                        key={c.id}
                        className="hover:bg-purple-50/40 transition cursor-pointer"
                        onClick={() => handleOpenCandidate(c)}
                      >
                        <td className="py-3.5 px-4">
                          <div className="font-bold text-slate-900 hover:text-[#3B2384] transition">
                            {c.fullName}
                          </div>
                          <div className="text-[11px] text-slate-500 truncate max-w-[180px]">
                            {c.designation} • {c.targetClient}
                          </div>
                        </td>

                        <td className="py-3.5 px-4">
                          <div className="flex flex-wrap gap-1 max-w-[200px]">
                            {c.primarySkills.slice(0, 3).map((skill) => (
                              <span
                                key={skill}
                                className="px-1.5 py-0.5 rounded text-[10px] bg-slate-100 text-slate-800 border border-slate-200 font-medium"
                              >
                                {skill}
                              </span>
                            ))}
                          </div>
                        </td>

                        <td className="py-3.5 px-4 whitespace-nowrap">
                          <span className="font-bold text-slate-900">{c.totalExperienceYears} yrs</span>
                          <span className="text-[11px] text-slate-400 block font-normal">
                            ({c.usItExperienceYears} yrs US)
                          </span>
                        </td>

                        <td className="py-3.5 px-4 whitespace-nowrap">
                          <H1BBadge status={c.h1bStatus} size="sm" />
                        </td>

                        <td className="py-3.5 px-4 whitespace-nowrap">
                          <StampingBadge status={c.stampingStatus} size="sm" />
                        </td>

                        <td className="py-3.5 px-4 whitespace-nowrap text-slate-500 font-mono text-[11px]">
                          {c.submissionDate}
                        </td>

                        {/* Resume Download Action */}
                        <td className="py-3.5 px-4 whitespace-nowrap">
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              downloadCandidateResume(c);
                            }}
                            className="inline-flex items-center gap-1 text-[11px] font-bold text-[#3B2384] hover:text-[#F57C00] hover:underline bg-purple-50 px-2 py-0.5 rounded border border-purple-200"
                            title="Download resume to local machine"
                          >
                            <Download className="w-3 h-3 text-[#F57C00]" />
                            <span>Download ({c.resumeVersion})</span>
                          </button>
                        </td>

                        <td className="py-3.5 px-4 whitespace-nowrap">
                          <StatusBadge status={c.approvalStatus} size="sm" />
                        </td>

                        <td className="py-3.5 px-4 text-right whitespace-nowrap">
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              handleOpenCandidate(c);
                            }}
                            className="px-2.5 py-1 rounded bg-slate-100 hover:bg-slate-200 text-slate-700 font-medium text-[11px] transition inline-flex items-center gap-1"
                          >
                            <Eye className="w-3 h-3 text-slate-500" />
                            <span>View</span>
                          </button>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>

            {/* Pagination Bar */}
            {filteredCandidates.length > 0 && (
              <div className="px-4 py-3 border-t border-slate-200 flex items-center justify-between text-xs text-slate-500 bg-slate-50/50">
                <div>
                  Showing <span className="font-semibold text-slate-900">{paginatedCandidates.length}</span> of{' '}
                  <span className="font-semibold text-slate-900">{filteredCandidates.length}</span> candidates
                </div>

                <div className="flex items-center gap-2">
                  <button
                    onClick={() => setCurrentPage((p) => Math.max(p - 1, 1))}
                    disabled={currentPage === 1}
                    className="p-1.5 rounded border border-slate-300 bg-white hover:bg-slate-100 disabled:opacity-40"
                  >
                    <ChevronLeft className="w-3.5 h-3.5" />
                  </button>
                  <span className="font-mono text-xs">
                    {currentPage} / {totalPages}
                  </span>
                  <button
                    onClick={() => setCurrentPage((p) => Math.min(p + 1, totalPages))}
                    disabled={currentPage === totalPages}
                    className="p-1.5 rounded border border-slate-300 bg-white hover:bg-slate-100 disabled:opacity-40"
                  >
                    <ChevronRight className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Candidate Detail Modal with Resume Viewer */}
      <CandidateDetailModal
        candidate={selectedCandidate}
        isOpen={isDetailModalOpen}
        onClose={() => setIsDetailModalOpen(false)}
        canReview={false}
      />
    </div>
  );
};
