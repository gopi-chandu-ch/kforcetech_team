import React, { useState, useMemo } from 'react';
import { Candidate, CandidateStatus, H1BStatus } from '../../types';
import { downloadCandidateResume, downloadH1BCopy } from '../../utils/downloadResume';
import { parseResumeFile } from '../../utils/resumeParser';
import { registerCandidateFile } from '../../utils/fileRegistry';
import {
  FileSpreadsheet,
  Download,
  Plus,
  Upload,
  Search,
  FileText,
  Check,
  Sparkles,
  ZoomIn,
  ZoomOut,
  Filter,
  CheckCircle2,
  Clock,
  XCircle,
  RefreshCw,
  Eye,
  SlidersHorizontal,
  ChevronDown,
  Layers
} from 'lucide-react';

interface ExcelCandidateGridProps {
  candidates: Candidate[];
  onAddCandidate: () => void;
  onOpenCandidateDetail: (candidate: Candidate) => void;
  onCandidateAdded?: (newCandidate: Candidate) => void;
  userRole?: string;
  userName?: string;
}

export const ExcelCandidateGrid: React.FC<ExcelCandidateGridProps> = ({
  candidates,
  onAddCandidate,
  onOpenCandidateDetail,
  onCandidateAdded,
  userRole = 'recruiter',
  userName = 'Rahul Sharma',
}) => {
  // Zoom level state (matches user's screenshot e.g. 75%, 100%, 125%)
  const [zoomLevel, setZoomLevel] = useState<number>(100);

  // Selected cell & row for formula bar display
  const [selectedRowId, setSelectedRowId] = useState<string>(candidates[0]?.id || '1');
  const [selectedCellContent, setSelectedCellContent] = useState<string>(candidates[0]?.fullName || '');

  // Inline column filters (per screenshot: filter row directly under each header)
  const [filters, setFilters] = useState({
    globalSearch: '',
    email: '',
    phone: '',
    skills: '',
    h1bStatus: 'All',
    location: '',
    experience: '',
    status: 'All',
    addedBy: '',
    reviewedBy: '',
  });

  // Auto-parser modal state
  const [isParserModalOpen, setIsParserModalOpen] = useState(false);
  const [isParsing, setIsParsing] = useState(false);
  const [parsedCandidate, setParsedCandidate] = useState<any>(null);
  const [uploadedFile, setUploadedFile] = useState<File | null>(null);
  const [parseSuccessMsg, setParseSuccessMsg] = useState('');

  // Selected row checkboxes
  const [selectedRows, setSelectedRows] = useState<Record<string, boolean>>({});

  // Filtered candidate rows
  const filteredCandidates = useMemo(() => {
    return candidates.filter((c) => {
      // Global search
      if (filters.globalSearch) {
        const query = filters.globalSearch.toLowerCase();
        const matchesGlobal =
          c.fullName.toLowerCase().includes(query) ||
          c.email.toLowerCase().includes(query) ||
          c.phone.toLowerCase().includes(query) ||
          c.primarySkills.some((s) => s.toLowerCase().includes(query)) ||
          c.currentLocation.toLowerCase().includes(query) ||
          c.recruiterName.toLowerCase().includes(query);
        if (!matchesGlobal) return false;
      }

      // Column-specific inline filters
      if (filters.email && !c.email.toLowerCase().includes(filters.email.toLowerCase())) return false;
      if (filters.phone && !c.phone.includes(filters.phone)) return false;
      if (filters.skills && !c.primarySkills.some((s) => s.toLowerCase().includes(filters.skills.toLowerCase()))) return false;
      if (filters.h1bStatus !== 'All' && !c.h1bStatus.toLowerCase().includes(filters.h1bStatus.toLowerCase())) return false;
      if (filters.location && !c.currentLocation.toLowerCase().includes(filters.location.toLowerCase())) return false;
      if (filters.experience && c.totalExperienceYears < parseFloat(filters.experience)) return false;
      if (filters.status !== 'All' && c.approvalStatus !== filters.status) return false;
      if (filters.addedBy && !c.recruiterName.toLowerCase().includes(filters.addedBy.toLowerCase())) return false;
      if (filters.reviewedBy && (!c.reviewedBy || !c.reviewedBy.toLowerCase().includes(filters.reviewedBy.toLowerCase()))) return false;

      return true;
    });
  }, [candidates, filters]);

  // Handle row selection for formula bar
  const handleSelectRow = (candidate: Candidate, cellValue: string) => {
    setSelectedRowId(candidate.id);
    setSelectedCellContent(cellValue || candidate.fullName);
  };

  // Handle direct file upload for automatic parsing
  const handleFileUploadAndParse = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setUploadedFile(file);
    setIsParsing(true);
    setParseSuccessMsg('');

    try {
      const extracted = await parseResumeFile(file);
      setParsedCandidate(extracted);
      setParseSuccessMsg(`Parsed successfully! Attributes arranged for ${extracted.fullName}.`);
      // Register uploaded file immediately
      await registerCandidateFile(file.name, file, file.name, extracted.fullName);
    } catch (err) {
      alert('Failed to parse resume file. Please ensure it is a valid PDF or text document.');
    } finally {
      setIsParsing(false);
    }
  };

  // Confirm adding parsed candidate directly to dashboard sheet
  const handleConfirmParsedCandidate = async () => {
    if (!parsedCandidate) return;

    const newCand: Candidate = {
      ...parsedCandidate,
      id: `cand-${String(candidates.length + 1).padStart(3, '0')}`,
      recruiterId: 'usr-current',
      recruiterName: userName,
      submissionDate: new Date().toISOString().slice(0, 10),
      approvalStatus: 'Pending Approval',
      lastUpdated: 'Just now',
      resumeVersion: 'v1.0',
    };

    if (uploadedFile) {
      await registerCandidateFile(newCand.id, uploadedFile, newCand.resumeFileName, newCand.fullName);
    }

    if (onCandidateAdded) {
      onCandidateAdded(newCand);
    }

    setIsParserModalOpen(false);
    setParsedCandidate(null);
    setUploadedFile(null);
    setParseSuccessMsg('');
    alert(`Candidate "${newCand.fullName}" has been arranged into the Excel sheet columns!`);
  };

  // Export current view as CSV / Excel
  const handleExportCSV = () => {
    const headers = [
      '#', 'Name', 'Email', 'Phone', 'Skills', 'H1B Status', 'Location',
      'Experience (Years)', 'Resume File', 'Approval Status', 'Added By', 'Submission Date', 'Reviewed By', 'Reviewer Notes'
    ];

    const rows = filteredCandidates.map((c, idx) => [
      idx + 1,
      `"${c.fullName}"`,
      `"${c.email}"`,
      `"${c.phone}"`,
      `"${c.primarySkills.join('; ')}"`,
      `"${c.h1bStatus}"`,
      `"${c.currentLocation}"`,
      c.totalExperienceYears,
      `"${c.resumeFileName}"`,
      `"${c.approvalStatus}"`,
      `"${c.recruiterName}"`,
      `"${c.submissionDate}"`,
      `"${c.reviewedBy || ''}"`,
      `"${(c.reviewerComments || '').replace(/"/g, '""')}"`
    ]);

    const csvContent = 'data:text/csv;charset=utf-8,' + [headers.join(','), ...rows.map(e => e.join(','))].join('\n');
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement('a');
    link.setAttribute('href', encodedUri);
    link.setAttribute('download', `KforceTech_Candidates_${new Date().toISOString().slice(0, 10)}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  return (
    <div className="bg-white rounded-xl border border-slate-300 shadow-sm overflow-hidden flex flex-col font-sans text-xs">
      {/* 1. TOP HEADER RIBBON (Company Colors: Deep Purple #3B2384 & Vivid Orange Accent) */}
      <div className="bg-[#2D186B] text-white px-4 py-2.5 flex flex-wrap items-center justify-between gap-3 border-b-2 border-[#F57C00]">
        {/* Left branding */}
        <div className="flex items-center gap-3">
          <div className="bg-white px-2 py-0.5 rounded shadow-xs flex items-center">
            <img src="/kforcetech-logo.png" alt="KforceTech" className="h-6 w-auto object-contain" />
          </div>
          <div>
            <h2 className="font-extrabold text-sm tracking-tight text-white flex items-center gap-2">
              <span>Kforcetech - Candidate Tracker</span>
            </h2>
            <span className="text-[10px] text-purple-200 block font-mono">
              Candidates.xlsx — shared office workbook
            </span>
          </div>
        </div>

        {/* Center & Right Controls (Zoom, Persona, Buttons) */}
        <div className="flex items-center gap-2.5">
          {/* Zoom Controls (75%, 100%, 125%) */}
          <div className="flex items-center bg-[#1E0E45]/80 px-2 py-1 rounded border border-purple-800 text-[11px]">
            <span className="font-mono text-purple-200 mr-2">{zoomLevel}%</span>
            <button
              onClick={() => setZoomLevel((z) => Math.max(z - 15, 75))}
              className="px-1 text-purple-300 hover:text-white font-bold"
              title="Zoom out"
            >
              -
            </button>
            <button
              onClick={() => setZoomLevel((z) => Math.min(z + 15, 125))}
              className="px-1 text-purple-300 hover:text-white font-bold ml-1"
              title="Zoom in"
            >
              +
            </button>
          </div>

          {/* User Persona Pill */}
          <div className="hidden sm:inline-flex items-center px-2.5 py-1 rounded bg-[#3B2384] border border-purple-400/40 text-[11px] font-semibold text-purple-100 uppercase tracking-wider">
            {userRole === 'super_admin' ? 'ADMIN' : `RECRUITER - ${userName.toUpperCase()}`}
          </div>
        </div>
      </div>

      {/* 2. EXCEL ACTION TOOLBAR */}
      <div className="bg-slate-50 border-b border-slate-200 px-4 py-2 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          {/* Primary + Add Candidate (Vibrant Orange Button matching user screenshot) */}
          <button
            onClick={onAddCandidate}
            className="px-3.5 py-1.5 rounded-md bg-[#F57C00] hover:bg-[#E65100] text-white font-bold text-xs shadow-xs transition flex items-center gap-1.5 cursor-pointer"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>+ Add Candidate</span>
          </button>

          {/* Auto-Parse Resume & Arrange Attributes */}
          <button
            onClick={() => setIsParserModalOpen(true)}
            className="px-3 py-1.5 rounded-md bg-[#3B2384] hover:bg-[#2D186B] text-white font-semibold text-xs shadow-xs transition flex items-center gap-1.5 cursor-pointer"
            title="Upload any candidate resume to automatically extract fields into the Excel sheet"
          >
            <Sparkles className="w-3.5 h-3.5 text-[#F57C00]" />
            <span>Auto-Parse Resume</span>
          </button>

          {/* Export Excel (.xlsx/.csv) */}
          <button
            onClick={handleExportCSV}
            className="px-3 py-1.5 rounded-md border border-slate-300 bg-white hover:bg-slate-100 text-slate-700 font-medium text-xs transition flex items-center gap-1.5"
          >
            <FileSpreadsheet className="w-3.5 h-3.5 text-emerald-600" />
            <span>Export Excel</span>
          </button>
        </div>

        {/* Global Search across all columns */}
        <div className="relative w-64">
          <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            placeholder="Search all columns..."
            value={filters.globalSearch}
            onChange={(e) => setFilters({ ...filters, globalSearch: e.target.value })}
            className="w-full pl-8 pr-3 py-1 text-xs bg-white rounded border border-slate-300 focus:outline-hidden focus:ring-1 focus:ring-[#3B2384]"
          />
        </div>
      </div>

      {/* 3. EXCEL FORMULA BAR (id - row [x] | fx [cell value]) */}
      <div className="bg-slate-100/90 border-b border-slate-300 px-4 py-1.5 flex items-center gap-3 text-xs font-mono text-slate-700">
        <div className="flex items-center gap-1 bg-white px-2 py-0.5 rounded border border-slate-300 shadow-2xs font-semibold text-slate-900 min-w-[90px]">
          <span>id - row</span>
          <span className="text-[#3B2384]">{selectedRowId}</span>
        </div>
        <div className="text-slate-400 font-bold italic">fx</div>
        <div className="flex-1 bg-white px-3 py-0.5 rounded border border-slate-300 text-slate-800 truncate shadow-2xs">
          {selectedCellContent || 'Select any cell to inspect or edit'}
        </div>
      </div>

      {/* 4. SPREADSHEET TABLE WITH DEEP PURPLE HEADER & INLINE COLUMN FILTERS */}
      <div className="overflow-x-auto flex-1">
        <table
          style={{ zoom: `${zoomLevel}%` }}
          className="w-full text-left border-collapse text-xs select-text"
        >
          {/* Header Row: Deep Purple background #2D186B, white bold text */}
          <thead>
            <tr className="bg-[#2D186B] text-white text-[11px] font-bold tracking-wider select-none border-b border-purple-900">
              <th className="py-2.5 px-2 text-center w-8 border-r border-purple-800/60">
                <input
                  type="checkbox"
                  onChange={(e) => {
                    const checked = e.target.checked;
                    const next: Record<string, boolean> = {};
                    filteredCandidates.forEach((c) => (next[c.id] = checked));
                    setSelectedRows(next);
                  }}
                  className="rounded border-purple-400 cursor-pointer"
                />
              </th>
              <th className="py-2.5 px-3 w-10 text-center border-r border-purple-800/60">#</th>
              <th className="py-2.5 px-3 min-w-[200px] border-r border-purple-800/60">Email / Candidate</th>
              <th className="py-2.5 px-3 min-w-[130px] border-r border-purple-800/60">Phone No</th>
              <th className="py-2.5 px-3 min-w-[180px] border-r border-purple-800/60">Skills</th>
              <th className="py-2.5 px-3 min-w-[140px] border-r border-purple-800/60">H1B Status</th>
              <th className="py-2.5 px-3 min-w-[150px] border-r border-purple-800/60">Location</th>
              <th className="py-2.5 px-3 min-w-[100px] text-center border-r border-purple-800/60">Experience (Years)</th>
              <th className="py-2.5 px-3 min-w-[160px] border-r border-purple-800/60">Resume</th>
              <th className="py-2.5 px-3 min-w-[160px] border-r border-purple-800/60">H1B Copy</th>
              <th className="py-2.5 px-3 min-w-[120px] text-center border-r border-purple-800/60">Status</th>
              <th className="py-2.5 px-3 min-w-[110px] border-r border-purple-800/60">Added By</th>
              <th className="py-2.5 px-3 min-w-[140px] border-r border-purple-800/60">Added At</th>
              <th className="py-2.5 px-3 min-w-[110px] border-r border-purple-800/60">Reviewed By</th>
              <th className="py-2.5 px-3 min-w-[140px] border-r border-purple-800/60">Reviewed At</th>
              <th className="py-2.5 px-3 min-w-[180px]">Review Note</th>
            </tr>

            {/* INLINE FILTER ROW (Directly beneath each header per screenshot) */}
            <tr className="bg-[#3B2384] text-slate-800 border-b-2 border-slate-300">
              <th className="p-1 border-r border-purple-700/60"></th>
              <th className="p-1 border-r border-purple-700/60"></th>
              <th className="p-1 border-r border-purple-700/60">
                <input
                  type="text"
                  placeholder="Filter email..."
                  value={filters.email}
                  onChange={(e) => setFilters({ ...filters, email: e.target.value })}
                  className="w-full px-2 py-1 bg-white rounded text-[11px] border border-slate-300 focus:outline-hidden"
                />
              </th>
              <th className="p-1 border-r border-purple-700/60">
                <input
                  type="text"
                  placeholder="Filter phone..."
                  value={filters.phone}
                  onChange={(e) => setFilters({ ...filters, phone: e.target.value })}
                  className="w-full px-2 py-1 bg-white rounded text-[11px] border border-slate-300 focus:outline-hidden"
                />
              </th>
              <th className="p-1 border-r border-purple-700/60">
                <input
                  type="text"
                  placeholder="Filter skills..."
                  value={filters.skills}
                  onChange={(e) => setFilters({ ...filters, skills: e.target.value })}
                  className="w-full px-2 py-1 bg-white rounded text-[11px] border border-slate-300 focus:outline-hidden"
                />
              </th>
              <th className="p-1 border-r border-purple-700/60">
                <select
                  value={filters.h1bStatus}
                  onChange={(e) => setFilters({ ...filters, h1bStatus: e.target.value })}
                  className="w-full px-1.5 py-1 bg-white rounded text-[11px] border border-slate-300 focus:outline-hidden font-medium"
                >
                  <option value="All">All H1B</option>
                  <option value="Active">Active & Stamped</option>
                  <option value="Stamping">Stamping Required</option>
                  <option value="Outdated">Outdated</option>
                </select>
              </th>
              <th className="p-1 border-r border-purple-700/60">
                <input
                  type="text"
                  placeholder="Filter location..."
                  value={filters.location}
                  onChange={(e) => setFilters({ ...filters, location: e.target.value })}
                  className="w-full px-2 py-1 bg-white rounded text-[11px] border border-slate-300 focus:outline-hidden"
                />
              </th>
              <th className="p-1 border-r border-purple-700/60">
                <input
                  type="number"
                  placeholder="Min exp..."
                  value={filters.experience}
                  onChange={(e) => setFilters({ ...filters, experience: e.target.value })}
                  className="w-full px-2 py-1 bg-white rounded text-[11px] border border-slate-300 focus:outline-hidden text-center"
                />
              </th>
              <th className="p-1 border-r border-purple-700/60"></th>
              <th className="p-1 border-r border-purple-700/60"></th>
              <th className="p-1 border-r border-purple-700/60">
                <select
                  value={filters.status}
                  onChange={(e) => setFilters({ ...filters, status: e.target.value })}
                  className="w-full px-1.5 py-1 bg-white rounded text-[11px] border border-slate-300 focus:outline-hidden font-medium"
                >
                  <option value="All">All Status</option>
                  <option value="Approved">Approved</option>
                  <option value="Pending Approval">Pending</option>
                  <option value="Rejected">Rejected</option>
                  <option value="Changes Requested">Changes</option>
                </select>
              </th>
              <th className="p-1 border-r border-purple-700/60">
                <input
                  type="text"
                  placeholder="Filter recruiter..."
                  value={filters.addedBy}
                  onChange={(e) => setFilters({ ...filters, addedBy: e.target.value })}
                  className="w-full px-2 py-1 bg-white rounded text-[11px] border border-slate-300 focus:outline-hidden"
                />
              </th>
              <th className="p-1 border-r border-purple-700/60"></th>
              <th className="p-1 border-r border-purple-700/60">
                <input
                  type="text"
                  placeholder="Filter reviewer..."
                  value={filters.reviewedBy}
                  onChange={(e) => setFilters({ ...filters, reviewedBy: e.target.value })}
                  className="w-full px-2 py-1 bg-white rounded text-[11px] border border-slate-300 focus:outline-hidden"
                />
              </th>
              <th className="p-1 border-r border-purple-700/60"></th>
              <th className="p-1"></th>
            </tr>
          </thead>

          {/* SPREADSHEET DATA ROWS */}
          <tbody className="divide-y divide-slate-200 text-slate-800">
            {filteredCandidates.length === 0 ? (
              <tr>
                <td colSpan={16} className="py-12 text-center text-slate-500 bg-slate-50">
                  <FileSpreadsheet className="w-8 h-8 text-slate-300 mx-auto mb-2" />
                  <p className="font-semibold text-slate-700">No matching candidate rows found</p>
                  <p className="text-[11px] text-slate-400 mt-0.5">
                    Clear the filter row or use "Auto-Parse Resume" to append new candidates.
                  </p>
                </td>
              </tr>
            ) : (
              filteredCandidates.map((c, idx) => {
                const isSelected = selectedRowId === c.id;

                return (
                  <tr
                    key={c.id}
                    onClick={() => handleSelectRow(c, `${c.fullName} <${c.email}>`)}
                    className={`transition-colors cursor-pointer text-xs ${
                      isSelected
                        ? 'bg-purple-50/70 font-medium'
                        : idx % 2 === 0
                        ? 'bg-white hover:bg-slate-50'
                        : 'bg-slate-50/50 hover:bg-slate-100/70'
                    }`}
                  >
                    {/* Checkbox */}
                    <td className="py-2.5 px-2 text-center border-r border-slate-200">
                      <input
                        type="checkbox"
                        checked={!!selectedRows[c.id]}
                        onChange={(e) => {
                          e.stopPropagation();
                          setSelectedRows({ ...selectedRows, [c.id]: e.target.checked });
                        }}
                        className="rounded border-slate-300 text-[#3B2384] cursor-pointer"
                      />
                    </td>

                    {/* Row # */}
                    <td className="py-2.5 px-3 text-center text-slate-500 font-mono text-[11px] border-r border-slate-200">
                      {idx + 1}
                    </td>

                    {/* Email / Candidate Name */}
                    <td
                      onClick={() => handleSelectRow(c, c.email)}
                      className="py-2.5 px-3 border-r border-slate-200"
                    >
                      <div className="font-semibold text-slate-900 hover:text-[#3B2384] flex items-center justify-between">
                        <span>{c.fullName}</span>
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            onOpenCandidateDetail(c);
                          }}
                          className="text-[10px] text-slate-400 hover:text-[#3B2384] ml-1"
                          title="Open profile details"
                        >
                          <Eye className="w-3 h-3" />
                        </button>
                      </div>
                      <div className="text-[11px] text-slate-500 font-mono">{c.email}</div>
                    </td>

                    {/* Phone No */}
                    <td
                      onClick={() => handleSelectRow(c, c.phone)}
                      className="py-2.5 px-3 font-mono text-[11px] text-slate-700 border-r border-slate-200"
                    >
                      {c.phone}
                    </td>

                    {/* Skills */}
                    <td
                      onClick={() => handleSelectRow(c, c.primarySkills.join(', '))}
                      className="py-2.5 px-3 border-r border-slate-200"
                    >
                      <div className="flex flex-wrap gap-1">
                        {c.primarySkills.slice(0, 3).map((s) => (
                          <span
                            key={s}
                            className="px-1.5 py-0.5 rounded text-[10px] bg-slate-100 text-slate-800 border border-slate-200 font-medium"
                          >
                            {s}
                          </span>
                        ))}
                      </div>
                    </td>

                    {/* H1B Status */}
                    <td
                      onClick={() => handleSelectRow(c, c.h1bStatus)}
                      className="py-2.5 px-3 border-r border-slate-200 whitespace-nowrap"
                    >
                      <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-purple-700 bg-purple-50 px-2 py-0.5 rounded border border-purple-200">
                        {c.h1bStatus.includes('Active') ? 'Active' : c.h1bStatus}
                      </span>
                    </td>

                    {/* Location */}
                    <td
                      onClick={() => handleSelectRow(c, c.currentLocation)}
                      className="py-2.5 px-3 text-slate-600 border-r border-slate-200"
                    >
                      {c.currentLocation}
                    </td>

                    {/* Experience (Years) */}
                    <td
                      onClick={() => handleSelectRow(c, `${c.totalExperienceYears} Years`)}
                      className="py-2.5 px-3 text-center font-bold text-slate-900 border-r border-slate-200"
                    >
                      {c.totalExperienceYears}
                    </td>

                    {/* Resume Download Link (REAL LOCAL FILE DOWNLOAD) */}
                    <td className="py-2.5 px-3 border-r border-slate-200 whitespace-nowrap">
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          downloadCandidateResume(c);
                        }}
                        className="inline-flex items-center gap-1 text-[11px] font-bold text-[#3B2384] hover:text-[#F57C00] hover:underline"
                        title="Download candidate resume directly to local machine"
                      >
                        <Download className="w-3 h-3 text-[#F57C00]" />
                        <span className="truncate max-w-[140px]">{c.resumeFileName || 'Resume.pdf'}</span>
                      </button>
                    </td>

                    {/* H1B Copy Download Link (REAL LOCAL FILE DOWNLOAD) */}
                    <td className="py-2.5 px-3 border-r border-slate-200 whitespace-nowrap">
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          downloadH1BCopy(c);
                        }}
                        className="inline-flex items-center gap-1 text-[11px] font-medium text-blue-700 hover:text-blue-900 hover:underline"
                        title="Download H-1B copy / petition verification"
                      >
                        <Download className="w-3 h-3 text-blue-500" />
                        <span className="truncate max-w-[140px]">{c.fullName.replace(/\s+/g, '_')}_H1B.txt</span>
                      </button>
                    </td>

                    {/* Status Badge */}
                    <td className="py-2.5 px-3 text-center border-r border-slate-200 whitespace-nowrap">
                      {c.approvalStatus === 'Approved' && (
                        <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-100 text-emerald-800">
                          Approved
                        </span>
                      )}
                      {c.approvalStatus === 'Pending Approval' && (
                        <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-amber-100 text-amber-800 animate-pulse">
                          Pending
                        </span>
                      )}
                      {c.approvalStatus === 'Rejected' && (
                        <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-rose-100 text-rose-800">
                          Rejected
                        </span>
                      )}
                      {c.approvalStatus === 'Changes Requested' && (
                        <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-purple-100 text-purple-800">
                          Changes
                        </span>
                      )}
                    </td>

                    {/* Added By (Recruiter) */}
                    <td className="py-2.5 px-3 border-r border-slate-200 font-medium text-slate-700">
                      {c.recruiterName}
                    </td>

                    {/* Added At */}
                    <td className="py-2.5 px-3 border-r border-slate-200 font-mono text-[10px] text-slate-500 whitespace-nowrap">
                      {c.submissionDate}
                    </td>

                    {/* Reviewed By */}
                    <td className="py-2.5 px-3 border-r border-slate-200 font-semibold text-slate-900 whitespace-nowrap">
                      {c.reviewedBy || '—'}
                    </td>

                    {/* Reviewed At */}
                    <td className="py-2.5 px-3 border-r border-slate-200 font-mono text-[10px] text-slate-500 whitespace-nowrap">
                      {c.reviewDate || '—'}
                    </td>

                    {/* Review Note */}
                    <td className="py-2.5 px-3 text-slate-600 italic truncate max-w-[200px]">
                      {c.reviewerComments || 'ready to go'}
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>

      {/* 5. EXCEL BOTTOM STATUS BAR (Matches screenshot) */}
      <div className="bg-slate-100 border-t border-slate-300 px-4 py-1.5 flex flex-wrap items-center justify-between gap-3 text-[11px] text-slate-600 font-mono">
        <div className="flex items-center gap-4">
          <span className="font-semibold text-[#3B2384]">Page Size: 25</span>
          <span>
            <strong className="text-slate-900">{filteredCandidates.length}</strong> candidates
          </span>
          <span className="text-slate-400">
            Updated {new Date().toLocaleTimeString()}
          </span>
        </div>

        <div className="text-slate-500 italic">
          Tip: use the filter row under each header • click any document link to download to local system
        </div>
      </div>

      {/* 6. INSTANT RESUME AUTO-PARSER MODAL */}
      {isParserModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-xs">
          <div className="bg-white rounded-2xl shadow-2xl border border-slate-200 max-w-xl w-full p-6 space-y-5 animate-in fade-in zoom-in-95">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <div className="flex items-center gap-2">
                <div className="p-2 rounded-xl bg-purple-100 text-[#3B2384]">
                  <Sparkles className="w-5 h-5 text-[#F57C00]" />
                </div>
                <div>
                  <h3 className="text-base font-bold text-slate-900">
                    Instant Resume Auto-Parser & Attribute Extractor
                  </h3>
                  <p className="text-xs text-slate-500">
                    Drop any resume file; system automatically arranges attributes into the Excel grid
                  </p>
                </div>
              </div>
              <button
                onClick={() => {
                  setIsParserModalOpen(false);
                  setParsedCandidate(null);
                }}
                className="text-slate-400 hover:text-slate-600 font-bold"
              >
                ✕
              </button>
            </div>

            {/* Drop Zone */}
            <div className="border-2 border-dashed border-[#3B2384]/40 hover:border-[#3B2384] bg-purple-50/20 hover:bg-purple-50/50 rounded-xl p-8 text-center transition cursor-pointer relative">
              <input
                type="file"
                accept=".pdf,.docx,.doc,.txt"
                onChange={handleFileUploadAndParse}
                className="absolute inset-0 opacity-0 cursor-pointer w-full h-full"
              />
              <Upload className="w-10 h-10 text-[#F57C00] mx-auto mb-2 animate-bounce" />
              <p className="text-xs font-bold text-slate-900">
                Click or drag & drop candidate resume here
              </p>
              <p className="text-[11px] text-slate-500 mt-1">
                Auto-extracts Name, Email, Phone, Skills, Experience, H-1B status, and Location
              </p>
            </div>

            {isParsing && (
              <div className="p-4 rounded-xl bg-blue-50 text-blue-900 text-xs flex items-center gap-2">
                <div className="w-4 h-4 border-2 border-blue-600 border-t-transparent rounded-full animate-spin" />
                <span>Scanning resume and extracting structured attributes...</span>
              </div>
            )}

            {/* Extracted Attributes Preview */}
            {parsedCandidate && !isParsing && (
              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 text-xs space-y-3">
                <div className="flex items-center justify-between text-emerald-800 font-bold border-b border-slate-200 pb-2">
                  <span className="flex items-center gap-1.5">
                    <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                    <span>Auto-Extracted Attributes Ready</span>
                  </span>
                  <span className="text-[11px] font-mono text-purple-700">
                    {parsedCandidate.resumeFileName}
                  </span>
                </div>

                <div className="grid grid-cols-2 gap-2 text-slate-700">
                  <div>
                    <span className="text-slate-400 block text-[10px] uppercase font-semibold">Candidate Name:</span>
                    <strong className="text-slate-900">{parsedCandidate.fullName}</strong>
                  </div>
                  <div>
                    <span className="text-slate-400 block text-[10px] uppercase font-semibold">Email:</span>
                    <strong className="text-slate-900 font-mono text-[11px]">{parsedCandidate.email}</strong>
                  </div>
                  <div>
                    <span className="text-slate-400 block text-[10px] uppercase font-semibold">Phone:</span>
                    <strong className="text-slate-900 font-mono text-[11px]">{parsedCandidate.phone}</strong>
                  </div>
                  <div>
                    <span className="text-slate-400 block text-[10px] uppercase font-semibold">Experience:</span>
                    <strong className="text-slate-900">{parsedCandidate.totalExperienceYears} Years</strong>
                  </div>
                  <div className="col-span-2">
                    <span className="text-slate-400 block text-[10px] uppercase font-semibold">Primary Skills:</span>
                    <div className="flex flex-wrap gap-1 mt-0.5">
                      {parsedCandidate.primarySkills.map((s: string) => (
                        <span key={s} className="px-1.5 py-0.5 rounded bg-purple-100 text-[#3B2384] text-[10px] font-bold">
                          {s}
                        </span>
                      ))}
                    </div>
                  </div>
                  <div>
                    <span className="text-slate-400 block text-[10px] uppercase font-semibold">H-1B Status:</span>
                    <span className="text-purple-700 font-semibold">{parsedCandidate.h1bStatus}</span>
                  </div>
                  <div>
                    <span className="text-slate-400 block text-[10px] uppercase font-semibold">Location:</span>
                    <span>{parsedCandidate.currentLocation}</span>
                  </div>
                </div>
              </div>
            )}

            <div className="flex items-center justify-end gap-3 pt-2">
              <button
                type="button"
                onClick={() => {
                  setIsParserModalOpen(false);
                  setParsedCandidate(null);
                }}
                className="px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-100 rounded-lg"
              >
                Cancel
              </button>

              <button
                type="button"
                disabled={!parsedCandidate || isParsing}
                onClick={handleConfirmParsedCandidate}
                className="px-5 py-2 text-xs font-bold text-white bg-[#F57C00] hover:bg-[#E65100] disabled:opacity-40 rounded-lg shadow-sm transition flex items-center gap-1.5"
              >
                <Check className="w-4 h-4" />
                <span>Arrange Data & Append to Excel Sheet</span>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
