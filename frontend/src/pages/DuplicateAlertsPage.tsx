import React, { useState, useEffect, useCallback } from 'react';
import { api } from '../services/api';
import { DuplicateAlert } from '../types';
import { ShieldAlert } from 'lucide-react';

export const DuplicateAlertsPage: React.FC = () => {
  const [alerts, setAlerts] = useState<DuplicateAlert[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isScanning, setIsScanning] = useState(false);
  const [resolvingId, setResolvingId] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState('');

  const fetchAlerts = useCallback(() => api.getDuplicateAlerts(), []);

  useEffect(() => {
    let isMounted = true;
    fetchAlerts()
      .then((loadedAlerts) => {
        if (isMounted) {
          setAlerts(loadedAlerts);
          setErrorMessage('');
        }
      })
      .catch((error: unknown) => {
        if (isMounted) {
          setErrorMessage(error instanceof Error ? error.message : 'Unable to load duplicate alerts.');
        }
      })
      .finally(() => {
        if (isMounted) setIsLoading(false);
      });

    return () => {
      isMounted = false;
    };
  }, [fetchAlerts]);

  const handleResolve = async (id: string, action: 'Merged' | 'Dismissed') => {
    setResolvingId(id);
    setIsLoading(true);
    try {
      await api.resolveDuplicateAlert(id, action);
      setAlerts(await fetchAlerts());
      setErrorMessage('');
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : 'Unable to resolve duplicate alert.');
    } finally {
      setIsLoading(false);
      setResolvingId(null);
    }
  };

  const handleScan = async () => {
    setIsScanning(true);
    setIsLoading(true);
    try {
      await api.scanDuplicates();
      setAlerts(await fetchAlerts());
      setErrorMessage('');
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : 'Unable to scan for duplicates.');
    } finally {
      setIsLoading(false);
      setIsScanning(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-2xs">
        <div className="flex items-center gap-2">
          <ShieldAlert className="w-5 h-5 text-rose-600" />
          <h1 className="text-lg font-bold text-slate-900">Duplicate Candidate & Profile Authenticity Radar</h1>
          <span className="px-2 py-0.5 rounded-full text-xs font-bold bg-rose-50 text-rose-700 border border-rose-200">
            {alerts.filter((a) => a.status === 'Pending Review').length} Action Items
          </span>
        </div>
        <button
          onClick={handleScan}
          disabled={isScanning}
          className="mt-3 px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold disabled:opacity-50"
        >
          {isScanning ? 'Scanning…' : 'Scan Candidates'}
        </button>
        <p className="text-xs text-slate-500 mt-1">
          Automated cross-recruiter deduplication engine detecting overlapping passport foils, identical LinkedIn reachability profiles, and dual submissions across the 20 recruiter desks
        </p>
      </div>

      {/* Duplicate Alerts List */}
      {errorMessage && (
        <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-xs text-rose-700" role="alert">
          {errorMessage}
        </div>
      )}
      {isLoading ? (
        <div className="p-8 text-center text-xs text-slate-500">Loading duplicate alerts...</div>
      ) : (
      <div className="space-y-4">
        {alerts.map((alert) => {
          const isPending = alert.status === 'Pending Review';

          return (
            <div
              key={alert.id}
              className={`p-5 rounded-xl border bg-white shadow-2xs space-y-4 ${
                isPending ? 'border-rose-200' : 'border-slate-200'
              }`}
            >
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-slate-100 pb-3">
                <div className="flex items-center gap-2">
                  <span className="font-bold text-slate-900 text-sm">{alert.candidateName}</span>
                  <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-rose-100 text-rose-800">
                    Conflict Field: {alert.duplicateField}
                  </span>
                </div>
                <span className="text-xs font-mono text-slate-400">
                  Detected on {alert.detectedDate}
                </span>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
                <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                  <span className="font-semibold text-slate-500 block text-[10px] uppercase">
                    Desk Submission 1
                  </span>
                  <strong className="text-slate-900 block text-xs mt-0.5">{alert.recruiter1}</strong>
                  <span className="text-slate-500 font-mono text-[11px] block mt-1">
                    Record ID: {alert.primaryCandidateId}
                  </span>
                </div>

                <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                  <span className="font-semibold text-slate-500 block text-[10px] uppercase">
                    Desk Submission 2 (Conflicting)
                  </span>
                  <strong className="text-slate-900 block text-xs mt-0.5">{alert.recruiter2}</strong>
                  <span className="text-slate-500 font-mono text-[11px] block mt-1">
                    Record ID: {alert.duplicateCandidateId}
                  </span>
                </div>
              </div>

              <div className="p-2.5 rounded-lg bg-amber-50 text-amber-900 border border-amber-200 text-xs">
                Matched Duplicate Value: <strong className="font-mono">{alert.matchedValue}</strong>
              </div>

              <div className="flex items-center justify-between pt-2">
                <span className="text-xs font-semibold text-slate-700">
                  Status:{' '}
                  <span className={isPending ? 'text-rose-600' : 'text-emerald-700'}>
                    {alert.status}
                  </span>
                </span>

                {isPending && (
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => handleResolve(alert.id, 'Dismissed')}
                      disabled={resolvingId === alert.id}
                      className="px-3 py-1.5 rounded-lg border border-slate-300 text-slate-700 hover:bg-slate-50 text-xs font-semibold"
                    >
                      Dismiss False Positive
                    </button>
                    <button
                      onClick={() => handleResolve(alert.id, 'Merged')}
                      disabled={resolvingId === alert.id}
                      className="px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold"
                    >
                      Merge Candidate Records
                    </button>
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>
      )}
    </div>
  );
};
