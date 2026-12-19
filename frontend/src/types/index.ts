export type UserRole = 'super_admin' | 'manager' | 'recruiter';
export type AuthLoginType = 'ADMIN' | 'RECRUITER';

export type CandidateStatus = 'Draft' | 'Pending Approval' | 'Approved' | 'Rejected' | 'Changes Requested';

export type H1BStatus =
  | 'H-1B Active & Stamped'
  | 'H-1B Active, Stamping Required'
  | 'Stamping Confirmed, Status Verification Pending'
  | 'Outdated H-1B'
  | 'Not Verified';

export type StampingStatus =
  | 'Valid Stamp Foil'
  | 'Drop-box Eligible'
  | 'Consular Interview Needed'
  | 'Expired / 221(g) Pending';

export interface User {
  id: string;
  name: string;
  email: string;
  role: UserRole;
  employeeId: string;
  designation: string;
  department: string;
  avatar?: string;
  initials: string;
  assignedManagerId?: string;
  status: 'Active' | 'Inactive';
  phone?: string;
  location?: string;
}

export interface Candidate {
  id: string;
  fullName: string;
  email: string;
  phone: string;
  currentLocation: string; // India IT hub
  currentEmployer: string;
  designation: string;
  totalExperienceYears: number;
  usItExperienceYears: number;
  noticePeriodDays: number;
  primarySkills: string[];
  secondarySkills: string[];
  certifications?: string[];

  // Immigration details
  workAuthType: string;
  h1bStatus: H1BStatus;
  stampingStatus: StampingStatus;
  h1bValidityDate: string;
  stampingConsularPost?: string;
  i94ValidityDate: string;
  openToRelocate: boolean;
  linkedInUrl: string;
  isProfileVerified: boolean;

  // Client & Requisition
  targetClient: string;
  requisitionId: string;
  targetRole: string;
  expectedRateUsdPerHour: number;

  // Recruiter & Review Info
  recruiterId: string;
  recruiterName: string;
  recruiterComments?: string;
  submissionDate: string;
  approvalStatus: CandidateStatus;
  resumeId?: string;
  resumeFileName: string;
  resumeFileSize: string;
  resumeVersion: string;
  lastUpdated: string;
  originalFileUrl?: string;
  originalFileBlob?: Blob;

  // Reviewer feedback
  reviewedBy?: string;
  reviewDate?: string;
  reviewerComments?: string;
}

export interface RecruiterMetric {
  recruiterId: string;
  recruiterName: string;
  recruiterEmail: string;
  employeeId: string;
  initials: string;
  totalSubmissions: number;
  pendingApprovals: number;
  approvedCount: number;
  rejectedCount: number;
  changesRequestedCount: number;
  lastActivity: string;
  status: 'Active' | 'On Leave';
  approvalRatePercentage: number;
}

export interface ApprovalHistoryRecord {
  id: string;
  candidateId: string;
  candidateName: string;
  recruiterName: string;
  decision: CandidateStatus;
  decisionBy: string;
  reviewerRole: string;
  timestamp: string;
  comments: string;
  requisitionId: string;
  targetClient: string;
}

export interface AppNotification {
  id: string;
  title: string;
  message: string;
  type: 'approval' | 'rejection' | 'changes_requested' | 'resubmission' | 'assignment' | 'system';
  timestamp: string;
  isRead: boolean;
  candidateId?: string;
  candidateName?: string;
  actorName: string;
}

export interface DuplicateAlert {
  id: string;
  candidateName: string;
  primaryCandidateId: string;
  duplicateCandidateId: string;
  duplicateField: 'Email' | 'Phone' | 'Passport/Visa' | 'LinkedIn URL';
  matchedValue: string;
  recruiter1: string;
  recruiter2: string;
  detectedDate: string;
  status: 'Pending Review' | 'Resolved - Merged' | 'Resolved - Dismissed';
}
