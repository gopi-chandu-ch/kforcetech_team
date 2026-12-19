import {
  ApprovalHistoryRecord,
  AppNotification,
  AuthLoginType,
  Candidate,
  CandidateStatus,
  DuplicateAlert,
  RecruiterMetric,
  User,
  UserRole,
} from '../types';

const configuredApiUrl =
  import.meta.env.VITE_API_URL?.trim() || import.meta.env.VITE_API_BASE_URL?.trim();
const pageHostname = typeof window === 'undefined' ? '127.0.0.1' : window.location.hostname;
const isLoopbackHost = (hostname: string) => ['localhost', '127.0.0.1', '::1', '[::1]'].includes(hostname);
const configuredApiHostname = configuredApiUrl ? new URL(configuredApiUrl).hostname : '';
const usePageHostname =
  !configuredApiUrl || (!isLoopbackHost(pageHostname) && isLoopbackHost(configuredApiHostname));
const API_BASE_URL = (usePageHostname ? `http://${pageHostname}:4000` : configuredApiUrl).replace(/\/+$/, '');
const API_BASE_PATH = new URL(API_BASE_URL).pathname.replace(/\/+$/, '');

function apiUrl(path: string): string {
  const endpointPath = path.startsWith('/') ? path : `/${path}`;
  if (API_BASE_PATH && (endpointPath === API_BASE_PATH || endpointPath.startsWith(`${API_BASE_PATH}/`))) {
    return `${API_BASE_URL}${endpointPath.slice(API_BASE_PATH.length)}`;
  }
  return `${API_BASE_URL}${endpointPath}`;
}
const ACCESS_TOKEN_KEY = 'kforcetech_access_token';
const REFRESH_TOKEN_KEY = 'kforcetech_refresh_token';
const STORAGE_MODE_KEY = 'kforcetech_auth_storage';

type TokenResponse = {
  access_token: string;
  refresh_token: string;
  user: ApiRecord;
};

type ApiRecord = Record<string, unknown>;

class ApiError extends Error {
  constructor(message: string, readonly status: number) {
    super(message);
    this.name = 'ApiError';
  }
}

function authStorage(): Storage | null {
  if (typeof window === 'undefined') return null;
  return localStorage.getItem(STORAGE_MODE_KEY) === 'local' ? localStorage : sessionStorage;
}

function getStored(key: string): string | null {
  return authStorage()?.getItem(key) || null;
}

function saveTokens(tokens: TokenResponse, rememberMe: boolean): void {
  clearTokens();
  const storage = rememberMe ? localStorage : sessionStorage;
  storage.setItem(ACCESS_TOKEN_KEY, tokens.access_token);
  storage.setItem(REFRESH_TOKEN_KEY, tokens.refresh_token);
  storage.setItem(STORAGE_MODE_KEY, rememberMe ? 'local' : 'session');
}

function clearTokens(): void {
  if (typeof window === 'undefined') return;
  for (const storage of [localStorage, sessionStorage]) {
    storage.removeItem(ACCESS_TOKEN_KEY);
    storage.removeItem(REFRESH_TOKEN_KEY);
    storage.removeItem(STORAGE_MODE_KEY);
  }
}

