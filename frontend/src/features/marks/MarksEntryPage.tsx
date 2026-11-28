import React, { useState } from 'react';
import { PageHeader } from '@/components/common/PageHeader';
import { AssessmentWorkflowBadge } from './AssessmentWorkflowBadge';
import { useAuth } from '@/features/auth/AuthContext';
import {
  Save,
  Send,
  CheckCircle2,
  RotateCcw,
  AlertTriangle,
  Lock,
  Unlock,
  Calculator,
} from 'lucide-react';

interface StudentMark {
  roll: number;
  admissionNo: string;
  name: string;
  enteredValue: string;
  flag: 'PRESENT' | 'ABSENT' | 'EXCUSED' | 'EXEMPT' | 'MALPRACTICE';
  remarks?: string;
  hasWarning?: boolean;
}

export const MarksEntryPage: React.FC = () => {
  const { hasPermission, hasRole } = useAuth();

  const [selectedClass, setSelectedClass] = useState('1 MSE A');
  const [selectedPeriod, setSelectedPeriod] = useState('PR2');
  const [selectedSubject, setSelectedSubject] = useState('MAT');

  const [workflowState, setWorkflowState] = useState<'DRAFT' | 'SUBMITTED' | 'VERIFIED' | 'APPROVED' | 'PUBLISHED'>('DRAFT');
  const [saveSuccess, setSaveSuccess] = useState(false);
  const [reopenReason, setReopenReason] = useState('');
  const [isReopenModalOpen, setIsReopenModalOpen] = useState(false);

  // Subject definition for MAT in 1 MSE A: max 70
  const maxMark = selectedSubject === 'ENT' || selectedSubject === 'GS' || selectedSubject === 'ECE' ? 10 : (selectedSubject === 'ENG' || selectedSubject === 'KIN' || selectedSubject === 'FRE' || selectedSubject === 'ICT' ? 20 : (selectedSubject === 'FOE' ? 50 : 70));
  const entryMax = selectedSubject === 'BIO' ? 30 : null;

  const [marks, setMarks] = useState<StudentMark[]>([
    { roll: 1, admissionNo: 'TTC/2026/001', name: 'UWASE Alice', enteredValue: '62.5', flag: 'PRESENT' },
    { roll: 2, admissionNo: 'TTC/2026/002', name: 'MUGISHA Jean de Dieu', enteredValue: '58.0', flag: 'PRESENT' },
    { roll: 3, admissionNo: 'TTC/2026/003', name: 'HABIMANA Eric', enteredValue: '49,5', flag: 'PRESENT', hasWarning: true },
    { roll: 4, admissionNo: 'TTC/2026/004', name: 'INGABIRE Marie Claire', enteredValue: '67.0', flag: 'PRESENT' },
    { roll: 5, admissionNo: 'TTC/2026/005', name: 'KWIZERA Patrick', enteredValue: '', flag: 'ABSENT' },
    { roll: 6, admissionNo: 'TTC/2026/006', name: 'MANZI Kevin', enteredValue: '42.0', flag: 'PRESENT' },
    { roll: 7, admissionNo: 'TTC/2026/007', name: 'MUKESHIMANA Diane', enteredValue: '55.5', flag: 'PRESENT' },
    { roll: 8, admissionNo: 'TTC/2026/008', name: 'MUTUYIMANA Chantal', enteredValue: '61.0', flag: 'PRESENT' },
    { roll: 9, admissionNo: 'TTC/2026/009', name: 'NDAYISHIMIYE Claude', enteredValue: '38.0', flag: 'PRESENT' },
    { roll: 10, admissionNo: 'TTC/2026/010', name: 'NIYOMUGABO Olivier', enteredValue: '52.0', flag: 'PRESENT' },
  ]);

  const handleMarkChange = (index: number, val: string) => {
    const updated = [...marks];
    const hadComma = val.includes(',');
    updated[index].enteredValue = val;
    updated[index].hasWarning = hadComma;
    setMarks(updated);
  };

  const handleFlagChange = (index: number, flag: any) => {
    const updated = [...marks];
    updated[index].flag = flag;
    if (flag === 'ABSENT' || flag === 'EXCUSED') {
      updated[index].enteredValue = '';
    }
    setMarks(updated);
  };

  const isLocked = workflowState !== 'DRAFT';

  const validateScore = (val: string): { isValid: boolean; error?: string } => {
    if (!val || val.trim() === '') return { isValid: true };
    const num = parseFloat(val.replace(',', '.'));
    if (isNaN(num)) return { isValid: false, error: 'Invalid number' };
    if (num < 0) return { isValid: false, error: 'Negative not allowed' };
    const limit = entryMax ?? maxMark;
    if (num > limit) return { isValid: false, error: `Exceeds max of ${limit}` };
    return { isValid: true };
  };

  const handleSave = () => {
    setSaveSuccess(true);
    setTimeout(() => setSaveSuccess(false), 2500);
  };

  const handleSubmitToDos = () => {
    setWorkflowState('SUBMITTED');
  };

  const handleVerify = () => {
    setWorkflowState('VERIFIED');
  };

  const handleReturn = () => {
    setWorkflowState('DRAFT');
  };

  const handleReopen = () => {
    if (!reopenReason.trim()) return;
    setWorkflowState('DRAFT');
    setIsReopenModalOpen(false);
    setReopenReason('');
  };

  return (
    <div>
      <PageHeader
        title="Continuous Assessment Marks Entry"
        description="Record and verify student marks with instant score boundary checks and workflow states."
      />

      {/* Selectors & Scope Bar */}
      <div className="bg-white p-4 rounded-xl shadow-xs border border-slate-200 mb-6 grid grid-cols-1 md:grid-cols-4 gap-4 items-center">
        <div>
          <label className="block text-xs font-semibold text-slate-500 uppercase mb-1">Class Section</label>
          <select
            value={selectedClass}
            onChange={(e) => setSelectedClass(e.target.value)}
            className="w-full text-sm font-semibold p-2 border border-slate-300 rounded-lg text-slate-800 bg-white"
          >
            <option value="1 MSE A">1 MSE A (Mathematics - Science)</option>
            <option value="1 MSE B">1 MSE B</option>
            <option value="1 ECDLPE A">1 ECDLPE A</option>
            <option value="1 SSLE A">1 SSLE A</option>
            <option value="2 SME A">2 SME A</option>
            <option value="3 SME A">3 SME A</option>
          </select>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-500 uppercase mb-1">Assessment Period</label>
          <select
            value={selectedPeriod}
            onChange={(e) => setSelectedPeriod(e.target.value)}
            className="w-full text-sm font-semibold p-2 border border-slate-300 rounded-lg text-slate-800 bg-white"
          >
            <option value="PR1">Periodic Report 1 (Oct)</option>
            <option value="PR2">Periodic Report 2 (Nov)</option>
            <option value="PR3">Periodic Report 3 (Dec)</option>
          </select>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-500 uppercase mb-1">Subject</label>
          <select
            value={selectedSubject}
            onChange={(e) => setSelectedSubject(e.target.value)}
            className="w-full text-sm font-semibold p-2 border border-slate-300 rounded-lg text-slate-800 bg-white"
          >
            <option value="MAT">MAT — Mathematics (/70)</option>
            <option value="PHY">PHY — Physics (/70)</option>
            <option value="CHE">CHE — Chemistry (/70)</option>
            <option value="BIO">BIO — Biology (/70, scale /30)</option>
            <option value="ENG">ENG — English (/20)</option>
            <option value="KIN">KIN — Kinyarwanda (/20)</option>
            <option value="FOE">FOE — Foundations of Ed (/50)</option>
          </select>
        </div>

        <div className="p-3 rounded-lg bg-emerald-50/70 border border-emerald-200">
          <div className="flex items-center justify-between text-xs">
            <span className="font-semibold text-emerald-900">Max Mark:</span>
            <span className="font-mono font-bold text-emerald-800 text-base">/{maxMark}</span>
          </div>
          {entryMax && (
            <div className="text-[11px] text-emerald-700 font-semibold flex items-center gap-1 mt-0.5">
              <Calculator className="w-3 h-3" />
              Scale conversion: entered /{entryMax} $\to$ saved /{maxMark}
            </div>
          )}
        </div>
      </div>

      {/* Workflow Status Bar & Actions */}
      <div className="bg-white p-4 rounded-xl shadow-xs border border-slate-200 mb-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <span className="text-xs font-semibold uppercase text-slate-500">Workflow State:</span>
          <AssessmentWorkflowBadge state={workflowState} />
          {isLocked && (
            <span className="text-xs text-amber-700 bg-amber-50 px-2 py-0.5 rounded border border-amber-200 flex items-center gap-1">
              <Lock className="w-3 h-3" />
              Marks Locked (Audited reopen required to edit)
            </span>
          )}
        </div>

        <div className="flex items-center gap-2 flex-wrap">
          {!isLocked && (
            <>
              <button
                onClick={handleSave}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-slate-700 text-xs font-semibold shadow-xs transition-colors"
              >
                <Save className="w-3.5 h-3.5 text-slate-500" />
                <span>Save Draft</span>
              </button>
              <button
                onClick={handleSubmitToDos}
                className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white text-xs font-semibold shadow-xs transition-colors"
              >
                <Send className="w-3.5 h-3.5" />
                <span>Submit to DOS</span>
              </button>
            </>
          )}

          {workflowState === 'SUBMITTED' && (hasPermission('marks.verify') || hasRole('DEAN_STUDIES') || hasRole('ADMIN')) && (
            <>
              <button
                onClick={handleReturn}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-red-200 bg-red-50 hover:bg-red-100 text-red-700 text-xs font-semibold transition-colors"
              >
                <RotateCcw className="w-3.5 h-3.5" />
                <span>Return to Teacher</span>
              </button>
              <button
                onClick={handleVerify}
                className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white text-xs font-semibold shadow-xs transition-colors"
              >
                <CheckCircle2 className="w-3.5 h-3.5" />
                <span>Verify Marks</span>
              </button>
            </>
          )}

          {isLocked && (hasPermission('results.reopen') || hasRole('DEAN_STUDIES') || hasRole('PRINCIPAL') || hasRole('ADMIN')) && (
            <button
              onClick={() => setIsReopenModalOpen(true)}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-amber-300 bg-amber-50 hover:bg-amber-100 text-amber-800 text-xs font-semibold transition-colors"
            >
              <Unlock className="w-3.5 h-3.5" />
              <span>Reopen Assessment</span>
            </button>
          )}
        </div>
      </div>

      {saveSuccess && (
        <div className="mb-4 p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-semibold flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 text-emerald-600" />
          <span>Marks successfully saved. Audit log recorded.</span>
        </div>
      )}

      {/* Marks Table */}
      <div className="bg-white rounded-xl shadow-xs border border-slate-200 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm border-collapse">
            <thead className="bg-slate-50 text-slate-500 uppercase text-xs border-b border-slate-200 font-semibold">
              <tr>
                <th className="py-3 px-4 w-14 text-center">Roll</th>
                <th className="py-3 px-4 w-36">Admission No</th>
                <th className="py-3 px-4">Student Name</th>
                <th className="py-3 px-4 w-36 text-center">Attendance Flag</th>
                <th className="py-3 px-4 w-44 text-right">Raw Mark (/{entryMax ?? maxMark})</th>
                {entryMax && <th className="py-3 px-4 w-32 text-right">Recorded (/{maxMark})</th>}
                <th className="py-3 px-4 w-32 text-center">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {marks.map((s, idx) => {
                const validation = validateScore(s.enteredValue);
                const hasScore = s.enteredValue.trim() !== '';
                const scaledScore = hasScore && entryMax ? ((parseFloat(s.enteredValue.replace(',', '.')) / entryMax) * maxMark).toFixed(1) : null;

                return (
                  <tr key={s.admissionNo} className="hover:bg-slate-50/70 transition-colors">
                    <td className="py-2.5 px-4 text-center font-mono font-bold text-slate-600">{s.roll}</td>
                    <td className="py-2.5 px-4 font-mono font-semibold text-emerald-800">{s.admissionNo}</td>
                    <td className="py-2.5 px-4 font-medium text-slate-900">{s.name}</td>
                    <td className="py-2.5 px-4 text-center">
                      <select
                        disabled={isLocked}
                        value={s.flag}
                        onChange={(e) => handleFlagChange(idx, e.target.value)}
                        className="text-xs p-1 rounded-sm border border-slate-300 bg-white font-medium text-slate-700 disabled:bg-slate-100"
                      >
                        <option value="PRESENT">PRESENT</option>
                        <option value="ABSENT">ABSENT</option>
                        <option value="EXCUSED">EXCUSED</option>
                        <option value="EXEMPT">EXEMPT</option>
                        <option value="MALPRACTICE">MALPRACTICE</option>
                      </select>
                    </td>
                    <td className="py-2.5 px-4 text-right">
                      {s.flag === 'PRESENT' ? (
                        <div className="relative inline-block w-28">
                          <input
                            type="text"
                            disabled={isLocked}
                            value={s.enteredValue}
                            onChange={(e) => handleMarkChange(idx, e.target.value)}
                            placeholder="—"
                            className={`w-full text-right font-mono font-bold text-sm px-2.5 py-1 rounded-md border transition-colors ${
                              !validation.isValid
                                ? 'border-red-500 bg-red-50 text-red-900 focus:ring-red-500'
                                : s.hasWarning
                                ? 'border-amber-400 bg-amber-50 text-slate-900 focus:ring-emerald-500'
                                : 'border-slate-300 bg-white text-slate-900 focus:ring-emerald-500'
                            } disabled:bg-slate-100 disabled:text-slate-500`}
                          />
                          {!validation.isValid && (
                            <div className="absolute right-0 top-full mt-0.5 text-[10px] text-red-600 whitespace-nowrap z-10 font-sans">
                              {validation.error}
                            </div>
                          )}
                        </div>
                      ) : (
                        <span className="font-mono text-xs text-slate-400">—</span>
                      )}
                    </td>
                    {entryMax && (
                      <td className="py-2.5 px-4 text-right font-mono font-semibold text-slate-700">
                        {scaledScore ? `${scaledScore}` : '—'}
                      </td>
                    )}
                    <td className="py-2.5 px-4 text-center">
                      {s.flag !== 'PRESENT' ? (
                        <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-slate-100 text-slate-600">
                          {s.flag}
                        </span>
                      ) : !validation.isValid ? (
                        <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-red-100 text-red-700">
                          Invalid
                        </span>
                      ) : s.hasWarning ? (
                        <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-amber-100 text-amber-800" title="Comma decimal normalised">
                          Normalised
                        </span>
                      ) : hasScore ? (
                        <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700">
                          Entered
                        </span>
                      ) : (
                        <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-slate-100 text-slate-500">
                          Blank
                        </span>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Reopening Modal */}
      {isReopenModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4">
          <div className="bg-white rounded-xl shadow-2xl border border-slate-200 w-full max-w-lg p-6 space-y-4">
            <div className="flex items-center gap-2 text-amber-600 font-bold">
              <AlertTriangle className="w-5 h-5" />
              <h3 className="text-base text-slate-900">Formally Reopen Assessment</h3>
            </div>
            <p className="text-xs text-slate-500">
              Reopening resets the assessment from verified state back to <span className="font-bold text-slate-800">DRAFT</span> and creates a permanent entry in the append-only audit trail.
            </p>
            <div>
              <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                Audited Reason for Reopening
              </label>
              <textarea
                rows={3}
                required
                value={reopenReason}
                onChange={(e) => setReopenReason(e.target.value)}
                placeholder="Explain why marks are being reopened (e.g. Teacher rectification of Section A scores)..."
                className="w-full p-2.5 text-xs border border-slate-300 rounded-lg text-slate-900 focus:ring-2 focus:ring-emerald-500"
              />
            </div>
            <div className="flex items-center justify-end gap-3 pt-2">
              <button
                type="button"
                onClick={() => setIsReopenModalOpen(false)}
                className="px-4 py-2 text-xs font-semibold text-slate-600 hover:text-slate-800"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={handleReopen}
                disabled={!reopenReason.trim()}
                className="px-4 py-2 rounded-lg bg-amber-600 hover:bg-amber-700 text-white font-semibold text-xs shadow-sm transition-colors disabled:opacity-50"
              >
                Confirm Reopen
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
