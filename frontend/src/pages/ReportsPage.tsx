import React, { useState } from 'react';
import { FileSpreadsheet, Download } from 'lucide-react';
import { api } from '../services/api';

export const ReportsPage: React.FC = () => {
  const [downloadingSheet, setDownloadingSheet] = useState<string | null>(null);

  const sheets = [{
    id: 'candidate_pipeline',
    title: 'Permission-scoped Candidate Pipeline (.xlsx)',
    desc: 'Export candidate records visible to your authenticated account.',
    sheetsCount: '1 Worksheet',
    size: 'Generated on download',
  }];

  const handleDownload = async (id: string) => {
    setDownloadingSheet(id);
    try {
      await api.downloadReport();
    } catch (error) {
      alert(error instanceof Error ? error.message : 'Report export failed.');
    } finally {
      setDownloadingSheet(null);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-2xs">
        <div className="flex items-center gap-2">
          <FileSpreadsheet className="w-5 h-5 text-emerald-600" />
          <h1 className="text-lg font-bold text-slate-900">Candidate Reports</h1>
        </div>
        <p className="text-xs text-slate-500 mt-1">
          Download a server-generated workbook containing candidate records permitted for your account.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {sheets.map((s) => (
          <div key={s.id} className="p-5 rounded-xl border border-slate-200 bg-white shadow-2xs flex flex-col justify-between space-y-4">
            <div className="space-y-2">
              <div className="flex items-start justify-between gap-2">
                <h3 className="text-sm font-bold text-slate-900">{s.title}</h3>
                <span className="px-2 py-0.5 rounded text-[10px] font-mono bg-emerald-50 text-emerald-700 border border-emerald-200 shrink-0">
                  {s.sheetsCount}
                </span>
              </div>
              <p className="text-xs text-slate-600">{s.desc}</p>
            </div>

            <div className="pt-3 border-t border-slate-100 flex items-center justify-between">
              <span className="text-[11px] font-mono text-slate-400">{s.size} • XLSX Format</span>
              <button
                onClick={() => handleDownload(s.id)}
                disabled={downloadingSheet === s.id}
                className="px-3.5 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold shadow-2xs transition flex items-center gap-1.5 disabled:opacity-50"
              >
                {downloadingSheet === s.id ? (
                  <span>Generating Workbook...</span>
                ) : (
                  <>
                    <Download className="w-3.5 h-3.5" />
                    <span>Download Report</span>
                  </>
                )}
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
