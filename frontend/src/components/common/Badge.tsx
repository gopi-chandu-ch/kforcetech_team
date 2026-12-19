import React from 'react';
import { CandidateStatus, H1BStatus, StampingStatus } from '../../types';
import { CheckCircle2, Clock, AlertCircle, RefreshCw, ShieldCheck, AlertTriangle } from 'lucide-react';

interface StatusBadgeProps {
  status: CandidateStatus;
  size?: 'sm' | 'md';
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status, size = 'md' }) => {
  const sizeClasses = size === 'sm' ? 'px-2 py-0.5 text-xs' : 'px-2.5 py-1 text-xs font-medium';

  switch (status) {
    case 'Approved':
      return (
        <span className={`inline-flex items-center gap-1.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200/80 ${sizeClasses}`}>
          <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 shrink-0" />
          <span>Approved</span>
        </span>
      );
    case 'Pending Approval':
      return (
        <span className={`inline-flex items-center gap-1.5 rounded-full bg-amber-50 text-amber-700 border border-amber-200/80 ${sizeClasses}`}>
          <Clock className="w-3.5 h-3.5 text-amber-600 shrink-0 animate-pulse" />
          <span>Pending Approval</span>
        </span>
      );
    case 'Rejected':
      return (
        <span className={`inline-flex items-center gap-1.5 rounded-full bg-rose-50 text-rose-700 border border-rose-200/80 ${sizeClasses}`}>
          <AlertCircle className="w-3.5 h-3.5 text-rose-600 shrink-0" />
          <span>Rejected</span>
        </span>
      );
    case 'Changes Requested':
      return (
        <span className={`inline-flex items-center gap-1.5 rounded-full bg-purple-50 text-purple-700 border border-purple-200/80 ${sizeClasses}`}>
          <RefreshCw className="w-3.5 h-3.5 text-purple-600 shrink-0" />
          <span>Changes Requested</span>
        </span>
      );
    default:
      return (
        <span className={`inline-flex items-center gap-1.5 rounded-full bg-slate-100 text-slate-700 border border-slate-200 ${sizeClasses}`}>
          {status}
        </span>
      );
  }
};

export const H1BBadge: React.FC<{ status: H1BStatus; size?: 'sm' | 'md' }> = ({ status, size = 'md' }) => {
  const sizeClasses = size === 'sm' ? 'px-2 py-0.5 text-[11px]' : 'px-2.5 py-1 text-xs';

  if (status === 'H-1B Active & Stamped') {
    return (
      <span className={`inline-flex items-center gap-1 rounded-md bg-blue-50 text-blue-700 border border-blue-200 font-medium ${sizeClasses}`}>
        <ShieldCheck className="w-3.5 h-3.5 text-blue-600" />
        <span>H-1B Active & Stamped</span>
      </span>
    );
  }

  if (status === 'H-1B Active, Stamping Required') {
    return (
      <span className={`inline-flex items-center gap-1 rounded-md bg-sky-50 text-sky-700 border border-sky-200 font-medium ${sizeClasses}`}>
        <Clock className="w-3.5 h-3.5 text-sky-600" />
        <span>H-1B Active (Stamp Req)</span>
      </span>
    );
  }

  if (status === 'Outdated H-1B') {
    return (
      <span className={`inline-flex items-center gap-1 rounded-md bg-red-50 text-red-700 border border-red-200 font-medium ${sizeClasses}`}>
        <AlertTriangle className="w-3.5 h-3.5 text-red-600" />
        <span>Outdated H-1B</span>
      </span>
    );
  }

  return (
    <span className={`inline-flex items-center gap-1 rounded-md bg-slate-100 text-slate-700 border border-slate-200 ${sizeClasses}`}>
      <span>{status}</span>
    </span>
  );
};

export const StampingBadge: React.FC<{ status: StampingStatus; size?: 'sm' | 'md' }> = ({ status, size = 'sm' }) => {
  const sizeClasses = size === 'sm' ? 'px-2 py-0.5 text-[11px]' : 'px-2.5 py-1 text-xs';

  if (status === 'Valid Stamp Foil') {
    return (
      <span className={`inline-flex items-center gap-1 rounded bg-teal-50 text-teal-700 border border-teal-200 ${sizeClasses}`}>
        <span className="w-1.5 h-1.5 rounded-full bg-teal-500"></span>
        <span>Valid Foil</span>
      </span>
    );
  }

  if (status === 'Drop-box Eligible') {
    return (
      <span className={`inline-flex items-center gap-1 rounded bg-indigo-50 text-indigo-700 border border-indigo-200 ${sizeClasses}`}>
        <span className="w-1.5 h-1.5 rounded-full bg-indigo-500"></span>
        <span>Drop-box Ready</span>
      </span>
    );
  }

  return (
    <span className={`inline-flex items-center gap-1 rounded bg-slate-50 text-slate-600 border border-slate-200 ${sizeClasses}`}>
      <span className="w-1.5 h-1.5 rounded-full bg-slate-400"></span>
      <span>{status}</span>
    </span>
  );
};
