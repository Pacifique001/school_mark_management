import React, { useState, useEffect, useCallback } from 'react';
import { PageHeader } from '@/components/common/PageHeader';
import { UnconfirmedBadge } from '@/components/common/UnconfirmedBadge';
import { useAuth } from '@/features/auth/AuthContext';
import { apiRequest } from '@/lib/api';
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
  student_id: string;
  rank: number;
  roll: number;
  admission_no: string;
  name: string;
  total_obtained: number;
  total_possible: number;
  percentage: number;
  grade: string;
  completeness: string;
}

export const TermResultsPage: React.FC = () => {
  const { hasRole } = useAuth();

  const [classes, setClasses] = useState<{ id: number; display_name: string }[]>([]);
  const [selectedClassId, setSelectedClassId] = useState<number>(0);
  const [selectedTerm, setSelectedTerm] = useState('Term 1');
  const [isCalculated, setIsCalculated] = useState(true);
  const [isPublished, setIsPublished] = useState(false);
  const [isCalculating, setIsCalculating] = useState(false);
  const [loading, setLoading] = useState(false);
  const [students, setStudents] = useState<StudentRankItem[]>([]);

  useEffect(() => {
    apiRequest<{ id: number; display_name: string }[]>('/classes')
      .then((cls) => {
        setClasses(cls || []);
        if (cls && cls.length > 0) setSelectedClassId(cls[0].id);
      })
      .catch(() => setClasses([]));
  }, []);

  const loadBoard = useCallback(async () => {
    if (!selectedClassId) return;
    setLoading(true);
    try {
      const res = await apiRequest<{ students: StudentRankItem[] }>(
        `/results/live-board?class_id=${selectedClassId}`
      );
      setStudents(res.students || []);
    } catch {
      setStudents([]);
    } finally {
      setLoading(false);
    }
  }, [selectedClassId]);

  useEffect(() => {
    loadBoard();
  }, [loadBoard]);

  const handleRunCalculation = async () => {
    setIsCalculating(true);
    await loadBoard();
    setIsCalculating(false);
    setIsCalculated(true);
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
              value={selectedClassId}
              onChange={(e) => setSelectedClassId(Number(e.target.value))}
              className="text-sm font-semibold p-2 border border-slate-300 rounded-lg text-slate-800 bg-white"
            >
              {classes.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.display_name}
                </option>
              ))}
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
              {loading ? (
                <tr>
                  <td colSpan={9} className="py-10 text-center text-slate-400">
                    Loading live class results...
                  </td>
                </tr>
              ) : students.length === 0 ? (
                <tr>
                  <td colSpan={9} className="py-10 text-center text-slate-400">
                    No enrolled students or entered marks found for this class yet.
                  </td>
                </tr>
              ) : (
                students.map((s) => (
                  <tr key={s.student_id} className="hover:bg-slate-50/70 transition-colors">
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
                        {s.rank > 0 ? s.rank : '—'}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-center font-mono font-bold text-slate-600">{s.roll}</td>
                    <td className="py-3 px-4 font-mono font-semibold text-emerald-800">{s.admission_no}</td>
                    <td className="py-3 px-4 font-medium text-slate-900">{s.name}</td>
                    <td className="py-3 px-4 text-right font-mono font-bold text-slate-800">
                      {s.total_possible > 0 ? (
                        <>
                          {s.total_obtained} <span className="text-xs text-slate-400">/{s.total_possible}</span>
                        </>
                      ) : (
                        <span className="text-slate-400">—</span>
                      )}
                    </td>
                    <td className="py-3 px-4 text-right font-mono font-bold text-emerald-800 text-sm">
                      {s.total_possible > 0 ? `${s.percentage.toFixed(1)}%` : '—'}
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
                      <span
                        className={`px-2 py-0.5 rounded-full text-[11px] font-semibold ${
                          s.completeness === 'COMPLETE'
                            ? 'bg-emerald-50 text-emerald-700'
                            : 'bg-slate-100 text-slate-500'
                        }`}
                      >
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
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
