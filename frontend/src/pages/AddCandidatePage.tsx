import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { api } from '../services/api';
import { Candidate, H1BStatus, StampingStatus } from '../types';
import {
  User,
  Briefcase,
  Code2,
  ShieldCheck,
  Building,
  UploadCloud,
  MessageSquare,
  CheckCircle2,
  ArrowLeft,
  Save,
  FileText,
  X,
  AlertCircle,
  Sparkles
} from 'lucide-react';

interface AddCandidatePageProps {
  onBack: () => void;
  onSuccess: (candidateId: string) => void;
}

export const AddCandidatePage: React.FC<AddCandidatePageProps> = ({
  onBack,
  onSuccess,
}) => {
  const { currentUser } = useAuth();

  // Form State
  const [formData, setFormData] = useState({
    // 1. Personal Details
    fullName: '',
    email: '',
    phone: '',
    currentLocation: 'Hyderabad, Telangana',

    // 2. Professional Details
    designation: '',
    currentEmployer: '',
    totalExperienceYears: '',
    usItExperienceYears: '',
    noticePeriodDays: '30',

    // 3. Technical Skills
    primarySkillsInput: '',
    secondarySkillsInput: '',
    certificationsInput: '',

    // 4. Immigration & Work Authorization
    workAuthType: 'H-1B Visa',
    h1bStatus: 'H-1B Active & Stamped' as H1BStatus,
    stampingStatus: 'Valid Stamp Foil' as StampingStatus,
    h1bValidityDate: '2027-12-31',
    stampingConsularPost: 'Hyderabad Consulate',
    i94ValidityDate: '2028-01-10',
    openToRelocate: true,
    linkedInUrl: '',

    // 5. Client & Job Requirement
    targetClient: 'JPMorgan Chase & Co.',
    requisitionId: 'REQ-JPMC-9021',
    targetRole: 'Sr. Backend Java Architect',
    expectedRateUsdPerHour: '75',

    // 6. Resume Upload
    resumeFile: null as File | null,
    resumeFileName: '',
    resumeFileSize: '',
    uploadProgress: 0,
    isUploading: false,

    // 7. Recruiter Comments
    recruiterComments: '',
  });

  const [validationErrors, setValidationErrors] = useState<Record<string, string>>({});
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submittedCandidate, setSubmittedCandidate] = useState<Candidate | null>(null);
  const [submittedAsDraft, setSubmittedAsDraft] = useState(false);

  // Quick fill sample for fast testing
  const handlePrefillSample = () => {
    setFormData({
      fullName: 'Praneeth Reddy Konduru',
      email: 'praneeth.konduru@gmail.com',
      phone: '+91 98491 55667',
      currentLocation: 'Hyderabad, Telangana',
      designation: 'Senior Cloud Data & Snowflake Architect',
      currentEmployer: 'Virtusa Consulting Services',
      totalExperienceYears: '9.5',
      usItExperienceYears: '5.0',
      noticePeriodDays: '15',
      primarySkillsInput: 'Snowflake, Python, AWS Glue, PySpark, dbt',
      secondarySkillsInput: 'Airflow, Redshift, Kafka, Terraform',
      certificationsInput: 'Snowflake SnowPro Core, AWS Certified Solutions Architect',
      workAuthType: 'H-1B Visa',
      h1bStatus: 'H-1B Active & Stamped',
      stampingStatus: 'Valid Stamp Foil',
      h1bValidityDate: '2028-03-31',
      stampingConsularPost: 'Chennai Consular (Stamped Nov 2025)',
      i94ValidityDate: '2028-04-10',
      openToRelocate: true,
      linkedInUrl: 'https://linkedin.com/in/praneeth-konduru-cloud',
      targetClient: 'Capital One Financial',
      requisitionId: 'REQ-CAP-8812',
      targetRole: 'Lead Snowflake Data Platform Engineer',
      expectedRateUsdPerHour: '82',
      resumeFile: new File(['mock content'], 'Praneeth_Reddy_Snowflake_Architect_H1B.pdf', { type: 'application/pdf' }),
      resumeFileName: 'Praneeth_Reddy_Snowflake_Architect_H1B.pdf',
      resumeFileSize: '315 KB',
      uploadProgress: 100,
      isUploading: false,
      recruiterComments: 'Valid drop-box stamping in hand. 9+ years experience with 5 years US IT banking client delivery. Candidate ready for immediate onboarding.',
    });
    setValidationErrors({});
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      setFormData((prev) => ({
        ...prev,
        resumeFile: file,
        resumeFileName: file.name,
        resumeFileSize: `${Math.round(file.size / 1024)} KB`,
        isUploading: true,
        uploadProgress: 35,
      }));

      try {
        const parsed = await api.extractResumeFile(file);
        const sizeKb = Math.round(file.size / 1024) || 280;
        const textValue = (value: unknown) => typeof value === 'string' ? value : '';
        const numberValue = (value: unknown) => typeof value === 'number' && Number.isFinite(value) ? String(value) : '';
        const listValue = (value: unknown) => Array.isArray(value)
          ? value.filter((item): item is string => typeof item === 'string')
          : [];

        setFormData((prev) => ({
          ...prev,
          fullName: prev.fullName || textValue(parsed.fullName),
          email: prev.email || textValue(parsed.email),
          phone: prev.phone || textValue(parsed.phone),
          currentLocation: prev.currentLocation || textValue(parsed.currentLocation),
          designation: prev.designation || textValue(parsed.designation),
          currentEmployer: prev.currentEmployer || textValue(parsed.currentEmployer),
          totalExperienceYears: prev.totalExperienceYears || numberValue(parsed.totalExperienceYears),
          usItExperienceYears: prev.usItExperienceYears || numberValue(parsed.usItExperienceYears),
          noticePeriodDays: prev.noticePeriodDays || numberValue(parsed.noticePeriodDays),
          primarySkillsInput: prev.primarySkillsInput || listValue(parsed.primarySkills).join(', '),
          secondarySkillsInput: prev.secondarySkillsInput || listValue(parsed.secondarySkills).join(', '),
          certificationsInput: prev.certificationsInput || listValue(parsed.certifications).join(', '),
          linkedInUrl: prev.linkedInUrl || textValue(parsed.linkedInUrl),
          targetClient: prev.targetClient || textValue(parsed.targetClient),
          requisitionId: prev.requisitionId || textValue(parsed.requisitionId),
          targetRole: prev.targetRole || textValue(parsed.targetRole),
          resumeFile: prev.resumeFile === file ? file : prev.resumeFile,
          resumeFileName: prev.resumeFile === file ? file.name : prev.resumeFileName,
          resumeFileSize: prev.resumeFile === file ? `${sizeKb} KB` : prev.resumeFileSize,
          uploadProgress: 100,
          isUploading: false,
        }));
      } catch {
        setFormData((prev) => ({ ...prev, isUploading: false, uploadProgress: 100 }));
        setValidationErrors((prev) => ({
          ...prev,
          resume: 'Unable to read this resume. Check the file format and try again.',
        }));
      }
    }
  };

  const validateForm = () => {
    const errors: Record<string, string> = {};
    if (!formData.fullName.trim()) errors.fullName = 'Full candidate name is required.';
    if (!formData.email.trim()) errors.email = 'Email address is required.';
    if (!formData.phone.trim()) errors.phone = 'Phone number is required.';
    if (!formData.designation.trim()) errors.designation = 'Designation is required.';
    if (!formData.currentEmployer.trim()) errors.currentEmployer = 'Current employer is required.';
    if (!formData.totalExperienceYears) errors.totalExperienceYears = 'Total experience is required.';
    if (!formData.primarySkillsInput.trim()) errors.primarySkillsInput = 'At least 2 primary skills required.';
    if (!formData.resumeFileName) errors.resume = 'PDF resume upload is required.';

    setValidationErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleSubmit = async (isDraft = false) => {
    if (isDraft) {
      const errors: Record<string, string> = {};
      if (!formData.fullName.trim()) errors.fullName = 'Full candidate name is required to save a draft.';
      if (!formData.email.trim()) errors.email = 'Email address is required to save a draft.';
      setValidationErrors(errors);
      if (Object.keys(errors).length > 0) return;
    } else if (!validateForm()) {
      window.scrollTo({ top: 0, behavior: 'smooth' });
      return;
    }

    if (!currentUser) return;
    setIsSubmitting(true);

    try {
      const primarySkills = formData.primarySkillsInput
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean);

      const secondarySkills = formData.secondarySkillsInput
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean);

      const certifications = formData.certificationsInput
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean);

      const created = await api.addCandidate({
        fullName: formData.fullName,
        email: formData.email,
        phone: formData.phone,
        currentLocation: formData.currentLocation,
        currentEmployer: formData.currentEmployer,
        designation: formData.designation,
        totalExperienceYears: parseFloat(formData.totalExperienceYears) || 0,
        usItExperienceYears: parseFloat(formData.usItExperienceYears) || 0,
        noticePeriodDays: parseInt(formData.noticePeriodDays, 10) || 0,
        primarySkills,
        secondarySkills,
        certifications,
        workAuthType: formData.workAuthType,
        h1bStatus: formData.h1bStatus,
        stampingStatus: formData.stampingStatus,
        h1bValidityDate: formData.h1bValidityDate,
        stampingConsularPost: formData.stampingConsularPost,
        i94ValidityDate: formData.i94ValidityDate,
        openToRelocate: formData.openToRelocate,
        linkedInUrl: formData.linkedInUrl,
        targetClient: formData.targetClient,
        requisitionId: formData.requisitionId,
        targetRole: formData.targetRole,
        expectedRateUsdPerHour: parseFloat(formData.expectedRateUsdPerHour) || 0,
        recruiterComments: formData.recruiterComments,
      }, formData.resumeFile, isDraft);

      setSubmittedAsDraft(isDraft);
      setSubmittedCandidate(created);
    } catch (error: unknown) {
      alert(error instanceof Error ? error.message : 'Failed to submit candidate');
    } finally {
      setIsSubmitting(false);
    }
  };

  // Confirmation screen view after submission per requirement
  if (submittedCandidate) {
    return (
      <div className="max-w-2xl mx-auto py-8 text-center animate-in fade-in zoom-in-95 duration-200">
        <div className="bg-white rounded-2xl border border-slate-200 p-8 shadow-xl space-y-6">
          <div className="w-16 h-16 bg-emerald-100 text-emerald-600 rounded-full flex items-center justify-center mx-auto">
            <CheckCircle2 className="w-10 h-10" />
          </div>

          <div className="space-y-1">
            <h2 className="text-2xl font-bold text-slate-900">
              {submittedAsDraft ? 'Candidate Draft Saved' : 'Candidate Successfully Submitted for Approval!'}
            </h2>
            <p className="text-xs text-slate-500">
              {submittedAsDraft
                ? `Candidate record #${submittedCandidate.id} is saved and has not been submitted for review.`
                : `Candidate record #${submittedCandidate.id} has been routed to the management review queue.`}
            </p>
          </div>

          {/* Candidate Card Summary */}
          <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 text-left text-xs space-y-2">
            <div className="flex justify-between items-center border-b border-slate-200 pb-2">
              <span className="font-bold text-slate-900 text-sm">{submittedCandidate.fullName}</span>
              <span className="px-2 py-0.5 rounded-full text-[11px] font-semibold bg-amber-100 text-amber-800">
                {submittedCandidate.approvalStatus}
              </span>
            </div>
            <div className="grid grid-cols-2 gap-2 text-slate-600 pt-1">
              <div>Role: <strong className="text-slate-900">{submittedCandidate.designation}</strong></div>
              <div>Client: <strong className="text-slate-900">{submittedCandidate.targetClient}</strong></div>
              <div>H-1B Status: <strong className="text-slate-900">{submittedCandidate.h1bStatus}</strong></div>
              <div>Resume File: <strong className="text-blue-600">{submittedCandidate.resumeFileName}</strong></div>
            </div>
          </div>

          <div className="flex items-center justify-center gap-3 pt-2">
            <button
              onClick={onBack}
              className="px-5 py-2.5 rounded-xl border border-slate-300 text-xs font-semibold text-slate-700 hover:bg-slate-50 transition"
            >
              Return to Recruiter Dashboard
            </button>
            <button
              onClick={() => onSuccess(submittedCandidate.id)}
              className="px-5 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-xs font-semibold text-white shadow-sm transition"
            >
              View Candidate
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6 pb-12">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-200 pb-4">
        <div className="flex items-center gap-3">
          <button
            onClick={onBack}
            className="p-2 rounded-lg border border-slate-200 hover:bg-slate-100 text-slate-600 transition"
          >
            <ArrowLeft className="w-4 h-4" />
          </button>
          <div>
            <h1 className="text-xl font-bold text-slate-900">Add New Candidate Profile</h1>
            <p className="text-xs text-slate-500">
              Submit candidate for Admin review and resume verification
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {/* Quick Prefill for Testing */}
          <button
            type="button"
            onClick={handlePrefillSample}
            className="px-3 py-1.5 rounded-lg border border-blue-200 bg-blue-50 text-blue-700 hover:bg-blue-100 text-xs font-semibold transition flex items-center gap-1.5"
            title="Auto-fill verified H-1B sample candidate for fast testing"
          >
            <Sparkles className="w-3.5 h-3.5" />
            <span>Prefill Sample Data</span>
          </button>

          <button
            type="button"
            onClick={() => handleSubmit(true)}
            className="px-3 py-1.5 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-slate-700 text-xs font-semibold transition flex items-center gap-1.5"
          >
            <Save className="w-3.5 h-3.5" />
            <span>Save Draft</span>
          </button>
        </div>
      </div>

      {/* Validation alert banner if errors exist */}
      {Object.keys(validationErrors).length > 0 && (
        <div className="p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-700 flex items-start gap-2">
          <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
          <div>
            <span className="font-semibold block">Please fix the following required fields:</span>
            <ul className="list-disc list-inside mt-1 space-y-0.5">
              {Object.values(validationErrors).map((msg, i) => (
                <li key={i}>{msg}</li>
              ))}
            </ul>
          </div>
        </div>
      )}

      {/* Modern Multi-Section Form */}
      <form onSubmit={(e) => { e.preventDefault(); handleSubmit(false); }} className="space-y-6">
        {/* SECTION 1: Personal Details */}
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs space-y-4">
          <div className="flex items-center gap-2 border-b border-slate-100 pb-2.5">
            <div className="p-1.5 rounded-lg bg-blue-50 text-blue-600">
              <User className="w-4 h-4" />
            </div>
            <h3 className="text-sm font-bold text-slate-900">1. Personal Details</h3>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                Full Candidate Name <span className="text-rose-500">*</span>
              </label>
              <input
                type="text"
                value={formData.fullName}
                onChange={(e) => setFormData({ ...formData, fullName: e.target.value })}
                placeholder="e.g. Venkat Kalyan Varma"
                className="w-full p-2.5 rounded-lg border border-slate-300 focus:outline-hidden focus:ring-1 focus:ring-blue-500 text-slate-900 bg-white"
                required
              />
            </div>

            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                Email Address <span className="text-rose-500">*</span>
              </label>
              <input
                type="email"
                value={formData.email}
                onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                placeholder="candidate@gmail.com"
                className="w-full p-2.5 rounded-lg border border-slate-300 focus:outline-hidden focus:ring-1 focus:ring-blue-500 text-slate-900 bg-white"
                required
              />
            </div>

            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                Contact Phone Number <span className="text-rose-500">*</span>
              </label>
              <input
                type="text"
                value={formData.phone}
                onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
                placeholder="+91 98490 00000"
                className="w-full p-2.5 rounded-lg border border-slate-300 focus:outline-hidden focus:ring-1 focus:ring-blue-500 text-slate-900 bg-white"
                required
              />
            </div>

            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                Current Location (India IT Hub) <span className="text-rose-500">*</span>
              </label>
              <select
                value={formData.currentLocation}
                onChange={(e) => setFormData({ ...formData, currentLocation: e.target.value })}
                className="w-full p-2.5 rounded-lg border border-slate-300 focus:outline-hidden focus:ring-1 focus:ring-blue-500 text-slate-900 bg-white font-medium"
              >
                <option value="Hyderabad, Telangana">Hyderabad, Telangana</option>
                <option value="Bengaluru, Karnataka">Bengaluru, Karnataka</option>
                <option value="Pune, Maharashtra">Pune, Maharashtra</option>
                <option value="Chennai, Tamil Nadu">Chennai, Tamil Nadu</option>
                <option value="Delhi NCR / Noida / Gurugram">Delhi NCR / Noida / Gurugram</option>
                <option value="Mumbai, Maharashtra">Mumbai, Maharashtra</option>
                <option value="Kolkata, West Bengal">Kolkata, West Bengal</option>
                <option value="Ahmedabad, Gujarat">Ahmedabad, Gujarat</option>
                <option value="Kochi, Kerala">Kochi, Kerala</option>
                <option value="Visakhapatnam, Andhra Pradesh">Visakhapatnam, Andhra Pradesh</option>
              </select>
            </div>
          </div>
        </div>

        {/* SECTION 2: Professional Details */}
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs space-y-4">
          <div className="flex items-center gap-2 border-b border-slate-100 pb-2.5">
            <div className="p-1.5 rounded-lg bg-blue-50 text-blue-600">
              <Briefcase className="w-4 h-4" />
            </div>
            <h3 className="text-sm font-bold text-slate-900">2. Professional Details</h3>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs">
            <div className="sm:col-span-2">
              <label className="block font-semibold text-slate-700 mb-1">
                Current Job Title / Designation <span className="text-rose-500">*</span>
              </label>
              <input
                type="text"
                value={formData.designation}
                onChange={(e) => setFormData({ ...formData, designation: e.target.value })}
                placeholder="e.g. Lead Java Microservices Architect"
                className="w-full p-2.5 rounded-lg border border-slate-300 focus:outline-hidden focus:ring-1 focus:ring-blue-500 text-slate-900 bg-white"
                required
              />
            </div>

            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                Current Employer <span className="text-rose-500">*</span>
              </label>
              <input
                type="text"
                value={formData.currentEmployer}
                onChange={(e) => setFormData({ ...formData, currentEmployer: e.target.value })}
                placeholder="e.g. Cognizant / TCS / Infosys"
                className="w-full p-2.5 rounded-lg border border-slate-300 focus:outline-hidden focus:ring-1 focus:ring-blue-500 text-slate-900 bg-white"
                required
              />
            </div>

            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                Total Experience (Years) <span className="text-rose-500">*</span>
              </label>
              <input
                type="number"
                step="0.5"
                value={formData.totalExperienceYears}
                onChange={(e) => setFormData({ ...formData, totalExperienceYears: e.target.value })}
                placeholder="e.g. 10.5"
                className="w-full p-2.5 rounded-lg border border-slate-300 focus:outline-hidden focus:ring-1 focus:ring-blue-500 text-slate-900 bg-white"
                required
              />
            </div>

            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                US IT Relevant Experience (Years)
              </label>
              <input
                type="number"
                step="0.5"
                value={formData.usItExperienceYears}
                onChange={(e) => setFormData({ ...formData, usItExperienceYears: e.target.value })}
                placeholder="e.g. 5.0"
                className="w-full p-2.5 rounded-lg border border-slate-300 focus:outline-hidden focus:ring-1 focus:ring-blue-500 text-slate-900 bg-white"
              />
            </div>

            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                Notice Period (Days)
              </label>
              <select
                value={formData.noticePeriodDays}
                onChange={(e) => setFormData({ ...formData, noticePeriodDays: e.target.value })}
                className="w-full p-2.5 rounded-lg border border-slate-300 focus:outline-hidden focus:ring-1 focus:ring-blue-500 text-slate-900 bg-white"
              >
                <option value="0">Immediate / Available</option>
                <option value="15">15 Days</option>
                <option value="30">30 Days</option>
                <option value="60">60 Days</option>
                <option value="90">90 Days</option>
              </select>
            </div>
          </div>
        </div>

        {/* SECTION 3: Technical Skills */}
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs space-y-4">
          <div className="flex items-center gap-2 border-b border-slate-100 pb-2.5">
            <div className="p-1.5 rounded-lg bg-blue-50 text-blue-600">
              <Code2 className="w-4 h-4" />
            </div>
            <h3 className="text-sm font-bold text-slate-900">3. Technical Skills & Certifications</h3>
          </div>

          <div className="grid grid-cols-1 gap-3 text-xs">
            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                Primary Core Skills (Comma-separated) <span className="text-rose-500">*</span>
              </label>
              <input
                type="text"
                value={formData.primarySkillsInput}
                onChange={(e) => setFormData({ ...formData, primarySkillsInput: e.target.value })}
                placeholder="e.g. Java 21, Spring Boot, Microservices, AWS ECS, Kafka"
                className="w-full p-2.5 rounded-lg border border-slate-300 focus:outline-hidden focus:ring-1 focus:ring-blue-500 text-slate-900 bg-white"
                required
              />
            </div>

            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                Secondary Skills & Tools (Comma-separated)
              </label>
              <input
                type="text"
                value={formData.secondarySkillsInput}
                onChange={(e) => setFormData({ ...formData, secondarySkillsInput: e.target.value })}
                placeholder="e.g. Kubernetes, Docker, PostgreSQL, Terraform, GraphQL"
                className="w-full p-2.5 rounded-lg border border-slate-300 focus:outline-hidden focus:ring-1 focus:ring-blue-500 text-slate-900 bg-white"
              />
            </div>

            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                Certifications (Optional)
              </label>
              <input
                type="text"
                value={formData.certificationsInput}
                onChange={(e) => setFormData({ ...formData, certificationsInput: e.target.value })}
                placeholder="e.g. AWS Certified Solutions Architect, CKA, Oracle Java Certified"
                className="w-full p-2.5 rounded-lg border border-slate-300 focus:outline-hidden focus:ring-1 focus:ring-blue-500 text-slate-900 bg-white"
              />
            </div>
          </div>
        </div>

        {/* SECTION 4: Immigration and Work Authorization */}
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs space-y-4">
          <div className="flex items-center gap-2 border-b border-slate-100 pb-2.5">
            <div className="p-1.5 rounded-lg bg-blue-50 text-blue-600">
              <ShieldCheck className="w-4 h-4" />
            </div>
            <h3 className="text-sm font-bold text-slate-900">4. Immigration & Work Authorization</h3>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs">
            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                Work Authorization Class <span className="text-rose-500">*</span>
              </label>
              <select
                value={formData.workAuthType}
                onChange={(e) => setFormData({ ...formData, workAuthType: e.target.value })}
                className="w-full p-2.5 rounded-lg border border-slate-300 focus:outline-hidden focus:ring-1 focus:ring-blue-500 text-slate-900 bg-white font-medium"
              >
                <option value="H-1B Visa">H-1B Specialty Occupation</option>
                <option value="H-1B Transfer">H-1B Cap-Exempt / Transfer</option>
                <option value="L-1A / L-1B Visa">L-1 Intra-Company Transfer</option>
                <option value="Green Card / Citizen">US Citizen / Permanent Resident</option>
              </select>
            </div>

            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                H-1B Petition Status <span className="text-rose-500">*</span>
              </label>
              <select
                value={formData.h1bStatus}
                onChange={(e) => setFormData({ ...formData, h1bStatus: e.target.value as H1BStatus })}
                className="w-full p-2.5 rounded-lg border border-slate-300 focus:outline-hidden focus:ring-1 focus:ring-blue-500 text-slate-900 bg-white font-medium"
              >
                <option value="H-1B Active & Stamped">H-1B Active & Stamped</option>
                <option value="H-1B Active, Stamping Required">H-1B Active, Stamping Required</option>
                <option value="Stamping Confirmed, Status Verification Pending">Stamping Confirmed, Status Verification Pending</option>
                <option value="Outdated H-1B">Outdated H-1B</option>
              </select>
            </div>

            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                Visa Stamping Status <span className="text-rose-500">*</span>
              </label>
              <select
                value={formData.stampingStatus}
                onChange={(e) => setFormData({ ...formData, stampingStatus: e.target.value as StampingStatus })}
                className="w-full p-2.5 rounded-lg border border-slate-300 focus:outline-hidden focus:ring-1 focus:ring-blue-500 text-slate-900 bg-white font-medium"
              >
                <option value="Valid Stamp Foil">Valid Stamp Foil in Hand</option>
                <option value="Drop-box Eligible">Drop-box Eligible (Appointment Booked)</option>
                <option value="Consular Interview Needed">Consular Interview Needed</option>
                <option value="Expired / 221(g) Pending">Expired / 221(g) Pending</option>
              </select>
            </div>

            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                H-1B Validity Date
              </label>
              <input
                type="date"
                value={formData.h1bValidityDate}
                onChange={(e) => setFormData({ ...formData, h1bValidityDate: e.target.value })}
                className="w-full p-2.5 rounded-lg border border-slate-300 focus:outline-hidden focus:ring-1 focus:ring-blue-500 text-slate-900 bg-white"
              />
            </div>

            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                I-94 Expiry Date
              </label>
              <input
                type="date"
                value={formData.i94ValidityDate}
                onChange={(e) => setFormData({ ...formData, i94ValidityDate: e.target.value })}
                className="w-full p-2.5 rounded-lg border border-slate-300 focus:outline-hidden focus:ring-1 focus:ring-blue-500 text-slate-900 bg-white"
              />
            </div>

            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                Stamping Consular Post / City
              </label>
              <input
                type="text"
                value={formData.stampingConsularPost}
                onChange={(e) => setFormData({ ...formData, stampingConsularPost: e.target.value })}
                placeholder="e.g. Hyderabad Consulate"
                className="w-full p-2.5 rounded-lg border border-slate-300 focus:outline-hidden focus:ring-1 focus:ring-blue-500 text-slate-900 bg-white"
              />
            </div>

            <div className="sm:col-span-3">
              <label className="block font-semibold text-slate-700 mb-1">
                LinkedIn Profile URL (Authenticity Check)
              </label>
              <input
                type="url"
                value={formData.linkedInUrl}
                onChange={(e) => setFormData({ ...formData, linkedInUrl: e.target.value })}
                placeholder="https://linkedin.com/in/username"
                className="w-full p-2.5 rounded-lg border border-slate-300 focus:outline-hidden focus:ring-1 focus:ring-blue-500 text-slate-900 bg-white"
              />
            </div>
          </div>
        </div>

        {/* SECTION 5: Client and Job Requirement */}
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs space-y-4">
          <div className="flex items-center gap-2 border-b border-slate-100 pb-2.5">
            <div className="p-1.5 rounded-lg bg-blue-50 text-blue-600">
              <Building className="w-4 h-4" />
            </div>
            <h3 className="text-sm font-bold text-slate-900">5. Client & Job Requirement</h3>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-4 gap-4 text-xs">
            <div className="sm:col-span-2">
              <label className="block font-semibold text-slate-700 mb-1">
                Target US Client Name <span className="text-rose-500">*</span>
              </label>
              <input
                type="text"
                value={formData.targetClient}
                onChange={(e) => setFormData({ ...formData, targetClient: e.target.value })}
                placeholder="e.g. JPMorgan Chase & Co."
                className="w-full p-2.5 rounded-lg border border-slate-300 focus:outline-hidden focus:ring-1 focus:ring-blue-500 text-slate-900 bg-white"
                required
              />
            </div>

            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                Job Requisition ID
              </label>
              <input
                type="text"
                value={formData.requisitionId}
                onChange={(e) => setFormData({ ...formData, requisitionId: e.target.value })}
                placeholder="REQ-JPMC-9021"
                className="w-full p-2.5 rounded-lg border border-slate-300 focus:outline-hidden focus:ring-1 focus:ring-blue-500 text-slate-900 bg-white"
              />
            </div>

            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                Expected Rate ($/hr)
              </label>
              <input
                type="number"
                value={formData.expectedRateUsdPerHour}
                onChange={(e) => setFormData({ ...formData, expectedRateUsdPerHour: e.target.value })}
                placeholder="75"
                className="w-full p-2.5 rounded-lg border border-slate-300 focus:outline-hidden focus:ring-1 focus:ring-blue-500 text-slate-900 bg-white"
              />
            </div>

            <div className="sm:col-span-4">
              <label className="block font-semibold text-slate-700 mb-1">
                Target Role Description
              </label>
              <input
                type="text"
                value={formData.targetRole}
                onChange={(e) => setFormData({ ...formData, targetRole: e.target.value })}
                placeholder="e.g. Senior Backend Java Architect"
                className="w-full p-2.5 rounded-lg border border-slate-300 focus:outline-hidden focus:ring-1 focus:ring-blue-500 text-slate-900 bg-white"
              />
            </div>
          </div>
        </div>

        {/* SECTION 6: Resume Upload (Drag-and-Drop & Progress Bar) */}
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs space-y-4">
          <div className="flex items-center gap-2 border-b border-slate-100 pb-2.5">
            <div className="p-1.5 rounded-lg bg-blue-50 text-blue-600">
              <UploadCloud className="w-4 h-4" />
            </div>
            <h3 className="text-sm font-bold text-slate-900">6. Resume Upload (PDF)</h3>
          </div>

          <div className="space-y-3">
            <label className="block text-xs font-semibold text-slate-700">
              Upload Candidate Resume PDF <span className="text-rose-500">*</span>
            </label>

            {/* Drag and Drop Zone */}
            <div className="border-2 border-dashed border-slate-300 hover:border-blue-500 rounded-xl p-6 text-center bg-slate-50/50 hover:bg-blue-50/20 transition cursor-pointer relative">
              <input
                type="file"
                accept=".pdf,.doc,.docx"
                onChange={handleFileUpload}
                className="absolute inset-0 opacity-0 cursor-pointer w-full h-full"
              />
              <UploadCloud className="w-10 h-10 text-blue-600 mx-auto mb-2" />
              <p className="text-xs font-semibold text-slate-800">
                Click to browse or drag & drop candidate resume here
              </p>
              <p className="text-[11px] text-slate-400 mt-1">
                Supported formats: PDF (preferred), DOCX up to 10 MB
              </p>
            </div>

            {/* Upload Progress Bar if active */}
            {formData.isUploading && (
              <div className="space-y-1">
                <div className="flex justify-between text-xs text-slate-600">
                  <span>Uploading file...</span>
                  <span>{formData.uploadProgress}%</span>
                </div>
                <div className="w-full bg-slate-100 h-2 rounded-full overflow-hidden">
                  <div
                    style={{ width: `${formData.uploadProgress}%` }}
                    className="bg-blue-600 h-full transition-all duration-200"
                  />
                </div>
              </div>
            )}

            {/* Attached File Preview Card */}
            {formData.resumeFileName && !formData.isUploading && (
              <div className="flex items-center justify-between p-3 rounded-lg border border-blue-200 bg-blue-50/50 text-xs">
                <div className="flex items-center gap-2.5">
                  <FileText className="w-5 h-5 text-blue-600" />
                  <div>
                    <span className="font-semibold text-slate-900 block">{formData.resumeFileName}</span>
                    <span className="text-[10px] text-slate-500">{formData.resumeFileSize} • Ready for verification</span>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => setFormData((prev) => ({ ...prev, resumeFileName: '', resumeFile: null }))}
                  className="p-1 text-slate-400 hover:text-rose-600"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
            )}
          </div>
        </div>

        {/* SECTION 7: Recruiter Comments */}
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs space-y-4">
          <div className="flex items-center gap-2 border-b border-slate-100 pb-2.5">
            <div className="p-1.5 rounded-lg bg-blue-50 text-blue-600">
              <MessageSquare className="w-4 h-4" />
            </div>
            <h3 className="text-sm font-bold text-slate-900">7. Recruiter Comments & Justification</h3>
          </div>

          <div className="text-xs space-y-1.5">
            <label className="block font-semibold text-slate-700">
              Internal Vetting Notes for Admin review
            </label>
            <textarea
              rows={3}
              value={formData.recruiterComments}
              onChange={(e) => setFormData({ ...formData, recruiterComments: e.target.value })}
              placeholder="Candidate screening notes, stamping foil drop-box status, client interview readiness..."
              className="w-full p-2.5 rounded-lg border border-slate-300 focus:outline-hidden focus:ring-1 focus:ring-blue-500 text-slate-900 bg-white"
            />
          </div>
        </div>

        {/* Action Buttons */}
        <div className="flex items-center justify-end gap-3 pt-3">
          <button
            type="button"
            onClick={onBack}
            className="px-5 py-2.5 rounded-xl border border-slate-300 bg-white text-xs font-semibold text-slate-700 hover:bg-slate-50 transition"
          >
            Cancel
          </button>
          <button
            type="submit"
            disabled={isSubmitting}
            className="px-6 py-2.5 rounded-xl bg-[#F57C00] hover:bg-[#E65100] text-xs font-bold text-white shadow-md hover:shadow-lg transition flex items-center gap-2 cursor-pointer disabled:opacity-50"
          >
            {isSubmitting ? (
              <span>Submitting for Review...</span>
            ) : (
              <>
                <CheckCircle2 className="w-4 h-4" />
                <span>Submit for Approval</span>
              </>
            )}
          </button>
        </div>
      </form>
    </div>
  );
};
