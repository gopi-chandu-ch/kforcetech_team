import React, { useState, useEffect, useMemo } from 'react';
import { useAuth } from '../context/AuthContext';
import { Candidate } from '../types';
import { api } from '../services/api';
import { StatusBadge, H1BBadge, StampingBadge } from '../components/common/Badge';
import { CandidateDetailModal } from '../components/common/CandidateDetailModal';
import { downloadCandidateResume } from '../utils/downloadResume';
import {
  Search,
  SlidersHorizontal,
  Download,
  ChevronLeft,
  ChevronRight,
  RefreshCw,
  FolderOpen
} from 'lucide-react';

interface CandidateDirectoryProps {
  onNavigateResumeReview: (candidateId: string) => void;
  onNavigateAddCandidate: () => void;
}

export const CandidateDirectory: React.FC<CandidateDirectoryProps> = ({
  onNavigateResumeReview,
  onNavigateAddCandidate,
}) => {
  const { currentUser, liveRevision } = useAuth();
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  // Filters state per prompt specification
  const [searchQuery, setSearchQuery] = useState('');
  const [recruiterFilter, setRecruiterFilter] = useState('ALL');
  const [approvalFilter, setApprovalFilter] = useState('ALL');
  const [h1bFilter, setH1bFilter] = useState('ALL');
  const [stampingFilter, setStampingFilter] = useState('ALL');
  const [skillFilter, setSkillFilter] = useState('ALL');
  const [minExp, setMinExp] = useState<string>('0');

  // Candidate detail modal state
  const [selectedCandidate, setSelectedCandidate] = useState<Candidate | null>(null);
  const [isDetailModalOpen, setIsDetailModalOpen] = useState(false);

  // Pagination
  const [currentPage, setCurrentPage] = useState(1);
  const itemsPerPage = 8;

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

  // Unique lists for filter dropdowns
  const uniqueRecruiters = useMemo(() => {
    return Array.from(new Set(candidates.map((c) => c.recruiterName))).sort();
  }, [candidates]);

  // Filter candidates based on all 7 filter criteria
  const filteredCandidates = useMemo(() => {
    return candidates.filter((c) => {
      // Search
      const searchMatch =
        !searchQuery ||
        c.fullName.toLowerCase().includes(searchQuery.toLowerCase()) ||
        c.primarySkills.some((s) => s.toLowerCase().includes(searchQuery.toLowerCase())) ||
        c.targetClient.toLowerCase().includes(searchQuery.toLowerCase()) ||
        c.currentLocation.toLowerCase().includes(searchQuery.toLowerCase());

      // Recruiter filter
      const recruiterMatch = recruiterFilter === 'ALL' || c.recruiterName === recruiterFilter;

      // Approval filter
      const approvalMatch = approvalFilter === 'ALL' || c.approvalStatus === approvalFilter;

      // H1B filter
      const h1bMatch = h1bFilter === 'ALL' || c.h1bStatus === h1bFilter;

      // Stamping filter
      const stampingMatch = stampingFilter === 'ALL' || c.stampingStatus === stampingFilter;

      // Min Experience
      const expMatch = c.totalExperienceYears >= parseFloat(minExp || '0');

      // Skill filter
      const skillMatch =
        skillFilter === 'ALL' ||
        c.primarySkills.some((s) => s.toLowerCase().includes(skillFilter.toLowerCase()));

      return searchMatch && recruiterMatch && approvalMatch && h1bMatch && stampingMatch && expMatch && skillMatch;
    });
  }, [candidates, searchQuery, recruiterFilter, approvalFilter, h1bFilter, stampingFilter, minExp, skillFilter]);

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

  const handleResetFilters = () => {
    setSearchQuery('');
    setRecruiterFilter('ALL');
    setApprovalFilter('ALL');
    setH1bFilter('ALL');
    setStampingFilter('ALL');
    setSkillFilter('ALL');
    setMinExp('0');
    setCurrentPage(1);
  };

  const canReview = currentUser?.role === 'super_admin' || currentUser?.role === 'manager';

  return (
    <div className="space-y-5">
      {/* Directory Header */}
      <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-2xs flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <FolderOpen className="w-5 h-5 text-blue-600" />
            <h1 className="text-lg font-bold text-slate-900">Enterprise Candidate Directory</h1>
            <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-blue-50 text-blue-700 border border-blue-200">
              {filteredCandidates.length} Candidates
            </span>
          </div>
          <p className="text-xs text-slate-500 mt-0.5">
            {currentUser?.role === 'super_admin'
              ? 'Complete organization-wide candidate repository'
              : currentUser?.role === 'manager'
              ? 'Permitted candidate pool assigned to your management pod'
              : `Showing candidates submitted by your desk (${currentUser?.name})`}
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={onNavigateAddCandidate}
            className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold shadow-2xs transition"
          >
            + Add New Candidate
          </button>
        </div>
      </div>

      {/* Comprehensive Filter Bar (7 Filters per Requirement) */}
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-2xs space-y-3">
        <div className="flex items-center justify-between text-xs font-semibold text-slate-700 pb-2 border-b border-slate-100">
          <div className="flex items-center gap-1.5">
            <SlidersHorizontal className="w-3.5 h-3.5 text-blue-600" />
            <span>Search & Multi-Parameter Filter Engine</span>
          </div>
          <button
            onClick={handleResetFilters}
            className="text-xs text-blue-600 hover:text-blue-800 font-medium flex items-center gap-1"
          >
            <RefreshCw className="w-3 h-3" />
            <span>Reset Filters</span>
          </button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-2.5 text-xs">
          {/* 1. Global Search */}
          <div className="lg:col-span-2 relative">
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              placeholder="Search candidate name, skills, client, city..."
              value={searchQuery}
              onChange={(e) => {
                setSearchQuery(e.target.value);
                setCurrentPage(1);
              }}
              className="w-full pl-8 pr-3 py-2 rounded-lg border border-slate-300 text-slate-900 bg-white focus:outline-hidden focus:ring-1 focus:ring-blue-500 text-xs"
            />
          </div>

          {/* 2. Recruiter Filter (Visible for Admin) */}
          {currentUser?.role !== 'recruiter' && (
            <div>
              <select
                value={recruiterFilter}
                onChange={(e) => {
                  setRecruiterFilter(e.target.value);
                  setCurrentPage(1);
                }}
                className="w-full py-2 px-2.5 rounded-lg border border-slate-300 text-slate-800 bg-white focus:outline-hidden focus:ring-1 focus:ring-blue-500 text-xs font-medium"
              >
                <option value="ALL">All Recruiters (20)</option>
                {uniqueRecruiters.map((r) => (
                  <option key={r} value={r}>{r}</option>
                ))}
              </select>
            </div>
          )}

          {/* 3. Approval Status */}
          <div>
            <select
              value={approvalFilter}
              onChange={(e) => {
                setApprovalFilter(e.target.value);
                setCurrentPage(1);
              }}
              className="w-full py-2 px-2.5 rounded-lg border border-slate-300 text-slate-800 bg-white focus:outline-hidden focus:ring-1 focus:ring-blue-500 text-xs font-medium"
            >
              <option value="ALL">All Statuses</option>
              <option value="Draft">Draft</option>
              <option value="Pending Approval">Pending Approval</option>
              <option value="Approved">Approved</option>
              <option value="Rejected">Rejected</option>
              <option value="Changes Requested">Changes Requested</option>
            </select>
          </div>

          {/* 4. H1B Status */}
          <div>
            <select
              value={h1bFilter}
              onChange={(e) => {
                setH1bFilter(e.target.value);
                setCurrentPage(1);
              }}
              className="w-full py-2 px-2.5 rounded-lg border border-slate-300 text-slate-800 bg-white focus:outline-hidden focus:ring-1 focus:ring-blue-500 text-xs font-medium"
            >
              <option value="ALL">All H-1B Statuses</option>
              <option value="H-1B Active & Stamped">H-1B Active & Stamped</option>
              <option value="H-1B Active, Stamping Required">H-1B Active, Stamping Req</option>
              <option value="Outdated H-1B">Outdated H-1B</option>
            </select>
          </div>

          {/* 5. Stamping Status */}
          <div>
            <select
              value={stampingFilter}
              onChange={(e) => {
                setStampingFilter(e.target.value);
                setCurrentPage(1);
              }}
              className="w-full py-2 px-2.5 rounded-lg border border-slate-300 text-slate-800 bg-white focus:outline-hidden focus:ring-1 focus:ring-blue-500 text-xs font-medium"
            >
              <option value="ALL">All Stamping Foils</option>
              <option value="Valid Stamp Foil">Valid Stamp Foil</option>
              <option value="Drop-box Eligible">Drop-box Eligible</option>
              <option value="Consular Interview Needed">Consular Interview</option>
              <option value="Expired / 221(g) Pending">Expired / 221(g)</option>
            </select>
          </div>

          {/* 6. Min Experience */}
          <div>
            <select
              value={minExp}
              onChange={(e) => {
                setMinExp(e.target.value);
                setCurrentPage(1);
              }}
              className="w-full py-2 px-2.5 rounded-lg border border-slate-300 text-slate-800 bg-white focus:outline-hidden focus:ring-1 focus:ring-blue-500 text-xs font-medium"
            >
              <option value="0">Min Exp: Any</option>
              <option value="5">5+ Years</option>
              <option value="8">8+ Years</option>
              <option value="10">10+ Years</option>
            </select>
          </div>
        </div>
      </div>

      {/* Directory Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-2xs overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="bg-slate-100/80 border-b border-slate-200 text-slate-600 font-semibold uppercase text-[11px] tracking-wider">
                <th className="py-3 px-4">Candidate Name</th>
                <th className="py-3 px-4">Resume</th>
                <th className="py-3 px-4">Recruiter</th>
                <th className="py-3 px-4">Primary Skills</th>
                <th className="py-3 px-4">Experience</th>
                <th className="py-3 px-4">Current Location</th>
                <th className="py-3 px-4">H1B Status</th>
                <th className="py-3 px-4">Visa Stamping</th>
                <th className="py-3 px-4">Submission Date</th>
                <th className="py-3 px-4">Approval Status</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-slate-700">
              {isLoading ? (
                <tr>
                  <td colSpan={11} className="py-8 text-center text-slate-500">
                    Loading directory candidates...
                  </td>
                </tr>
              ) : paginatedCandidates.length === 0 ? (
                <tr>
                  <td colSpan={11} className="py-12 text-center text-slate-500">
                    No candidates matched your search criteria.
                  </td>
                </tr>
              ) : (
                paginatedCandidates.map((c) => (
                  <tr
                    key={c.id}
                    onClick={() => handleOpenCandidate(c)}
                    className="hover:bg-slate-50 transition cursor-pointer"
                  >
                    {/* Candidate Name */}
                    <td className="py-3.5 px-4">
                      <div className="font-semibold text-slate-900 hover:text-blue-600 transition">
                        {c.fullName}
                      </div>
                      <div className="text-[11px] text-slate-500 truncate max-w-[160px]">
                        {c.designation}
                      </div>
                    </td>

                    {/* Resume Preview & Real Download */}
                    <td className="py-3.5 px-4 whitespace-nowrap">
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          downloadCandidateResume(c);
                        }}
                        className="inline-flex items-center gap-1.5 text-[11px] text-[#3B2384] font-bold hover:text-[#F57C00] hover:underline bg-purple-50 px-2.5 py-1 rounded border border-purple-200"
                        title="Download candidate resume to local system"
                      >
                        <Download className="w-3.5 h-3.5 text-[#F57C00]" />
                        <span>Download ({c.resumeVersion})</span>
                      </button>
                    </td>

                    {/* Recruiter */}
                    <td className="py-3.5 px-4 whitespace-nowrap font-medium text-slate-800">
                      {c.recruiterName}
                    </td>

                    {/* Skills */}
                    <td className="py-3.5 px-4">
                      <div className="flex flex-wrap gap-1 max-w-[180px]">
                        {c.primarySkills.slice(0, 2).map((s) => (
                          <span key={s} className="px-1.5 py-0.5 rounded text-[10px] bg-slate-100 text-slate-800 border border-slate-200 font-medium">
                            {s}
                          </span>
                        ))}
                      </div>
                    </td>

                    {/* Experience */}
                    <td className="py-3.5 px-4 whitespace-nowrap">
                      <span className="font-semibold text-slate-900">{c.totalExperienceYears}y</span>
                      <span className="text-[10px] text-slate-400 block font-normal">
                        ({c.usItExperienceYears}y US)
                      </span>
                    </td>

                    {/* Current Location */}
                    <td className="py-3.5 px-4 whitespace-nowrap text-slate-600 text-[11px]">
                      {c.currentLocation}
                    </td>

                    {/* H1B Status */}
                    <td className="py-3.5 px-4 whitespace-nowrap">
                      <H1BBadge status={c.h1bStatus} size="sm" />
                    </td>

                    {/* Visa Stamping */}
                    <td className="py-3.5 px-4 whitespace-nowrap">
                      <StampingBadge status={c.stampingStatus} size="sm" />
                    </td>

                    {/* Submission Date */}
                    <td className="py-3.5 px-4 whitespace-nowrap font-mono text-[11px] text-slate-500">
                      {c.submissionDate}
                    </td>

                    {/* Approval Status */}
                    <td className="py-3.5 px-4 whitespace-nowrap">
                      <StatusBadge status={c.approvalStatus} size="sm" />
                    </td>

                    {/* Actions */}
                    <td className="py-3.5 px-4 text-right whitespace-nowrap">
                      <div className="flex items-center justify-end gap-1.5">
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            handleOpenCandidate(c);
                          }}
                          className="px-2 py-1 rounded bg-slate-100 hover:bg-slate-200 text-slate-700 text-[11px] font-medium"
                        >
                          View
                        </button>
                        {canReview && (
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              onNavigateResumeReview(c.id);
                            }}
                            className="px-2 py-1 rounded bg-blue-50 hover:bg-blue-100 text-blue-700 border border-blue-200 text-[11px] font-semibold"
                          >
                            Review
                          </button>
                        )}
                      </div>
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

      {/* Candidate Detail Modal */}
      <CandidateDetailModal
        candidate={selectedCandidate}
        isOpen={isDetailModalOpen}
        onClose={() => setIsDetailModalOpen(false)}
        canReview={canReview}
        onOpenReview={onNavigateResumeReview}
      />
    </div>
  );
};