function formatDate(value: unknown): string {
  if (typeof value !== 'string' || !value) return '';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

function asRecord(value: unknown): ApiRecord {
  return value !== null && typeof value === 'object' && !Array.isArray(value)
    ? value as ApiRecord
    : {};
}

function readString(value: unknown, fallback = ''): string {
  return typeof value === 'string' ? value : fallback;
}

function readNumber(value: unknown): number {
  const parsed = typeof value === 'number' ? value : Number(value || 0);
  return Number.isFinite(parsed) ? parsed : 0;
}

function readStringList(value: unknown): string[] {
  return Array.isArray(value) ? value.filter((item): item is string => typeof item === 'string') : [];
}

function mapCandidate(row: ApiRecord): Candidate {
  const text = (key: string, fallback = '') => readString(row[key], fallback);
  return {
    id: String(row.id),
    fullName: text('fullName'),
    email: text('email'),
    phone: text('phone'),
    currentLocation: text('currentLocation'),
    currentEmployer: text('currentEmployer'),
    designation: text('designation', text('targetRole')),
    totalExperienceYears: readNumber(row.totalExperienceYears),
    usItExperienceYears: readNumber(row.usItExperienceYears),
    noticePeriodDays: readNumber(row.noticePeriodDays),
    primarySkills: readStringList(row.primarySkills),
    secondarySkills: readStringList(row.secondarySkills),
    certifications: readStringList(row.certifications),
    workAuthType: text('workAuthType'),
    h1bStatus: text('h1bStatus', 'Not Verified') as Candidate['h1bStatus'],
    stampingStatus: text('stampingStatus', 'Expired / 221(g) Pending') as Candidate['stampingStatus'],
    h1bValidityDate: text('h1bValidityDate'),
    stampingConsularPost: text('stampingConsularPost'),
    i94ValidityDate: text('i94ValidityDate'),
    openToRelocate: Boolean(row.openToRelocate),
    linkedInUrl: text('linkedInUrl'),
    isProfileVerified: Boolean(row.isProfileVerified),
    targetClient: text('targetClient'),
    requisitionId: text('requisitionId'),
    targetRole: text('targetRole'),
    expectedRateUsdPerHour: readNumber(row.expectedRateUsdPerHour),
    recruiterId: text('recruiterId'),
    recruiterName: text('recruiterName', 'Unassigned'),
    recruiterComments: text('recruiterComments'),
    submissionDate: formatDate(row.submissionDate || row.createdAt),
    approvalStatus: mapDecision(text('approvalStatus', 'Pending Approval')),
    resumeId: text('resumeId') || undefined,
    resumeFileName: text('resumeFileName'),
    resumeFileSize: text('resumeFileSize'),
    resumeVersion: text('resumeVersion', 'v1.0'),
    lastUpdated: formatDate(row.updatedAt),
    reviewedBy: text('reviewedBy') || undefined,
    reviewDate: row.reviewDate ? formatDate(row.reviewDate) : undefined,
    reviewerComments: text('reviewerComments') || undefined,
  };
}

function mapUser(row: ApiRecord): User {
  const metadata = asRecord(row.metadata);
  const name = readString(row.full_name, readString(row.fullName));
  const backendRole = readString(row.role, 'RECRUITER').toUpperCase();
  const role: UserRole = backendRole === 'ADMIN' ? 'super_admin' : 'recruiter';
  const initials = name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part: string) => part[0].toUpperCase())
    .join('');
  return {
    id: String(row.id),
    name,
    email: readString(row.email),
    role,
    employeeId: readString(metadata.employee_id, readString(metadata.employeeId, String(row.id))),
    designation: readString(metadata.designation),
    department: readString(metadata.department),
    initials,
    assignedManagerId: readString(
      metadata.assigned_manager_id,
      readString(metadata.assignedManagerId, readString(metadata.manager_id, readString(metadata.managerId))),
    ),
    status: row.is_active ? 'Active' : 'Inactive',
    phone: readString(row.phone, readString(metadata.phone)) || undefined,
    location: readString(metadata.location) || undefined,
  };
}

function mapDecision(value: string): CandidateStatus {
  const normalized = value.toLowerCase().replaceAll('_', ' ');
  if (normalized === 'approved') return 'Approved';
  if (normalized === 'rejected') return 'Rejected';
  if (normalized === 'changes requested') return 'Changes Requested';
  if (normalized === 'draft') return 'Draft';
  return 'Pending Approval';
}

function mapNotificationType(value: unknown): AppNotification['type'] {
  const types: AppNotification['type'][] = [
    'approval',
    'rejection',
    'changes_requested',
    'resubmission',
    'assignment',
    'system',
  ];
  const type = readString(value) as AppNotification['type'];
  return types.includes(type) ? type : 'system';
}

