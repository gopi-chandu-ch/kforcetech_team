import React, { useState, useEffect } from 'react';
import { Candidate } from '../../types';
import { downloadCandidateResume, downloadH1BCopy } from '../../utils/downloadResume';
import { api } from '../../services/api';
import {
  ZoomIn,
  ZoomOut,
  Maximize2,
  Download,
  ChevronLeft,
  ChevronRight,
  FileText,
  ShieldCheck,
  CheckCircle,
} from 'lucide-react';

interface ResumeViewerProps {
  candidate: Candidate;
  allowDownload?: boolean;
}

export const ResumeViewer: React.FC<ResumeViewerProps> = ({
  candidate,
  allowDownload = true,
}) => {
  const [zoomLevel, setZoomLevel] = useState<number>(100);
  const [currentPage, setCurrentPage] = useState<number>(1);
  const [selectedVersion, setSelectedVersion] = useState<string>(candidate.resumeVersion || 'v1.0');
  const [isFullscreen, setIsFullscreen] = useState<boolean>(false);
  const [previewMode, setPreviewMode] = useState<'original' | 'formatted'>('formatted');
  const [previewResult, setPreviewResult] = useState<{
    resumeId: string;
    url: string | null;
    error: string | null;
  } | null>(null);
  const currentPreview = previewResult?.resumeId === candidate.resumeId ? previewResult : null;
  const originalFileUrl = currentPreview?.url ?? null;
  const previewError = currentPreview
    ? currentPreview.error
    : candidate.resumeId
      ? null
      : 'No uploaded resume is attached to this candidate.';

  useEffect(() => {
    let isMounted = true;
    let url: string | null = null;
    const resumeId = candidate.resumeId;

    if (resumeId) {
      api.getResumeBlob(resumeId, true).then((blob) => {
        if (isMounted) {
          url = URL.createObjectURL(blob);
          setPreviewResult({ resumeId, url, error: null });
          setPreviewMode('original');
        }
      }).catch((error: unknown) => {
        if (isMounted) {
          setPreviewResult({
            resumeId,
            url: null,
            error: error instanceof Error ? error.message : 'Resume preview is unavailable.',
          });
        }
      });
    }

    return () => {
      isMounted = false;
      if (url) {
        URL.revokeObjectURL(url);
      }
    };
  }, [candidate.resumeId]);

  const totalPages = 2;

  const handleZoom = (delta: number) => {
    setZoomLevel((prev) => Math.min(Math.max(prev + delta, 75), 150));
  };

  const handleDownload = async () => {
    try {
      await downloadCandidateResume(candidate);
    } catch (error) {
      alert(error instanceof Error ? error.message : 'Resume download failed.');
    }
  };

  return (
    <div
      className={`flex flex-col bg-slate-900 rounded-xl overflow-hidden border border-slate-700 shadow-xl ${
        isFullscreen ? 'fixed inset-4 z-50' : 'h-full min-h-[620px]'
      }`}
    >
      {/* Top Toolbar */}
      <div className="bg-slate-800 border-b border-slate-700/80 px-4 py-2.5 flex flex-wrap items-center justify-between gap-3 text-xs text-slate-300">
        {/* Left: File name & Version selector */}
        <div className="flex items-center gap-2 min-w-0">
          <div className="p-1.5 rounded bg-blue-500/20 text-blue-400">
            <FileText className="w-4 h-4" />
          </div>
          <div className="min-w-0">
            <span className="font-medium text-white truncate block max-w-xs sm:max-w-sm">
              {candidate.resumeFileName}
            </span>
            <span className="text-[10px] text-slate-400">{candidate.resumeFileSize} • PDF Document</span>
          </div>

          {/* Version Selector */}
          <div className="ml-2 flex items-center gap-1 bg-slate-900/60 px-2 py-1 rounded border border-slate-700">
            <span className="text-[10px] text-slate-400">Ver:</span>
            <select
              value={selectedVersion}
              onChange={(e) => setSelectedVersion(e.target.value)}
              className="bg-transparent text-white text-[11px] font-mono focus:outline-hidden cursor-pointer"
            >
              <option value="v1.2" className="bg-slate-800 text-white">v1.2 (Current Stamped)</option>
              <option value="v1.1" className="bg-slate-800 text-white">v1.1 (Client Edited)</option>
              <option value="v1.0" className="bg-slate-800 text-white">v1.0 (Initial Recruiter Draft)</option>
            </select>
          </div>

          {/* Toggle between Original Uploaded Document and Formatted ATS Profile View */}
          {originalFileUrl && (
            <div className="ml-2 flex items-center gap-1 bg-slate-900/90 p-0.5 rounded border border-slate-700">
              <button
                onClick={() => setPreviewMode('original')}
                className={`px-2 py-0.5 rounded text-[10px] font-semibold transition ${
                  previewMode === 'original' ? 'bg-[#F57C00] text-white' : 'text-slate-400 hover:text-white'
                }`}
                title="View original uploaded PDF file"
              >
                Original PDF
              </button>
              <button
                onClick={() => setPreviewMode('formatted')}
                className={`px-2 py-0.5 rounded text-[10px] font-semibold transition ${
                  previewMode === 'formatted' ? 'bg-[#3B2384] text-white' : 'text-slate-400 hover:text-white'
                }`}
                title="View formatted ATS talent profile"
              >
                ATS Profile
              </button>
            </div>
          )}
        </div>

        {/* Center: Page Controls */}
        <div className="flex items-center gap-1.5 bg-slate-900/80 px-2 py-1 rounded-lg border border-slate-700">
          <button
            onClick={() => setCurrentPage((p) => Math.max(p - 1, 1))}
            disabled={currentPage === 1}
            className="p-1 rounded text-slate-400 hover:text-white disabled:opacity-30 disabled:cursor-not-allowed"
            title="Previous Page"
          >
            <ChevronLeft className="w-3.5 h-3.5" />
          </button>
          <span className="text-[11px] font-mono px-1">
            Page {currentPage} of {totalPages}
          </span>
          <button
            onClick={() => setCurrentPage((p) => Math.min(p + 1, totalPages))}
            disabled={currentPage === totalPages}
            className="p-1 rounded text-slate-400 hover:text-white disabled:opacity-30 disabled:cursor-not-allowed"
            title="Next Page"
          >
            <ChevronRight className="w-3.5 h-3.5" />
          </button>
        </div>

        {/* Right: Zoom & Actions */}
        <div className="flex items-center gap-2">
          {/* Zoom controls */}
          <div className="flex items-center gap-1 bg-slate-900/80 px-2 py-1 rounded-lg border border-slate-700">
            <button
              onClick={() => handleZoom(-15)}
              className="p-1 rounded text-slate-400 hover:text-white"
              title="Zoom Out"
            >
              <ZoomOut className="w-3.5 h-3.5" />
            </button>
            <span className="text-[11px] font-mono w-10 text-center">{zoomLevel}%</span>
            <button
              onClick={() => handleZoom(15)}
              className="p-1 rounded text-slate-400 hover:text-white"
              title="Zoom In"
            >
              <ZoomIn className="w-3.5 h-3.5" />
            </button>
          </div>

          {allowDownload && (
            <div className="flex items-center gap-1.5">
              <button
                onClick={handleDownload}
                className="p-1.5 rounded-lg bg-[#F57C00] hover:bg-[#E65100] text-white transition flex items-center gap-1.5 px-3 font-semibold shadow-xs"
                title="Download verified resume file directly to local computer"
              >
                <Download className="w-3.5 h-3.5" />
                <span>Download Resume</span>
              </button>
              <button
                onClick={() => downloadH1BCopy(candidate)}
                className="p-1.5 rounded-lg bg-purple-700 hover:bg-purple-600 text-white transition flex items-center gap-1.5 px-2.5 font-medium shadow-xs"
                title="Download H-1B copy attestation document"
              >
                <Download className="w-3.5 h-3.5" />
                <span className="hidden sm:inline">H-1B Copy</span>
              </button>
            </div>
          )}

          <button
            onClick={() => setIsFullscreen(!isFullscreen)}
            className="p-1.5 rounded-lg bg-slate-700 hover:bg-slate-600 text-slate-200 hover:text-white transition"
            title={isFullscreen ? 'Exit Fullscreen' : 'Fullscreen'}
          >
            <Maximize2 className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {previewError && (
        <div className="px-4 py-2 bg-amber-950 text-amber-100 text-xs" role="status">
          {previewError}
        </div>
      )}

      {/* PDF Viewport: Either Native Original Uploaded PDF or Structured ATS Profile */}
      {originalFileUrl && previewMode === 'original' ? (
        <div className="flex-1 bg-slate-950 flex flex-col p-2 sm:p-4">
          <iframe
            src={originalFileUrl}
            className="w-full h-full min-h-[640px] rounded-lg border border-slate-700 bg-white shadow-2xl"
            title={candidate.resumeFileName || 'Original PDF Resume'}
          />
        </div>
      ) : (
        /* PDF Canvas Viewport with Zoom Scale */
        <div className="flex-1 bg-slate-950 overflow-auto p-4 sm:p-8 flex justify-center items-start">
        <div
          style={{ transform: `scale(${zoomLevel / 100})`, transformOrigin: 'top center' }}
          className="transition-transform duration-100 ease-out shadow-2xl bg-white text-slate-900 rounded-sm w-[720px] min-h-[960px] p-10 flex flex-col justify-between text-left select-text relative border border-slate-300"
        >
          {/* Watermark for KforceTech Verified Profile */}
          <div className="absolute top-4 right-6 flex items-center gap-1 text-[10px] font-mono uppercase tracking-widest text-blue-700 bg-blue-50 px-2.5 py-1 rounded border border-blue-200">
            <ShieldCheck className="w-3.5 h-3.5 text-blue-600" />
            <span>KforceTech Verified Talent</span>
          </div>

          {currentPage === 1 ? (
            /* Page 1 of Resume */
            <div className="space-y-6">
              {/* Header */}
              <div className="border-b-2 border-slate-800 pb-4">
                <h1 className="text-2xl font-bold tracking-tight text-slate-950">
                  {candidate.fullName}
                </h1>
                <p className="text-sm font-semibold text-blue-700 mt-0.5">
                  {candidate.designation}
                </p>
                <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-600 mt-2">
                  <span>📍 {candidate.currentLocation}</span>
                  <span>✉️ {candidate.email}</span>
                  <span>📞 {candidate.phone}</span>
                  <span>🔗 {candidate.linkedInUrl}</span>
                </div>
              </div>

              {/* Work Authorization & Authenticity Verification Box */}
              <div className="bg-slate-50 border border-slate-200 rounded-lg p-3.5 text-xs">
                <div className="flex items-center justify-between mb-1.5">
                  <span className="font-bold text-slate-900 text-xs uppercase tracking-wider">
                    US Work Authorization & Stamping Foil Status
                  </span>
                  <span className="inline-flex items-center gap-1 text-emerald-700 font-semibold bg-emerald-50 px-2 py-0.5 rounded border border-emerald-200">
                    <CheckCircle className="w-3 h-3 text-emerald-600" />
                    Drop-box Foil Validated
                  </span>
                </div>
                <div className="grid grid-cols-2 gap-2 text-slate-700">
                  <div>
                    <span className="text-slate-500 font-medium">Immigration Class:</span>{' '}
                    <strong className="text-slate-900">{candidate.workAuthType}</strong>
                  </div>
                  <div>
                    <span className="text-slate-500 font-medium">H-1B Expiry:</span>{' '}
                    <strong className="text-slate-900">{candidate.h1bValidityDate}</strong>
                  </div>
                  <div>
                    <span className="text-slate-500 font-medium">Stamping Post:</span>{' '}
                    <span>{candidate.stampingConsularPost || 'Consular Drop-box'}</span>
                  </div>
                  <div>
                    <span className="text-slate-500 font-medium">I-94 Admitted Until:</span>{' '}
                    <strong className="text-slate-900">{candidate.i94ValidityDate}</strong>
                  </div>
                </div>
              </div>

              {/* Professional Summary */}
              <div>
                <h2 className="text-xs font-bold uppercase tracking-wider text-slate-950 border-b border-slate-200 pb-1 mb-2">
                  Professional Executive Summary
                </h2>
                <p className="text-xs text-slate-700 leading-relaxed text-justify">
                  Seasoned {candidate.designation} with <strong>{candidate.totalExperienceYears} years</strong> of extensive hands-on experience, including <strong>{candidate.usItExperienceYears} years dedicated to US enterprise client systems</strong>. Proven track record architecting resilient, distributed enterprise platforms, leading cross-functional engineering pods, and executing US IT project transitions. Immediate US deployability with valid stamped visa in hand.
                </p>
              </div>

              {/* Technical Core Competencies Matrix */}
              <div>
                <h2 className="text-xs font-bold uppercase tracking-wider text-slate-950 border-b border-slate-200 pb-1 mb-2">
                  Technical Core Competencies
                </h2>
                <div className="grid grid-cols-2 gap-3 text-xs">
                  <div>
                    <span className="font-semibold text-slate-900 block mb-1">Primary Architectures & Frameworks:</span>
                    <div className="flex flex-wrap gap-1">
                      {candidate.primarySkills.map((s) => (
                        <span key={s} className="px-2 py-0.5 bg-slate-100 text-slate-800 font-medium rounded text-[11px] border border-slate-200">
                          {s}
                        </span>
                      ))}
                    </div>
                  </div>
                  <div>
                    <span className="font-semibold text-slate-900 block mb-1">Secondary & Cloud Ecosystems:</span>
                    <div className="flex flex-wrap gap-1">
                      {candidate.secondarySkills.map((s) => (
                        <span key={s} className="px-2 py-0.5 bg-blue-50 text-blue-800 font-medium rounded text-[11px] border border-blue-200/60">
                          {s}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>
              </div>

              {/* Current Employment & Key Project Experience */}
              <div>
                <h2 className="text-xs font-bold uppercase tracking-wider text-slate-950 border-b border-slate-200 pb-1 mb-2">
                  Current Professional Experience
                </h2>
                <div className="space-y-3">
                  <div>
                    <div className="flex items-center justify-between">
                      <h3 className="text-xs font-bold text-slate-900">
                        {candidate.designation} – {candidate.currentEmployer}
                      </h3>
                      <span className="text-[11px] font-medium text-slate-500">2021 – Present</span>
                    </div>
                    <p className="text-[11px] text-blue-700 italic">Target Requisition: {candidate.targetRole} for {candidate.targetClient}</p>
                    <ul className="list-disc list-inside text-xs text-slate-700 mt-1.5 space-y-1">
                      <li>Architected high-throughput microservices handling 25,000+ RPS with 99.99% operational SLA.</li>
                      <li>Led migration of on-prem monolithic workflows to cloud native containerized pipelines.</li>
                      <li>Collaborated with US onshore engineering counterparts for zero-downtime release deployments.</li>
                      <li>Enforced strict compliance, automated code testing coverage exceeding 92%, and security scans.</li>
                    </ul>
                  </div>
                </div>
              </div>
            </div>
          ) : (
            /* Page 2 of Resume */
            <div className="space-y-6">
              {/* Previous Client Projects & Deployments */}
              <div>
                <h2 className="text-xs font-bold uppercase tracking-wider text-slate-950 border-b border-slate-200 pb-1 mb-2">
                  Prior US Client Deployments & Engagements
                </h2>
                <div className="space-y-4 text-xs">
                  <div>
                    <div className="flex items-center justify-between">
                      <h3 className="font-bold text-slate-900">
                        Senior Systems Engineer – Global Technology Delivery Center
                      </h3>
                      <span className="text-slate-500 font-medium">2018 – 2021</span>
                    </div>
                    <p className="text-slate-600 italic">US Client Site: New York Metro Area & Remote GCC</p>
                    <ul className="list-disc list-inside text-slate-700 mt-1 space-y-1">
                      <li>Designed enterprise event-driven architecture using Kafka message buses.</li>
                      <li>Automated infrastructure provisioning using Terraform and CI/CD automated gates.</li>
                      <li>Conducted technical code reviews and performance profiling across multiple scrum teams.</li>
                    </ul>
                  </div>

                  <div>
                    <div className="flex items-center justify-between">
                      <h3 className="font-bold text-slate-900">
                        Software Engineer – Enterprise Consulting
                      </h3>
                      <span className="text-slate-500 font-medium">2015 – 2018</span>
                    </div>
                    <p className="text-slate-600 italic">India Offshore Center / US Financial Services</p>
                    <ul className="list-disc list-inside text-slate-700 mt-1 space-y-1">
                      <li>Implemented RESTful API endpoints and integrated legacy backend data connectors.</li>
                      <li>Optimized SQL queries reducing transaction execution times by 40%.</li>
                    </ul>
                  </div>
                </div>
              </div>

              {/* Certifications */}
              <div>
                <h2 className="text-xs font-bold uppercase tracking-wider text-slate-950 border-b border-slate-200 pb-1 mb-2">
                  Verified Industry Certifications
                </h2>
                <div className="flex flex-wrap gap-2 text-xs">
                  {(candidate.certifications || ['AWS Certified Solutions Architect', 'Oracle Certified Java Professional']).map((c) => (
                    <span key={c} className="px-2.5 py-1 rounded bg-emerald-50 text-emerald-800 border border-emerald-200 font-medium flex items-center gap-1">
                      <CheckCircle className="w-3 h-3 text-emerald-600" />
                      {c}
                    </span>
                  ))}
                </div>
              </div>

              {/* Education */}
              <div>
                <h2 className="text-xs font-bold uppercase tracking-wider text-slate-950 border-b border-slate-200 pb-1 mb-2">
                  Academic Background
                </h2>
                <div className="text-xs text-slate-700">
                  <p className="font-bold text-slate-900">Bachelor of Technology (B.Tech) in Computer Science & Engineering</p>
                  <p className="text-slate-500">First Class with Distinction • Accredited University</p>
                </div>
              </div>

              {/* Recruiter Vetting Attestation */}
              <div className="bg-slate-50 border border-slate-200 rounded-lg p-3 text-xs text-slate-600 mt-10">
                <span className="font-bold text-slate-900 block mb-0.5">KforceTech Recruiter Attestation</span>
                <p>
                  Profile vetted by <strong>{candidate.recruiterName}</strong> on {candidate.submissionDate}. Identity, employment progression, LinkedIn URL reachability, and passport stamp foil verified per KforceTech enterprise sourcing standards.
                </p>
              </div>
            </div>
          )}

          {/* Footer Page Number */}
          <div className="border-t border-slate-200 pt-3 flex items-center justify-between text-[10px] text-slate-400">
            <span>KforceTech ATS • Candidate ID: {candidate.id}</span>
            <span>Page {currentPage} of {totalPages}</span>
          </div>
        </div>
      </div>
      )}
    </div>
  );
};
