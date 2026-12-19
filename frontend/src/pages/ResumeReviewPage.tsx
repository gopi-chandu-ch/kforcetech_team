import React, { useState, useEffect, useMemo } from 'react';
import { useAuth } from '../context/AuthContext';
import { Candidate, CandidateStatus, ApprovalHistoryRecord } from '../types';
import { api } from '../services/api';
import { StatusBadge, H1BBadge, StampingBadge } from '../components/common/Badge';
import { ResumeViewer } from '../components/resume/ResumeViewer';
import { ConfirmDialog } from '../components/common/ConfirmDialog';
import {
  CheckCircle2,
  XCircle,
  RefreshCw,
  Mail,
  Phone,
  MapPin,
  ExternalLink,
  History,
  ArrowLeft,
  FileCheck2,
} from 'lucide-react';

interface ResumeReviewPageProps {
  initialCandidateId?: string;
  onBack: () => void;
  onDecisionSuccess?: () => void;
}

export const ResumeReviewPage: React.FC<ResumeReviewPageProps> = ({
  initialCandidateId,
  onBack,
  onDecisionSuccess,
}) => {
  const { currentUser, liveRevision } = useAuth();
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [history, setHistory] = useState<ApprovalHistoryRecord[]>([]);
  const [selectedCandidateId, setSelectedCandidateId] = useState<string>(initialCandidateId || '');
  const [comments, setComments] = useState('');
  const [commentError, setCommentError] = useState('');
  const [isLoading, setIsLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Confirmation dialog state
  const [confirmDialog, setConfirmDialog] = useState<{
    isOpen: boolean;
    decision: CandidateStatus;
  }>({
    isOpen: false,
    decision: 'Approved',
  });

  useEffect(() => {
    const fetchData = async () => {
      if (!currentUser) return;
      setIsLoading(true);
      try {
        const [candList, histList] = await Promise.all([
          api.getCandidates(currentUser),
          api.getApprovalHistory(),
        ]);
        setCandidates(candList);
        setHistory(histList);

        // Pick selected candidate
        if (initialCandidateId) {
          setSelectedCandidateId(initialCandidateId);
        } else if (candList.length > 0) {
          const firstPending = candList.find((c) => c.approvalStatus === 'Pending Approval');
          setSelectedCandidateId(firstPending ? firstPending.id : candList[0].id);
        }
      } finally {
        setIsLoading(false);
      }
    };
    fetchData();
  }, [currentUser, initialCandidateId, liveRevision]);

  const activeCandidate = useMemo(() => {
    return candidates.find((c) => c.id === selectedCandidateId) || candidates[0] || null;
  }, [candidates, selectedCandidateId]);

  // Candidate's specific past approval history
  const candidateHistory = useMemo(() => {
    if (!activeCandidate) return [];
    return history.filter((h) => h.candidateId === activeCandidate.id);
  }, [history, activeCandidate]);

  // Initiate Decision (Trigger Confirmation Dialog)
  const handleInitiateDecision = (decision: CandidateStatus) => {
    setCommentError('');

    // Require comments when rejecting or requesting changes
    if ((decision === 'Rejected' || decision === 'Changes Requested') && !comments.trim()) {
      setCommentError(`Reviewer feedback comment is strictly required when choosing "${decision}".`);
      return;
    }

    setConfirmDialog({
      isOpen: true,
      decision,
    });
  };

  // Confirm and record decision via API
  const handleConfirmDecision = async () => {
    if (!activeCandidate || !currentUser) return;
    setIsSubmitting(true);
    try {
      const updated = await api.updateCandidateApprovalStatus(
        activeCandidate.id,
        confirmDialog.decision,
        currentUser,
        comments.trim() || `${confirmDialog.decision} by ${currentUser.name}`
      );

      // Update local candidate list
      setCandidates((prev) =>
        prev.map((c) => (c.id === updated.id ? updated : c))
      );

      // Refresh history
      const updatedHistory = await api.getApprovalHistory();
      setHistory(updatedHistory);

      setComments('');
      setConfirmDialog({ isOpen: false, decision: 'Approved' });
      if (onDecisionSuccess) onDecisionSuccess();
    } catch (error: unknown) {
      alert(error instanceof Error ? error.message : 'Failed to record decision');
    } finally {
      setIsSubmitting(false);
    }
  };

  if (isLoading || !activeCandidate) {
    return (
      <div className="p-12 text-center text-slate-500">
        Loading Resume Review Workspace...
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Top Bar with Candidate Selector & Back Button */}
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-2xs flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <button
            onClick={onBack}
            className="p-2 rounded-lg border border-slate-200 hover:bg-slate-100 text-slate-600 transition"
            title="Return to Dashboard"
          >
            <ArrowLeft className="w-4 h-4" />
          </button>
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-base font-bold text-slate-900">Dedicated Resume Review Workspace</h2>
              <span className="px-2 py-0.5 rounded text-[11px] font-semibold bg-purple-50 text-purple-700 border border-purple-200">
                {currentUser?.role === 'super_admin' ? 'Admin Mode' : 'Reviewer Mode'}
              </span>
            </div>
            <p className="text-xs text-slate-500">
              Candidate profile vetting, interactive PDF resume inspection & authorization panel
            </p>
          </div>
        </div>

        {/* Candidate Switcher Dropdown */}
        <div className="flex items-center gap-2">
          <span className="text-xs font-medium text-slate-500 hidden sm:inline">Select Candidate:</span>
          <select
            value={selectedCandidateId}
            onChange={(e) => {
              setSelectedCandidateId(e.target.value);
              setComments('');
              setCommentError('');
            }}
            className="text-xs py-2 px-3 rounded-lg border border-slate-300 bg-white font-medium text-slate-800 focus:outline-hidden focus:ring-1 focus:ring-blue-500"
          >
            {candidates.map((c) => (
              <option key={c.id} value={c.id}>
                {c.fullName} ({c.approvalStatus}) - {c.targetRole}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* 3-Panel Dedicated Workspace Layout */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-start">
        {/* PANEL 1 (LEFT): Candidate Information (3 Cols) */}
        <div className="xl:col-span-3 bg-white rounded-xl border border-slate-200 p-5 shadow-2xs space-y-5 text-xs">
          {/* Header */}
          <div className="border-b border-slate-100 pb-4">
            <div className="flex items-start justify-between">
              <div>
                <h3 className="text-base font-bold text-slate-900">{activeCandidate.fullName}</h3>
                <p className="text-xs font-semibold text-blue-700">{activeCandidate.designation}</p>
              </div>
              <StatusBadge status={activeCandidate.approvalStatus} size="sm" />
            </div>
            <div className="mt-2 text-slate-500 flex items-center gap-1">
              <span>Recruiter:</span>
              <strong className="text-slate-900">{activeCandidate.recruiterName}</strong>
            </div>
          </div>

          {/* Contact Information */}
          <div className="space-y-2">
            <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400 block">
              Contact & Location
            </span>
            <div className="space-y-1.5 text-slate-700">
              <div className="flex items-center gap-2">
                <MapPin className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                <span>{activeCandidate.currentLocation}</span>
              </div>
              <div className="flex items-center gap-2">
                <Mail className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                <span className="truncate">{activeCandidate.email}</span>
              </div>
              <div className="flex items-center gap-2">
                <Phone className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                <span>{activeCandidate.phone}</span>
              </div>
              <div className="flex items-center gap-2 pt-0.5">
                <ExternalLink className="w-3.5 h-3.5 text-blue-600 shrink-0" />
                <a
                  href={activeCandidate.linkedInUrl}
                  target="_blank"
                  rel="noreferrer"
                  className="text-blue-600 hover:underline truncate"
                >
                  LinkedIn Profile (Verified)
                </a>
              </div>
            </div>
          </div>

          {/* Professional Experience & Current Employer */}
          <div className="space-y-2 border-t border-slate-100 pt-3">
            <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400 block">
              Experience & Current Employer
            </span>
            <div className="space-y-1.5 text-slate-700">
              <div className="flex justify-between">
                <span className="text-slate-500">Total Experience:</span>
                <strong className="text-slate-900">{activeCandidate.totalExperienceYears} Years</strong>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">US IT Experience:</span>
                <strong className="text-slate-900">{activeCandidate.usItExperienceYears} Years</strong>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Current Employer:</span>
                <strong className="text-slate-900">{activeCandidate.currentEmployer}</strong>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Notice Period:</span>
                <span>{activeCandidate.noticePeriodDays} Days</span>
              </div>
            </div>
          </div>

          {/* Immigration, H1B & Stamping Foil Status */}
          <div className="space-y-2 border-t border-slate-100 pt-3">
            <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400 block">
              Immigration & Work Authorization
            </span>
            <div className="space-y-2">
              <H1BBadge status={activeCandidate.h1bStatus} size="sm" />
              <StampingBadge status={activeCandidate.stampingStatus} size="sm" />

              <div className="space-y-1 text-slate-700 pt-1">
                <div className="flex justify-between">
                  <span className="text-slate-500">H-1B Expiry:</span>
                  <span className="font-mono font-semibold text-slate-900">{activeCandidate.h1bValidityDate}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">I-94 Admitted:</span>
                  <span className="font-mono font-semibold text-slate-900">{activeCandidate.i94ValidityDate}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Stamping Foil:</span>
                  <span className="text-slate-900">{activeCandidate.stampingConsularPost || 'Consular Drop-box'}</span>
                </div>
              </div>
            </div>
          </div>

          {/* Primary Skills */}
          <div className="border-t border-slate-100 pt-3">
            <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400 block mb-1.5">
              Primary Technical Skills
            </span>
            <div className="flex flex-wrap gap-1">
              {activeCandidate.primarySkills.map((s) => (
                <span key={s} className="px-2 py-0.5 rounded bg-blue-50 text-blue-700 border border-blue-200 font-medium text-[11px]">
                  {s}
                </span>
              ))}
            </div>
          </div>

          {/* Client & Requisition */}
          <div className="border-t border-slate-100 pt-3 bg-slate-50 p-2.5 rounded-lg border">
            <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400 block mb-1">
              Target Requisition
            </span>
            <p className="font-bold text-slate-900">{activeCandidate.targetClient}</p>
            <p className="text-blue-700 font-medium">{activeCandidate.targetRole}</p>
            <p className="text-slate-500 font-mono text-[10px] mt-0.5">Req ID: {activeCandidate.requisitionId} • Rate: ${activeCandidate.expectedRateUsdPerHour}/hr</p>
          </div>
        </div>

        {/* PANEL 2 (CENTER): Dedicated PDF Resume Viewer (6 Cols) */}
        <div className="xl:col-span-6">
          <ResumeViewer candidate={activeCandidate} allowDownload={true} />
        </div>

        {/* PANEL 3 (RIGHT): Approval Action Panel & History (3 Cols) */}
        <div className="xl:col-span-3 space-y-4">
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs text-xs space-y-4">
            <div className="border-b border-slate-100 pb-3">
              <h3 className="text-sm font-bold text-slate-900 flex items-center gap-1.5">
                <FileCheck2 className="w-4 h-4 text-blue-600" />
                <span>Approval Decision Panel</span>
              </h3>
              <p className="text-[11px] text-slate-500 mt-0.5">
                Reviewer: <strong>{currentUser?.name}</strong> ({currentUser?.role === 'super_admin' ? 'Admin' : 'Reviewer'})
              </p>
            </div>

            {/* Decision Action Buttons */}
            <div className="space-y-2">
              <button
                type="button"
                onClick={() => handleInitiateDecision('Approved')}
                className="w-full py-2.5 px-3 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-xs transition flex items-center justify-center gap-2 shadow-xs cursor-pointer"
              >
                <CheckCircle2 className="w-4 h-4" />
                <span>Approve Candidate</span>
              </button>

              <button
                type="button"
                onClick={() => handleInitiateDecision('Changes Requested')}
                className="w-full py-2.5 px-3 rounded-lg bg-purple-600 hover:bg-purple-700 text-white font-semibold text-xs transition flex items-center justify-center gap-2 shadow-xs cursor-pointer"
              >
                <RefreshCw className="w-4 h-4" />
                <span>Request Changes</span>
              </button>

              <button
                type="button"
                onClick={() => handleInitiateDecision('Rejected')}
                className="w-full py-2.5 px-3 rounded-lg bg-rose-600 hover:bg-rose-700 text-white font-semibold text-xs transition flex items-center justify-center gap-2 shadow-xs cursor-pointer"
              >
                <XCircle className="w-4 h-4" />
                <span>Reject Candidate</span>
              </button>
            </div>

            {/* Reviewer Comments Textarea */}
            <div className="space-y-1.5 pt-2">
              <div className="flex items-center justify-between">
                <label className="font-semibold text-slate-700">
                  Reviewer Notes / Feedback <span className="text-rose-500 font-bold">*</span>
                </label>
                <span className="text-[10px] text-slate-400">Required for Reject/Changes</span>
              </div>
              <textarea
                value={comments}
                onChange={(e) => {
                  setComments(e.target.value);
                  setCommentError('');
                }}
                rows={4}
                placeholder="Enter technical vetting notes, client requirement alignment, or required resume formatting revisions..."
                className={`w-full p-2.5 text-xs rounded-lg border bg-slate-50 focus:bg-white focus:outline-hidden focus:ring-1 text-slate-900 ${
                  commentError ? 'border-rose-300 focus:ring-rose-500' : 'border-slate-300 focus:ring-blue-500'
                }`}
              />
              {commentError && (
                <p className="text-[11px] text-rose-600 font-medium">{commentError}</p>
              )}
            </div>
          </div>

          {/* Approval History Timeline */}
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs text-xs">
            <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-3 flex items-center gap-1.5">
              <History className="w-3.5 h-3.5 text-blue-600" />
              <span>Candidate Approval History</span>
            </h4>

            {candidateHistory.length === 0 ? (
              <p className="text-slate-400 italic text-[11px]">
                No recorded decisions yet for this candidate. Currently awaiting initial review.
              </p>
            ) : (
              <div className="space-y-3">
                {candidateHistory.map((item) => (
                  <div key={item.id} className="p-2.5 rounded-lg border border-slate-100 bg-slate-50/70 space-y-1">
                    <div className="flex items-center justify-between">
                      <StatusBadge status={item.decision} size="sm" />
                      <span className="text-[10px] text-slate-400 font-mono">{item.timestamp}</span>
                    </div>
                    <p className="text-slate-700 italic">"{item.comments}"</p>
                    <p className="text-[10px] text-slate-500 font-medium">
                      By {item.decisionBy} ({item.reviewerRole})
                    </p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Confirmation Dialog before recording approval decision */}
      <ConfirmDialog
        isOpen={confirmDialog.isOpen}
        decision={confirmDialog.decision}
        candidateName={activeCandidate.fullName}
        comments={comments}
        isLoading={isSubmitting}
        onConfirm={handleConfirmDecision}
        onCancel={() => setConfirmDialog({ isOpen: false, decision: 'Approved' })}
      />
    </div>
  );
};
