import React from 'react';
import { Candidate } from '../../types';
import { Modal } from './Modal';
import { StatusBadge, H1BBadge, StampingBadge } from './Badge';
import { ResumeViewer } from '../resume/ResumeViewer';
import {
  Building,
  MapPin,
  Mail,
  Phone,
  Globe,
  DollarSign,
  Calendar,
  FileText,
  UserCheck,
  ExternalLink,
  ShieldCheck,
  Briefcase
} from 'lucide-react';

interface CandidateDetailModalProps {
  candidate: Candidate | null;
  isOpen: boolean;
  onClose: () => void;
  onOpenReview?: (candidateId: string) => void;
  canReview?: boolean;
}

export const CandidateDetailModal: React.FC<CandidateDetailModalProps> = ({
  candidate,
  isOpen,
  onClose,
  onOpenReview,
  canReview = false,
}) => {
  const [activeTab, setActiveTab] = React.useState<'overview' | 'resume'>('overview');

  if (!candidate) return null;

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={candidate.fullName}
      subtitle={`${candidate.designation} • Submitted by ${candidate.recruiterName} (${candidate.submissionDate})`}
      maxWidth="4xl"
    >
      {/* Navigation tabs between Overview and Embedded Resume */}
      <div className="flex items-center justify-between border-b border-slate-200 pb-3 mb-5">
        <div className="flex items-center gap-2">
          <button
            onClick={() => setActiveTab('overview')}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition ${
              activeTab === 'overview'
                ? 'bg-blue-600 text-white'
                : 'text-slate-600 hover:bg-slate-100'
            }`}
          >
            Candidate Profile & Sourcing Details
          </button>
          <button
            onClick={() => setActiveTab('resume')}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition flex items-center gap-1.5 ${
              activeTab === 'resume'
                ? 'bg-blue-600 text-white'
                : 'text-slate-600 hover:bg-slate-100'
            }`}
          >
            <FileText className="w-3.5 h-3.5" />
            <span>Resume Viewer ({candidate.resumeVersion})</span>
          </button>
        </div>

        <div className="flex items-center gap-2">
          <StatusBadge status={candidate.approvalStatus} />
          {canReview && onOpenReview && (
            <button
              onClick={() => {
                onClose();
                onOpenReview(candidate.id);
              }}
              className="px-3 py-1.5 rounded-lg bg-blue-50 text-blue-700 hover:bg-blue-100 border border-blue-200 text-xs font-semibold transition flex items-center gap-1"
            >
              <span>Open in Review Workspace</span>
              <ExternalLink className="w-3 h-3" />
            </button>
          )}
        </div>
      </div>

      {activeTab === 'overview' ? (
        <div className="space-y-6 text-left">
          {/* Top Quick Status Strip */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 bg-slate-50 p-3.5 rounded-xl border border-slate-200/80 text-xs">
            <div>
              <span className="text-slate-400 block text-[10px] uppercase font-semibold">Total Experience</span>
              <strong className="text-slate-900 font-bold text-sm">{candidate.totalExperienceYears} Years</strong>
              <span className="text-slate-500 block text-[11px]">({candidate.usItExperienceYears} yrs US IT)</span>
            </div>
            <div>
              <span className="text-slate-400 block text-[10px] uppercase font-semibold">Target Client / Role</span>
              <strong className="text-slate-900 font-semibold truncate block">{candidate.targetClient}</strong>
              <span className="text-blue-600 block text-[11px] font-mono">{candidate.requisitionId}</span>
            </div>
            <div>
              <span className="text-slate-400 block text-[10px] uppercase font-semibold">Expected Bill Rate</span>
              <strong className="text-emerald-700 font-bold text-sm">${candidate.expectedRateUsdPerHour}/hr W2</strong>
              <span className="text-slate-500 block text-[11px]">{candidate.noticePeriodDays} Days Notice</span>
            </div>
            <div>
              <span className="text-slate-400 block text-[10px] uppercase font-semibold">Work Auth & Stamping</span>
              <div className="mt-1 flex flex-col gap-1">
                <H1BBadge status={candidate.h1bStatus} size="sm" />
                <StampingBadge status={candidate.stampingStatus} size="sm" />
              </div>
            </div>
          </div>

          {/* Section 1: Contact & Location */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="p-4 rounded-xl border border-slate-200 bg-white">
              <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-3 flex items-center gap-1.5">
                <MapPin className="w-3.5 h-3.5 text-blue-600" />
                <span>Contact & India Location</span>
              </h4>
              <div className="space-y-2 text-xs">
                <div className="flex items-center justify-between">
                  <span className="text-slate-500">India IT Hub:</span>
                  <span className="font-semibold text-slate-900">{candidate.currentLocation}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-slate-500">Email Address:</span>
                  <span className="font-mono text-slate-900">{candidate.email}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-slate-500">Mobile Phone:</span>
                  <span className="font-mono text-slate-900">{candidate.phone}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-slate-500">LinkedIn Profile:</span>
                  <a
                    href={candidate.linkedInUrl}
                    target="_blank"
                    rel="noreferrer"
                    className="text-blue-600 hover:underline flex items-center gap-1 truncate max-w-[200px]"
                  >
                    <span>{candidate.linkedInUrl}</span>
                    <ExternalLink className="w-3 h-3 shrink-0" />
                  </a>
                </div>
              </div>
            </div>

            {/* Section 2: Immigration & Visa Details */}
            <div className="p-4 rounded-xl border border-slate-200 bg-white">
              <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-3 flex items-center gap-1.5">
                <ShieldCheck className="w-3.5 h-3.5 text-blue-600" />
                <span>Immigration & US Deployability</span>
              </h4>
              <div className="space-y-2 text-xs">
                <div className="flex items-center justify-between">
                  <span className="text-slate-500">Visa Class:</span>
                  <span className="font-semibold text-slate-900">{candidate.workAuthType}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-slate-500">H-1B Petition Expiry:</span>
                  <span className="font-mono font-semibold text-slate-900">{candidate.h1bValidityDate}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-slate-500">Stamping Foil:</span>
                  <span className="text-slate-900 font-medium">{candidate.stampingConsularPost || 'Consular Validated'}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-slate-500">I-94 Expiry:</span>
                  <span className="font-mono font-semibold text-slate-900">{candidate.i94ValidityDate}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-slate-500">Open to US Relocate:</span>
                  <span className="text-emerald-700 font-semibold">Yes (Ready for Onshore Travel)</span>
                </div>
              </div>
            </div>
          </div>

          {/* Section 3: Technical Skills Matrix */}
          <div className="p-4 rounded-xl border border-slate-200 bg-white">
            <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">
              Primary & Secondary Skills
            </h4>
            <div className="flex flex-wrap gap-1.5">
              {candidate.primarySkills.map((skill) => (
                <span
                  key={skill}
                  className="px-2.5 py-1 rounded-md text-xs font-semibold bg-blue-50 text-blue-700 border border-blue-200"
                >
                  {skill}
                </span>
              ))}
              {candidate.secondarySkills.map((skill) => (
                <span
                  key={skill}
                  className="px-2 py-1 rounded-md text-xs font-medium bg-slate-100 text-slate-700 border border-slate-200"
                >
                  {skill}
                </span>
              ))}
            </div>
          </div>

          {/* Section 4: Recruiter Comments & Feedback */}
          <div className="p-4 rounded-xl border border-slate-200 bg-slate-50/70 text-xs">
            <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-1.5">
              Recruiter Submission Notes ({candidate.recruiterName})
            </h4>
            <p className="text-slate-700 italic">
              "{candidate.recruiterComments || 'Screening passed. Resume vetted for client requirements.'}"
            </p>

            {candidate.reviewerComments && (
              <div className="mt-3 pt-3 border-t border-slate-200">
                <span className="text-[10px] font-bold uppercase tracking-wider text-purple-700 block mb-0.5">
                  Management Decision Note ({candidate.reviewedBy || 'Reviewer'} • {candidate.reviewDate})
                </span>
                <p className="text-purple-950 font-medium">"{candidate.reviewerComments}"</p>
              </div>
            )}
          </div>
        </div>
      ) : (
        /* Resume Viewer Tab */
        <div className="h-[600px]">
          <ResumeViewer candidate={candidate} allowDownload={true} />
        </div>
      )}
    </Modal>
  );
};
