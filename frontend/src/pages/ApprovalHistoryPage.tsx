import React, { useState, useEffect, useMemo } from 'react';
import { api } from '../services/api';
import { ApprovalHistoryRecord } from '../types';
import { StatusBadge } from '../components/common/Badge';
import { useAuth } from '../context/AuthContext';
import {
  History,
  Search,
  Filter,
  CheckCircle2,
  XCircle,
  RefreshCw,
  Building,
  Calendar,
  UserCheck,
  ShieldCheck,
  FileText
} from 'lucide-react';

interface ApprovalHistoryPageProps {
  onNavigateCandidateDetail?: (candidateId: string) => void;
}

export const ApprovalHistoryPage: React.FC<ApprovalHistoryPageProps> = ({
  onNavigateCandidateDetail,
}) => {
  const { liveRevision } = useAuth();
  const [history, setHistory] = useState<ApprovalHistoryRecord[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [decisionFilter, setDecisionFilter] = useState('ALL');

  useEffect(() => {
    const fetchData = async () => {
      setIsLoading(true);
      try {
        const records = await api.getApprovalHistory();
        setHistory(records);
      } finally {
        setIsLoading(false);
      }
    };
    fetchData();
  }, [liveRevision]);

  const filteredHistory = useMemo(() => {
    return history.filter((record) => {
      const matchesSearch =
        record.candidateName.toLowerCase().includes(searchQuery.toLowerCase()) ||
        record.recruiterName.toLowerCase().includes(searchQuery.toLowerCase()) ||
        record.targetClient.toLowerCase().includes(searchQuery.toLowerCase()) ||
        record.requisitionId.toLowerCase().includes(searchQuery.toLowerCase());

      const matchesDecision =
        decisionFilter === 'ALL' || record.decision === decisionFilter;

      return matchesSearch && matchesDecision;
    });
  }, [history, searchQuery, decisionFilter]);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-2xs flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <History className="w-5 h-5 text-blue-600" />
            <h1 className="text-lg font-bold text-slate-900">Enterprise Approval Audit Log</h1>
            <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-blue-50 text-blue-700 border border-blue-200">
              {filteredHistory.length} Recorded Decisions
            </span>
          </div>
          <p className="text-xs text-slate-500 mt-0.5">
            Immutable chronological audit trail of all candidate resume reviews, approval authorizations, and rejections
          </p>
        </div>

        {/* Filter & Search */}
        <div className="flex flex-wrap items-center gap-2.5">
          <div className="relative">
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              placeholder="Search candidate, recruiter, client..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pl-8 pr-3 py-1.5 text-xs bg-white rounded-lg border border-slate-300 focus:outline-hidden focus:ring-1 focus:ring-blue-500 w-56"
            />
          </div>

          <select
            value={decisionFilter}
            onChange={(e) => setDecisionFilter(e.target.value)}
            className="py-1.5 px-2.5 text-xs bg-white rounded-lg border border-slate-300 text-slate-800 font-medium focus:outline-hidden focus:ring-1 focus:ring-blue-500"
          >
            <option value="ALL">All Decisions</option>
            <option value="Approved">Approved</option>
            <option value="Rejected">Rejected</option>
            <option value="Changes Requested">Changes Requested</option>
          </select>
        </div>
      </div>

      {/* History Timeline / Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-2xs overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="bg-slate-100/80 border-b border-slate-200 text-slate-600 font-semibold uppercase text-[11px] tracking-wider">
                <th className="py-3 px-4">Decision</th>
                <th className="py-3 px-4">Candidate Name</th>
                <th className="py-3 px-4">Target Client & Requisition</th>
                <th className="py-3 px-4">Recruiter</th>
                <th className="py-3 px-4">Decision Maker</th>
                <th className="py-3 px-4">Reviewer Comments & Feedback</th>
                <th className="py-3 px-4 text-right">Timestamp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-slate-700">
              {isLoading ? (
                <tr>
                  <td colSpan={7} className="py-8 text-center text-slate-500">
                    Loading approval history records...
                  </td>
                </tr>
              ) : filteredHistory.length === 0 ? (
                <tr>
                  <td colSpan={7} className="py-12 text-center text-slate-500">
                    No approval records found matching your filter criteria.
                  </td>
                </tr>
              ) : (
                filteredHistory.map((rec) => (
                  <tr key={rec.id} className="hover:bg-slate-50 transition">
                    <td className="py-3 px-4 whitespace-nowrap">
                      <StatusBadge status={rec.decision} size="sm" />
                    </td>

                    <td className="py-3 px-4 font-semibold text-slate-900">
                      {rec.candidateName}
                    </td>

                    <td className="py-3 px-4">
                      <div className="font-medium text-slate-800">{rec.targetClient}</div>
                      <div className="text-[10px] font-mono text-slate-400">{rec.requisitionId}</div>
                    </td>

                    <td className="py-3 px-4 font-medium text-slate-700">
                      {rec.recruiterName}
                    </td>

                    <td className="py-3 px-4 whitespace-nowrap">
                      <div className="font-semibold text-slate-900">{rec.decisionBy}</div>
                      <div className="text-[10px] text-blue-600 font-medium">{rec.reviewerRole}</div>
                    </td>

                    <td className="py-3 px-4 max-w-sm">
                      <p className="text-slate-600 italic line-clamp-2">"{rec.comments}"</p>
                    </td>

                    <td className="py-3 px-4 text-right whitespace-nowrap font-mono text-[11px] text-slate-500">
                      {rec.timestamp}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
