import React, { useState } from 'react';
import { PageHeader } from '@/components/common/PageHeader';
import { UnconfirmedBadge } from '@/components/common/UnconfirmedBadge';
import { useAuth } from '@/features/auth/AuthContext';
import { Link } from 'react-router-dom';
import {
  Award,
  Play,
  Share2,
  CheckCircle2,
  FileText,
  AlertCircle,
} from 'lucide-react';

interface StudentRankItem {
  rank: number;
  roll: number;
  admissionNo: string;
  name: string;
  totalObtained: number;
  totalPossible: number;
  percentage: number;
  grade: string;
  completeness: 'COMPLETE' | 'BLOCKED';
}

export const TermResultsPage: React.FC = () => {
  const { hasRole } = useAuth();

  const [selectedClass, setSelectedClass] = useState('1 MSE A');
  const [selectedTerm, setSelectedTerm] = useState('Term 1');
  const [isCalculated, setIsCalculated] = useState(true);
  const [isPublished, setIsPublished] = useState(false);
  const [isCalculating, setIsCalculating] = useState(false);

  const [students] = useState<StudentRankItem[]>([
    { rank: 1, roll: 1, admissionNo: 'TTC/2026/001', name: 'UWASE Alice', totalObtained: 444.9, totalPossible: 490, percentage: 90.8, grade: 'A', completeness: 'COMPLETE' },
    { rank: 2, roll: 4, admissionNo: 'TTC/2026/004', name: 'INGABIRE Marie Claire', totalObtained: 428.5, totalPossible: 490, percentage: 87.4, grade: 'A', completeness: 'COMPLETE' },
    { rank: 3, roll: 8, admissionNo: 'TTC/2026/008', name: 'MUTUYIMANA Chantal', totalObtained: 412.0, totalPossible: 490, percentage: 84.1, grade: 'A', completeness: 'COMPLETE' },
    { rank: 4, roll: 2, admissionNo: 'TTC/2026/002', name: 'MUGISHA Jean de Dieu', totalObtained: 395.2, totalPossible: 490, percentage: 80.7, grade: 'A', completeness: 'COMPLETE' },
    { rank: 5, roll: 7, admissionNo: 'TTC/2026/007', name: 'MUKESHIMANA Diane', totalObtained: 382.4, totalPossible: 490, percentage: 78.0, grade: 'B', completeness: 'COMPLETE' },
    { rank: 6, roll: 3, admissionNo: 'TTC/2026/003', name: 'HABIMANA Eric', totalObtained: 365.0, totalPossible: 490, percentage: 74.5, grade: 'B', completeness: 'COMPLETE' },
    { rank: 7, roll: 6, admissionNo: 'TTC/2026/006', name: 'MANZI Kevin', totalObtained: 350.5, totalPossible: 490, percentage: 71.5, grade: 'B', completeness: 'COMPLETE' },
    { rank: 8, roll: 10, admissionNo: 'TTC/2026/010', name: 'NIYOMUGABO Olivier', totalObtained: 338.0, totalPossible: 490, percentage: 69.0, grade: 'C', completeness: 'COMPLETE' },
    { rank: 9, roll: 9, admissionNo: 'TTC/2026/009', name: 'NDAYISHIMIYE Claude', totalObtained: 310.2, totalPossible: 490, percentage: 63.3, grade: 'C', completeness: 'COMPLETE' },
    { rank: 10, roll: 5, admissionNo: 'TTC/2026/005', name: 'KWIZERA Patrick', totalObtained: 285.0, totalPossible: 490, percentage: 58.2, grade: 'D', completeness: 'COMPLETE' },
  ]);

  const handleRunCalculation = () => {
    setIsCalculating(true);
    setTimeout(() => {
      setIsCalculating(false);
      setIsCalculated(true);
    }, 800);
  };

  const handlePublish = () => {
    setIsPublished(true);
  };

  return (
    <div>
      <PageHeader
        title="Term Results & Class Rankings"
        description="Run deterministic term aggregations, view competition rankings, and publish immutable results."
      >
        <button
          onClick={handleRunCalculation}
          disabled={isCalculating}
          className="flex items-center gap-2 px-3.5 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-xs shadow-xs transition-colors disabled:opacity-50"
        >
          <Play className="w-4 h-4 fill-white" />
          <span>{isCalculating ? 'Computing Pure Engine...' : 'Run Calculations'}</span>
        </button>

        {!isPublished && isCalculated && (hasRole('PRINCIPAL') || hasRole('DEAN_STUDIES') || hasRole('ADMIN')) && (
          <button
            onClick={handlePublish}
            className="flex items-center gap-2 px-3.5 py-2 rounded-lg bg-emerald-900 hover:bg-emerald-950 text-white font-semibold text-xs shadow-xs transition-colors"
          >
            <Share2 className="w-4 h-4" />
            <span>Publish Term Results</span>
          </button>
        )}
      </PageHeader>

      {/* Class & Term Selector */}
      <div className="bg-white p-4 rounded-xl shadow-xs border border-slate-200 mb-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-500 uppercase mb-1">Class Section</label>
            <select
              value={selectedClass}
              onChange={(e) => setSelectedClass(e.target.value)}
              className="text-sm font-semibold p-2 border border-slate-300 rounded-lg text-slate-800 bg-white"
            >
              <option value="1 MSE A">1 MSE A (Mathematics - Science)</option>
              <option value="1 MSE B">1 MSE B</option>
              <option value="2 SME A">2 SME A</option>
              <option value="3 SME A">3 SME A</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-500 uppercase mb-1">Term</label>
            <select
              value={selectedTerm}
              onChange={(e) => setSelectedTerm(e.target.value)}
              className="text-sm font-semibold p-2 border border-slate-300 rounded-lg text-slate-800 bg-white"
            >
              <option value="Term 1">Term 1 (Oct–Jan 2027)</option>
              <option value="Term 2">Term 2</option>
              <option value="Term 3">Term 3</option>
            </select>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <span
            className={`px-3 py-1 rounded-full text-xs font-bold border flex items-center gap-1.5 ${
              isPublished
                ? 'bg-emerald-50 text-emerald-800 border-emerald-300'
                : 'bg-amber-50 text-amber-800 border-amber-300'
            }`}
          >
            {isPublished ? (
              <>
                <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
                <span>Published Snapshot (Immutable)</span>
              </>
            ) : (
              <>
                <AlertCircle className="w-3.5 h-3.5 text-amber-600" />
                <span>Draft Calculations</span>
              </>
            )}
          </span>
        </div>
      </div>

      {/* Rules Notice */}
      <div className="mb-6 p-4 rounded-xl bg-slate-50 border border-slate-200 flex items-start justify-between gap-4">
        <div className="text-xs text-slate-600 space-y-1">
          <div className="font-semibold text-slate-800">Term Aggregation & Ranking Rules:</div>
          <div>• <span className="font-semibold">Ranking Method:</span> Competition Ranking (1, 2, 2, 4) computed on TOTAL marks obtained.</div>
          <div>• <span className="font-semibold">Dynamic Denominator:</span> Exact sum of enabled max marks (/490). Missing marks policy: <span className="font-mono font-bold">BLOCK_RESULT</span>.</div>
        </div>
        <UnconfirmedBadge title="Weighting (50% CA + 50% Exam) and Grade bands are unconfirmed defaults." />
      </div>

      {/* Results Table */}
      <div className="bg-white rounded-xl shadow-xs border border-slate-200 overflow-hidden">
        <div className="p-4 border-b border-slate-200 bg-slate-50 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Award className="w-5 h-5 text-emerald-700" />
            <h3 className="font-bold text-slate-800 text-sm">Class Leaderboard ({students.length} Ranked Students)</h3>
          </div>
          <Link
            to="/reports"
            className="flex items-center gap-1.5 text-xs font-bold text-emerald-700 hover:text-emerald-900"
          >
            <FileText className="w-3.5 h-3.5" />
            <span>View Printable Report Cards</span>
          </Link>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm border-collapse">
            <thead className="bg-slate-50 text-slate-500 uppercase text-xs border-b border-slate-200 font-semibold">
              <tr>
                <th className="py-3 px-4 w-16 text-center">Rank</th>
                <th className="py-3 px-4 w-14 text-center">Roll</th>
                <th className="py-3 px-4">Admission No</th>
                <th className="py-3 px-4">Student Full Name</th>
                <th className="py-3 px-4 text-right">Total Score</th>
                <th className="py-3 px-4 text-right">Percentage</th>
                <th className="py-3 px-4 text-center">Grade</th>
                <th className="py-3 px-4 text-center">Status</th>
                <th className="py-3 px-4 text-right">Report Card</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {students.map((s) => (
                <tr key={s.admissionNo} className="hover:bg-slate-50/70 transition-colors">
                  <td className="py-3 px-4 text-center">
                    <span
                      className={`inline-flex items-center justify-center w-6 h-6 rounded-full text-xs font-bold ${
                        s.rank === 1
                          ? 'bg-amber-100 text-amber-800 border border-amber-300'
                          : s.rank === 2
                          ? 'bg-slate-200 text-slate-800'
                          : s.rank === 3
                          ? 'bg-amber-50 text-amber-700'
                          : 'text-slate-600 font-mono'
                      }`}
                    >
                      {s.rank}
                    </span>
                  </td>
                  <td className="py-3 px-4 text-center font-mono font-bold text-slate-600">{s.roll}</td>
                  <td className="py-3 px-4 font-mono font-semibold text-emerald-800">{s.admissionNo}</td>
                  <td className="py-3 px-4 font-medium text-slate-900">{s.name}</td>
                  <td className="py-3 px-4 text-right font-mono font-bold text-slate-800">
                    {s.totalObtained} <span className="text-xs text-slate-400">/{s.totalPossible}</span>
                  </td>
                  <td className="py-3 px-4 text-right font-mono font-bold text-emerald-800 text-sm">
                    {s.percentage.toFixed(1)}%
                  </td>
                  <td className="py-3 px-4 text-center">
                    <span
                      className={`px-2 py-0.5 rounded-full text-xs font-bold ${
                        s.grade === 'A'
                          ? 'bg-emerald-50 text-emerald-800 border border-emerald-200'
                          : s.grade === 'B'
                          ? 'bg-blue-50 text-blue-800 border border-blue-200'
                          : s.grade === 'C'
                          ? 'bg-indigo-50 text-indigo-800 border border-indigo-200'
                          : 'bg-amber-50 text-amber-800 border border-amber-200'
                      }`}
                    >
                      {s.grade}
                    </span>
                  </td>
                  <td className="py-3 px-4 text-center">
                    <span className="px-2 py-0.5 rounded-full text-[11px] font-semibold bg-emerald-50 text-emerald-700">
                      {s.completeness}
                    </span>
                  </td>
                  <td className="py-3 px-4 text-right">
                    <Link
                      to="/reports"
                      className="inline-flex items-center gap-1 text-xs font-semibold text-emerald-700 hover:text-emerald-900"
                    >
                      <FileText className="w-3.5 h-3.5" />
                      <span>Report</span>
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
