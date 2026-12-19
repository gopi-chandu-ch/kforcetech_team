import React from 'react';
import { AlertCircle, CheckCircle2, RefreshCw } from 'lucide-react';
import { CandidateStatus } from '../../types';

interface ConfirmDialogProps {
  isOpen: boolean;
  decision: CandidateStatus;
  candidateName: string;
  comments: string;
  onConfirm: () => void;
  onCancel: () => void;
  isLoading?: boolean;
}

export const ConfirmDialog: React.FC<ConfirmDialogProps> = ({
  isOpen,
  decision,
  candidateName,
  comments,
  onConfirm,
  onCancel,
  isLoading = false,
}) => {
  if (!isOpen) return null;

  const isApproved = decision === 'Approved';
  const isRejected = decision === 'Rejected';
  const isChanges = decision === 'Changes Requested';

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-xs transition-opacity" onClick={onCancel} />

      <div className="flex min-h-full items-center justify-center p-4 text-center">
        <div className="relative transform overflow-hidden rounded-2xl bg-white text-left shadow-2xl transition-all w-full max-w-lg border border-slate-200 p-6 animate-in fade-in zoom-in-95 duration-150">
          <div className="flex items-start gap-4">
            <div
              className={`p-3 rounded-xl shrink-0 ${
                isApproved
                  ? 'bg-emerald-100 text-emerald-700'
                  : isRejected
                  ? 'bg-rose-100 text-rose-700'
                  : 'bg-purple-100 text-purple-700'
              }`}
            >
              {isApproved && <CheckCircle2 className="w-6 h-6" />}
              {isRejected && <AlertCircle className="w-6 h-6" />}
              {isChanges && <RefreshCw className="w-6 h-6" />}
            </div>

            <div className="flex-1">
              <h3 className="text-base font-bold text-slate-900">
                Confirm {decision} Decision
              </h3>
              <p className="text-xs text-slate-600 mt-1 leading-relaxed">
                You are about to record the decision <strong className="font-semibold text-slate-900">{decision}</strong> for candidate <strong className="font-semibold text-slate-900">{candidateName}</strong>.
              </p>

              {comments && (
                <div className="mt-3 p-3 rounded-lg bg-slate-50 border border-slate-200 text-xs text-slate-700">
                  <span className="font-semibold block text-slate-500 text-[10px] uppercase mb-1">
                    Recorded Reviewer Feedback:
                  </span>
                  <p className="italic">"{comments}"</p>
                </div>
              )}

              <p className="text-[11px] text-slate-400 mt-3">
                This action will update the recruiter's candidate pipeline, log in the audit trail, and notify the recruiter in real-time.
              </p>
            </div>
          </div>

          <div className="mt-6 flex items-center justify-end gap-3 pt-4 border-t border-slate-100">
            <button
              onClick={onCancel}
              disabled={isLoading}
              className="px-4 py-2 text-xs font-semibold text-slate-700 bg-slate-100 hover:bg-slate-200 rounded-lg transition"
            >
              Cancel
            </button>
            <button
              onClick={onConfirm}
              disabled={isLoading}
              className={`px-4 py-2 text-xs font-semibold text-white rounded-lg shadow-sm transition flex items-center gap-1.5 ${
                isApproved
                  ? 'bg-emerald-600 hover:bg-emerald-700'
                  : isRejected
                  ? 'bg-rose-600 hover:bg-rose-700'
                  : 'bg-purple-600 hover:bg-purple-700'
              }`}
            >
              {isLoading ? (
                <span>Recording...</span>
              ) : (
                <span>Confirm & Record Decision</span>
              )}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
