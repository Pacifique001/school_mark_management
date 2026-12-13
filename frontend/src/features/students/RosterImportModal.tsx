import React, { useState } from 'react';
import { Upload, X, AlertCircle, CheckCircle2, FileSpreadsheet, Download } from 'lucide-react';
import { API_BASE_URL, getStoredToken } from '@/lib/api';

interface RosterImportModalProps {
  isOpen: boolean;
  onClose: () => void;
  classId: number | null;
  classSectionName: string;
  onImportSuccess?: () => void;
}

export const RosterImportModal: React.FC<RosterImportModalProps> = ({
  isOpen,
  onClose,
  classId,
  classSectionName,
  onImportSuccess,
}) => {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [isProcessing, setIsProcessing] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [report, setReport] = useState<{
    total_processed: number;
    created_students: number;
    existing_students: number;
    enrolled_students: number;
    errors: string[];
  } | null>(null);

  if (!isOpen) return null;

  const handleDownloadTemplate = async () => {
    setErrorMsg(null);
    try {
      const token = getStoredToken();
      const res = await fetch(`${API_BASE_URL}/imports/students-template`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (!res.ok) throw new Error('Failed to download Excel template');
      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'ttc_save_student_roster_template.xlsx';
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
    } catch (err: any) {
      setErrorMsg(err.message || 'Could not download template');
    }
  };

  const handleImport = async () => {
    if (!selectedFile) {
      setErrorMsg('Please select an Excel (.xlsx) or CSV (.csv) file first.');
      return;
    }
    setIsProcessing(true);
    setErrorMsg(null);
    setReport(null);

    try {
      const token = getStoredToken();
      const formData = new FormData();
      formData.append('file', selectedFile);
      if (classId) {
        formData.append('class_id', String(classId));
      }

      const res = await fetch(`${API_BASE_URL}/imports/students-excel`, {
        method: 'POST',
        headers: token ? { Authorization: `Bearer ${token}` } : {},
        body: formData,
      });

      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || 'Import failed');
      }

      setReport(data);
      if (onImportSuccess) {
        onImportSuccess();
      }
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to upload and process roster file');
    } finally {
      setIsProcessing(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4">
      <div className="bg-white rounded-xl shadow-2xl border border-slate-200 w-full max-w-2xl overflow-hidden">
        <div className="p-4 px-6 border-b border-slate-200 bg-slate-50 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <FileSpreadsheet className="w-5 h-5 text-emerald-700" />
            <h3 className="font-bold text-slate-800 text-base">
              Import Excel / CSV Roster {classSectionName ? `— ${classSectionName}` : ''}
            </h3>
          </div>
          <button onClick={onClose} className="p-1 rounded-md text-slate-400 hover:text-slate-600">
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-6 space-y-4">
          <div className="text-xs text-slate-600 bg-slate-50 p-3 rounded-lg border border-slate-200 flex items-center justify-between gap-3">
            <div>
              <span className="font-semibold text-slate-800">Aligned Columns:</span>{' '}
              <span className="font-mono">AdmissionNo, FullName, Gender (M/F), DateOfBirth, Phone, GuardianName, GuardianPhone</span>
            </div>
            <button
              type="button"
              onClick={handleDownloadTemplate}
              className="shrink-0 flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-white border border-slate-300 hover:bg-slate-100 text-slate-700 font-semibold text-xs"
            >
              <Download className="w-3.5 h-3.5 text-emerald-700" />
              <span>Excel Template</span>
            </button>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase text-slate-700 mb-2">
              Upload Excel (.xlsx) or CSV (.csv) File
            </label>
            <input
              type="file"
              accept=".xlsx,.xlsm,.csv"
              onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
              className="block w-full text-xs text-slate-700 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-emerald-50 file:text-emerald-800 hover:file:bg-emerald-100 border border-slate-300 rounded-lg p-1.5"
            />
            {selectedFile && (
              <div className="text-xs text-emerald-700 font-medium mt-1">
                Selected: {selectedFile.name} ({Math.round(selectedFile.size / 1024)} KB)
              </div>
            )}
          </div>

          {errorMsg && (
            <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-xs text-red-700 flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{errorMsg}</span>
            </div>
          )}

          {report && (
            <div className="p-4 rounded-lg border bg-slate-50 border-slate-200 space-y-2">
              <div className="flex items-center gap-2 text-sm font-bold text-slate-800">
                {report.errors.length === 0 ? (
                  <CheckCircle2 className="w-5 h-5 text-emerald-600" />
                ) : (
                  <AlertCircle className="w-5 h-5 text-amber-600" />
                )}
                <span>
                  Processed {report.total_processed} rows • Created: {report.created_students} • Existing: {report.existing_students} • Enrolled: {report.enrolled_students}
                </span>
              </div>
              {report.errors.length > 0 && (
                <div className="text-xs text-red-600 space-y-1 max-h-32 overflow-y-auto pt-2 border-t border-slate-200">
                  {report.errors.map((err, i) => (
                    <div key={i}>• {err}</div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        <div className="p-4 px-6 border-t border-slate-200 bg-slate-50 flex justify-end gap-3">
          <button
            onClick={onClose}
            className="px-4 py-2 text-xs font-semibold text-slate-600 hover:text-slate-800"
          >
            Close
          </button>
          <button
            onClick={handleImport}
            disabled={isProcessing || !selectedFile}
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-xs transition-colors disabled:opacity-50"
          >
            <Upload className="w-4 h-4" />
            <span>{isProcessing ? 'Importing...' : 'Upload & Import Roster'}</span>
          </button>
        </div>
      </div>
    </div>
  );
};
