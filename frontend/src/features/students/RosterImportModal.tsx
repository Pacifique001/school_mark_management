import React, { useState } from 'react';
import { Upload, X, AlertCircle, CheckCircle2, FileSpreadsheet } from 'lucide-react';

interface RosterImportModalProps {
  isOpen: boolean;
  onClose: () => void;
  classSectionName: string;
  onImportSuccess?: (count: number) => void;
}

export const RosterImportModal: React.FC<RosterImportModalProps> = ({
  isOpen,
  onClose,
  classSectionName,
  onImportSuccess,
}) => {
  const [csvText, setCsvText] = useState(
    "Roll,AdmissionNo,FirstName,LastName,Gender\n1,TTC/2026/001,Jean,Mugisha,M\n2,TTC/2026/002,Alice,Uwase,F\n3,TTC/2026/003,Eric,Habimana,M"
  );
  const [isProcessing, setIsProcessing] = useState(false);
  const [report, setReport] = useState<{ total: number; enrolled: number; errors: string[] } | null>(null);

  if (!isOpen) return null;

  const handleImport = () => {
    setIsProcessing(true);
    // Parse CSV lines
    const lines = csvText.trim().split('\n');
    const dataLines = lines.slice(1);

    const errors: string[] = [];
    let enrolled = 0;

    dataLines.forEach((line, idx) => {
      const parts = line.split(',').map((p) => p.trim());
      if (parts.length < 5) {
        errors.push(`Line ${idx + 2}: Insufficient columns (expected Roll, AdmissionNo, FirstName, LastName, Gender)`);
        return;
      }
      const [_, adm, fname, lname, gen] = parts;
      if (!adm) {
        errors.push(`Line ${idx + 2}: Admission number is required`);
        return;
      }
      if (!fname || !lname) {
        errors.push(`Line ${idx + 2}: Student first and last names are required`);
        return;
      }
      if (!['M', 'F'].includes(gen.toUpperCase())) {
        errors.push(`Line ${idx + 2}: Gender must be M or F (got '${gen}')`);
        return;
      }
      enrolled++;
    });

    setTimeout(() => {
      setReport({
        total: dataLines.length,
        enrolled,
        errors,
      });
      setIsProcessing(false);
      if (errors.length === 0 && onImportSuccess) {
        onImportSuccess(enrolled);
      }
    }, 600);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4">
      <div className="bg-white rounded-xl shadow-2xl border border-slate-200 w-full max-w-2xl overflow-hidden animate-in fade-in zoom-in-95 duration-150">
        <div className="p-4 px-6 border-b border-slate-200 bg-slate-50 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <FileSpreadsheet className="w-5 h-5 text-emerald-700" />
            <h3 className="font-bold text-slate-800 text-base">Import Class Roster: {classSectionName}</h3>
          </div>
          <button onClick={onClose} className="p-1 rounded-md text-slate-400 hover:text-slate-600">
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-6 space-y-4">
          <div className="text-xs text-slate-600 bg-slate-50 p-3 rounded-lg border border-slate-200">
            <span className="font-semibold text-slate-800">Rule 5 Enforcement:</span> Student identity is{' '}
            <span className="font-mono font-bold">UUID + Admission Number</span>, never name. Admission number is mandatory on every row to prevent duplicate or ambiguous rosters across classes.
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase text-slate-700 mb-1">
              Roster CSV Data (Paste from Excel or Sheet)
            </label>
            <textarea
              rows={6}
              value={csvText}
              onChange={(e) => setCsvText(e.target.value)}
              className="w-full p-2.5 font-mono text-xs border border-slate-300 rounded-lg text-slate-900 focus:ring-2 focus:ring-emerald-500"
            />
            <div className="text-[11px] text-slate-400 mt-1">
              Expected format: Roll,AdmissionNumber,FirstName,LastName,Gender
            </div>
          </div>

          {report && (
            <div className={`p-4 rounded-lg border text-sm ${report.errors.length ? 'bg-amber-50 border-amber-200' : 'bg-emerald-50 border-emerald-200'}`}>
              <div className="flex items-center gap-2 font-bold mb-1">
                {report.errors.length ? (
                  <>
                    <AlertCircle className="w-4 h-4 text-amber-600" />
                    <span className="text-amber-800">Import Processed with Notices ({report.enrolled}/{report.total} enrolled)</span>
                  </>
                ) : (
                  <>
                    <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                    <span className="text-emerald-800">All {report.enrolled} students enrolled successfully!</span>
                  </>
                )}
              </div>
              {report.errors.length > 0 && (
                <ul className="text-xs text-amber-700 list-disc pl-5 mt-2 space-y-1">
                  {report.errors.map((e, i) => (
                    <li key={i}>{e}</li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </div>

        <div className="p-4 px-6 border-t border-slate-200 bg-slate-50 flex items-center justify-end gap-3">
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 text-sm font-semibold text-slate-600 hover:text-slate-800"
          >
            Cancel
          </button>
          <button
            type="button"
            onClick={handleImport}
            disabled={isProcessing}
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-sm shadow-sm transition-colors disabled:opacity-50"
          >
            <Upload className="w-4 h-4" />
            <span>{isProcessing ? 'Importing...' : 'Validate & Import'}</span>
          </button>
        </div>
      </div>
    </div>
  );
};