function mapDuplicateStatus(value: unknown): DuplicateAlert['status'] {
  const status = readString(value);
  if (status === 'Resolved - Merged' || status === 'Resolved - Dismissed') return status;
  return 'Pending Review';
}

function mapDuplicateField(value: unknown): DuplicateAlert['duplicateField'] {
  const field = readString(value);
  if (field === 'Phone') return 'Phone';
  if (field === 'LinkedIn URL') return 'LinkedIn URL';
  return 'Email';
}

async function parseError(response: Response): Promise<ApiError> {
  let message = `Request failed (${response.status}).`;
  try {
    const body = asRecord(await response.json());
    const detail = body.error || body.detail;
    if (typeof detail === 'string') message = detail;
    else if (Array.isArray(detail)) {
      message = detail
        .map((item) => readString(asRecord(item).msg, JSON.stringify(item)))
        .join('; ');
    }
  } catch {
    // Keep the HTTP status message when the server does not return JSON.
  }
  return new ApiError(message, response.status);
}

let refreshInProgress: Promise<boolean> | null = null;

async function refreshSession(): Promise<boolean> {
  const refreshToken = getStored(REFRESH_TOKEN_KEY);
  if (!refreshToken) return false;
  if (!refreshInProgress) {
    refreshInProgress = (async () => {
      const response = await fetch(apiUrl('/api/v1/auth/refresh'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh_token: refreshToken }),
      });
      if (!response.ok) {
        clearTokens();
        return false;
      }
      const tokens = (await response.json()) as TokenResponse;
      saveTokens(tokens, localStorage.getItem(STORAGE_MODE_KEY) === 'local');
      return true;
    })().finally(() => {
      refreshInProgress = null;
    });
  }
  return refreshInProgress;
}

async function fetchAuthenticated(
  path: string,
  init: RequestInit = {},
  retry = true,
): Promise<Response> {
  const headers = new Headers(init.headers);
  const token = getStored(ACCESS_TOKEN_KEY);
  if (token) headers.set('Authorization', `Bearer ${token}`);

  const response = await fetch(apiUrl(path), { ...init, headers });
  const isAuthEntryPoint = path.endsWith('/auth/login') || path.endsWith('/auth/refresh');
  if (response.status === 401 && retry && !isAuthEntryPoint && (await refreshSession())) {
    return fetchAuthenticated(path, init, false);
  }
  if (response.status === 401 && !isAuthEntryPoint) clearTokens();
  return response;
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body && !(init.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }
  const response = await fetchAuthenticated(path, { ...init, headers });
  if (!response.ok) throw await parseError(response);
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

async function requestBlob(path: string): Promise<Blob> {
  const response = await fetchAuthenticated(path);
  if (!response.ok) throw await parseError(response);
  return response.blob();
}

async function getAllPages<T>(path: string, key: string): Promise<T[]> {
  const result: T[] = [];
  let page = 1;
  let total: number;
  do {
    const separator = path.includes('?') ? '&' : '?';
    const data = await request<ApiRecord>(`${path}${separator}page=${page}&page_size=100`);
    const rows = Array.isArray(data[key]) ? data[key] as T[] : [];
    result.push(...rows);
    total = readNumber(data.total ?? rows.length);
    page += 1;
  } while (result.length < total && page <= 1000);
  return result;
}

function downloadBlob(blob: Blob, fileName: string): void {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = fileName;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 2000);
}

export const api = {
  subscribeToLiveUpdates(onUpdate: (topic: string) => void): (() => void) | null {
    if (typeof window === 'undefined') return null;
    const token = getStored(ACCESS_TOKEN_KEY);
    if (!token) return null;
    const url = new URL(apiUrl('/api/v1/events/stream'));
    url.searchParams.set('access_token', token);
    const source = new EventSource(url.toString());
    source.addEventListener('update', (event) => {
      onUpdate((event as MessageEvent<string>).data);
    });
    return () => source.close();
  },

  async extractResumeFile(file: File): Promise<ApiRecord> {
    const form = new FormData();
    form.append('file', file);
    return request<ApiRecord>('/api/v1/resumes/extract', {
      method: 'POST',
      body: form,
    });
  },

  async getCurrentUser(): Promise<User | null> {
    if (!getStored(ACCESS_TOKEN_KEY)) return null;
    try {
      return mapUser(await request<ApiRecord>('/api/v1/auth/me'));
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) return null;
      throw error;
    }
  },

  async login(
    loginType: AuthLoginType,
    email: string,
    password: string,
    rememberMe: boolean,
  ): Promise<User> {
    const tokens = await request<TokenResponse>('/api/v1/auth/login', {
      method: 'POST',
      body: JSON.stringify({ login_type: loginType, email, password }),
    });
    saveTokens(tokens, rememberMe);
    return mapUser(tokens.user);
  },

  async logout(): Promise<void> {
    const refreshToken = getStored(REFRESH_TOKEN_KEY);
    const token = getStored(ACCESS_TOKEN_KEY);
    try {
      if (refreshToken && token) {
        const response = await fetch(apiUrl('/api/v1/auth/logout'), {
          method: 'POST',
          headers: {
            Authorization: `Bearer ${token}`,
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({ refresh_token: refreshToken }),
        });
        if (!response.ok && response.status !== 401) throw await parseError(response);
      }
    } finally {
      clearTokens();
    }
  },

  async getAllUsers(role: UserRole): Promise<User[]> {
    const path = role === 'recruiter' ? '/api/v1/users/recruiters' : '/api/v1/users';
    const rows = await request<ApiRecord[]>(path);
    return rows.map(mapUser);
  },

  async createAccount(
    name: string,
    email: string,
    password: string,
    role: AuthLoginType,
  ): Promise<User> {
    const isAdmin = role === 'ADMIN';
    const row = await request<ApiRecord>(isAdmin ? '/api/v1/users/admins' : '/api/v1/users', {
      method: 'POST',
      body: JSON.stringify({
        full_name: name,
        ...(isAdmin && { username: email.split('@', 1)[0].toLowerCase() }),
        email,
        password,
        ...(!isAdmin && { role: 'RECRUITER', is_active: true }),
      }),
    });
    return mapUser(row);
  },

  async updateUserStatus(userId: string, isActive: boolean): Promise<User> {
    const row = await request<ApiRecord>(`/api/v1/users/${userId}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ is_active: isActive }),
    });
    return mapUser(row);
  },

  async getCandidates(currentUser?: User): Promise<Candidate[]> {
    void currentUser;
    const rows = await getAllPages<ApiRecord>('/api/v1/candidates', 'candidates');
    return rows.map(mapCandidate);
  },

  async getCandidateById(id: string): Promise<Candidate | null> {
    try {
      const data = await request<{ candidate: ApiRecord }>(`/api/v1/candidates/${id}`);
      return mapCandidate(data.candidate);
    } catch (error) {
      if (error instanceof ApiError && error.status === 404) return null;
      throw error;
    }
  },

  async addCandidate(
    candidate: Partial<Candidate> & Pick<Candidate, 'fullName' | 'email'>,
    resumeFile?: File | null,
    isDraft = false,
  ): Promise<Candidate> {
    const payload = {
      fullName: candidate.fullName,
      email: candidate.email,
      phone: candidate.phone,
      currentLocation: candidate.currentLocation,
      currentEmployer: candidate.currentEmployer,
      designation: candidate.designation,
      totalExperienceYears: candidate.totalExperienceYears,
      usItExperienceYears: candidate.usItExperienceYears,
      noticePeriodDays: candidate.noticePeriodDays,
      primarySkills: candidate.primarySkills || [],
      secondarySkills: candidate.secondarySkills || [],
      certifications: candidate.certifications || [],
      workAuthType: candidate.workAuthType,
      h1bStatus: candidate.h1bStatus,
      stampingStatus: candidate.stampingStatus,
      h1bValidityDate: candidate.h1bValidityDate || null,
      stampingConsularPost: candidate.stampingConsularPost,
      i94ValidityDate: candidate.i94ValidityDate || null,
      openToRelocate: candidate.openToRelocate || false,
      linkedInUrl: candidate.linkedInUrl,
      targetClient: candidate.targetClient,
      requisitionId: candidate.requisitionId,
      targetRole: candidate.targetRole,
      expectedRateUsdPerHour: candidate.expectedRateUsdPerHour,
      recruiterComments: candidate.recruiterComments,
      isDraft,
    };

    const createdResponse = await request<{ candidate: ApiRecord }>('/api/v1/candidates', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    let created = mapCandidate(createdResponse.candidate);

    if (resumeFile) {
      const form = new FormData();
      form.append('file', resumeFile);
      try {
        const resume = await request<ApiRecord>(
          `/api/v1/resumes/upload/${created.id}`,
          { method: 'POST', body: form },
        );
        if (typeof resume.id !== 'string' && typeof resume.id !== 'number') {
          throw new Error('Resume upload response did not include a valid resume ID.');
        }
        created = {
          ...created,
          resumeId: String(resume.id),
          resumeFileName: readString(resume.original_name),
          resumeFileSize: `${readNumber(resume.size_bytes)} bytes`,
          resumeVersion: readString(resume.version, created.resumeVersion),
        };
      } catch (error) {
        try {
          await request<void>(`/api/v1/candidates/${created.id}`, { method: 'DELETE' });
        } catch (cleanupError) {
          const reason = cleanupError instanceof Error ? cleanupError.message : String(cleanupError);
          throw new Error(`Resume upload failed; candidate cleanup also failed: ${reason}`, {
            cause: cleanupError,
          });
        }
        throw error;
      }
    }

    if (!isDraft) {
      const response = await request<{ candidate: ApiRecord }>(
        `/api/v1/candidates/${created.id}/status`,
        {
          method: 'PATCH',
          body: JSON.stringify({ status: 'Pending Approval' }),
        },
      );
      return mapCandidate(response.candidate);
    }
    return created;
  },

  async updateCandidateApprovalStatus(
    candidateId: string,
    decision: CandidateStatus,
    _reviewerUser: User,
    comments: string,
  ): Promise<Candidate> {
    const response = await request<{ candidate: ApiRecord }>(
      `/api/v1/candidates/${candidateId}/status`,
      {
        method: 'PATCH',
        body: JSON.stringify({ status: decision, comments }),
      },
    );
    return mapCandidate(response.candidate);
  },

  async getRecruiterMetrics(): Promise<RecruiterMetric[]> {
    const data = await request<{ recruiters: ApiRecord[] }>('/api/v1/recruiter-metrics');
    return data.recruiters.map((row) => ({
      recruiterId: readString(row.recruiter_id),
      recruiterName: readString(row.recruiter_name),
      recruiterEmail: readString(row.recruiter_email),
      employeeId: readString(row.employee_id, readString(row.recruiter_id)),
      initials: readString(row.recruiter_name)
        .split(/\s+/)
        .filter(Boolean)
        .slice(0, 2)
        .map((part: string) => part[0].toUpperCase())
        .join(''),
      totalSubmissions: readNumber(row.total_submissions),
      pendingApprovals: readNumber(row.pending_approvals),
      approvedCount: readNumber(row.approved_count),
      rejectedCount: readNumber(row.rejected_count),
      changesRequestedCount: readNumber(row.changes_requested_count),
      lastActivity: formatDate(row.last_activity) || 'No activity',
      status: row.is_active ? 'Active' : 'On Leave',
      approvalRatePercentage: readNumber(row.approval_percentage),
    }));
  },

  async getApprovalHistory(): Promise<ApprovalHistoryRecord[]> {
    const data = await request<{ history: ApiRecord[] }>('/api/v1/approval-history?limit=500');
    return data.history.map((row) => ({
      id: readString(row.id),
      candidateId: readString(row.candidate_id),
      candidateName: readString(row.candidate_name, 'Unknown candidate'),
      recruiterName: readString(row.recruiter_name, 'Unknown recruiter'),
      decision: mapDecision(readString(row.decision)),
      decisionBy: readString(row.reviewer_name, 'Pending review'),
      reviewerRole: readString(row.reviewer_role),
      timestamp: formatDate(row.timestamp),
      comments: readString(row.comments),
      requisitionId: readString(row.requisition_id),
      targetClient: readString(row.target_client),
    }));
  },

  async getNotifications(): Promise<AppNotification[]> {
    const data = await request<{ notifications: ApiRecord[] }>('/api/v1/notifications?limit=500');
    return data.notifications.map((row) => ({
      id: readString(row.id),
      title: readString(row.title),
      message: readString(row.message, readString(row.body)),
      type: mapNotificationType(row.type),
      timestamp: formatDate(row.timestamp || row.created_at),
      isRead: Boolean(row.is_read),
      candidateId: readString(row.candidate_id) || undefined,
      candidateName: readString(row.candidate_name) || undefined,
      actorName: readString(row.actor_name, 'System'),
    }));
  },

  async markAllNotificationsRead(): Promise<void> {
    await request('/api/v1/notifications/read-all', { method: 'PATCH' });
  },

  async markNotificationRead(id: string): Promise<void> {
    await request(`/api/v1/notifications/${id}/read`, { method: 'PATCH' });
  },

  async getDuplicateAlerts(): Promise<DuplicateAlert[]> {
    const rows = await getAllPages<ApiRecord>('/api/v1/duplicates', 'duplicates');
    const recruiters = await request<ApiRecord[]>('/api/v1/users/recruiters');
    const names = new Map(recruiters.map((row) => [readString(row.id), readString(row.full_name)] as const));
    return rows.map((row) => ({
      id: readString(row.id),
      candidateName: readString(row.primary_candidate_name, readString(row.candidate_name, 'Candidate')),
      primaryCandidateId: readString(row.primary_candidate_id),
      duplicateCandidateId: readString(row.duplicate_candidate_id),
      duplicateField: mapDuplicateField(row.duplicate_field),
      matchedValue: readString(row.matched_value),
      recruiter1: names.get(readString(row.recruiter_id)) || 'Unassigned',
      recruiter2: names.get(readString(row.duplicate_recruiter_id)) || 'Unassigned',
      detectedDate: formatDate(row.detected_date),
      status: mapDuplicateStatus(row.status),
    }));
  },

  async scanDuplicates(): Promise<void> {
    await request('/api/v1/duplicates/scan', { method: 'POST' });
  },

  async resolveDuplicateAlert(id: string, action: 'Merged' | 'Dismissed'): Promise<void> {
    const endpoint = action === 'Merged' ? 'resolve' : 'dismiss';
    await request(`/api/v1/duplicates/${id}/${endpoint}`, {
      method: 'POST',
      body: JSON.stringify({}),
    });
  },

  async getResumeBlob(resumeId: string, preview = false): Promise<Blob> {
    return requestBlob(`/api/v1/resumes/${resumeId}/${preview ? 'preview' : 'download'}`);
  },

  async downloadResume(resumeId: string, fileName: string): Promise<void> {
    downloadBlob(await this.getResumeBlob(resumeId), fileName);
  },

  async downloadReport(): Promise<void> {
    downloadBlob(
      await requestBlob('/api/v1/reports/export/excel'),
      'kforcetech-candidate-report.xlsx',
    );
  },
};
