import React, { useState, useEffect, useCallback } from 'react';
import { PageHeader } from '@/components/common/PageHeader';
import { useAuth } from '@/features/auth/AuthContext';
import { apiRequest } from '@/lib/api';
import {
  Send,
  CheckCircle2,
  Calculator,
  Sliders,
  AlertCircle,
} from 'lucide-react';

interface ClassOption {
  id: number;
  display_name: string;
}

interface SubjectOption {
  id: number;
  code: string;
  name: string | null;
}

interface PeriodOption {
  id: number;
  label: string;
  kind: string;
  sequence: number;
}

interface MyAssignment {
  id: string;
  class_id: number;
  subject_id: number;
  class_name: string;
  subject_code: string;
  subject_name: string | null;
}

interface PeriodGridStudent {
  enrollment_id: string;
  student_id: string;
  admission_no: string | null;
  full_name: string;
  entered_value: string | null;
  score: number | null;
  flag: string;
}

interface PeriodColumnData {
  periodId: number;
  label: string;
  assessmentId: string | null;
  maxMark: number;
  state: string;
  students: Record<string, { score: number | null; flag: string }>;
}

export const SelectionPage: React.FC = () => {
  const { hasRole } = useAuth();
  const isTeacherOnly = hasRole('TEACHER') && !hasRole('DEAN_STUDIES') && !hasRole('ADMIN') && !hasRole('PRINCIPAL');

  const [classes, setClasses] = useState<ClassOption[]>([]);
  const [subjects, setSubjects] = useState<SubjectOption[]>([]);
  const [periods, setPeriods] = useState<PeriodOption[]>([]);
  const [assignments, setAssignments] = useState<MyAssignment[]>([]);

  const [selectedClassId, setSelectedClassId] = useState<number>(0);
  const [selectedSubjectId, setSelectedSubjectId] = useState<number>(0);
  const [selectedPeriodId, setSelectedPeriodId] = useState<number | 'ALL'>('ALL');

  const [method, setMethod] = useState<'AVERAGE' | 'BEST_N' | 'SINGLE' | 'WEIGHTED' | 'SUM'>('AVERAGE');
  const [bestN, setBestN] = useState<number>(2);
  const [selectedPeriodIds, setSelectedPeriodIds] = useState<number[]>([]);
  const [weights, setWeights] = useState<Record<number, number>>({});
  const [selectionState, setSelectionState] = useState<'DRAFT' | 'SUBMITTED' | 'VERIFIED'>('DRAFT');

  const [periodDataMap, setPeriodDataMap] = useState<Record<number, PeriodColumnData>>({});
  const [studentList, setStudentList] = useState<{ enrollment_id: string; admission_no: string | null; full_name: string }[]>([]);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    const initMeta = async () => {
      try {
        const pList = await apiRequest<PeriodOption[]>('/periods');
        setPeriods(pList);
        const periodicIds = pList.filter((p) => p.kind === 'PERIODIC').map((p) => p.id);
        setSelectedPeriodIds(periodicIds.length > 0 ? periodicIds : pList.map((p) => p.id));

        const defaultWeights: Record<number, number> = {};
        if (periodicIds.length === 3) {
          defaultWeights[periodicIds[0]] = 30;
          defaultWeights[periodicIds[1]] = 35;
          defaultWeights[periodicIds[2]] = 35;
        }
        setWeights(defaultWeights);

        if (isTeacherOnly) {
          const myAssigns = await apiRequest<MyAssignment[]>('/assignments/my');
          setAssignments(myAssigns);
          const uniqC: ClassOption[] = [];
          const seenC = new Set<number>();
          const uniqS: SubjectOption[] = [];
          const seenS = new Set<number>();
          myAssigns.forEach((a) => {
            if (!seenC.has(a.class_id)) {
              seenC.add(a.class_id);
              uniqC.push({ id: a.class_id, display_name: a.class_name });
            }
            if (!seenS.has(a.subject_id)) {
              seenS.add(a.subject_id);
              uniqS.push({ id: a.subject_id, code: a.subject_code, name: a.subject_name });
            }
          });
          setClasses(uniqC);
          setSubjects(uniqS);
          if (uniqC.length > 0) setSelectedClassId(uniqC[0].id);
          if (myAssigns.length > 0) setSelectedSubjectId(myAssigns[0].subject_id);
        } else {
          const [cList, sList] = await Promise.all([
            apiRequest<ClassOption[]>('/classes'),
            apiRequest<SubjectOption[]>('/subjects'),
          ]);
          setClasses(cList);
          setSubjects(sList);
          if (cList.length > 0) setSelectedClassId(cList[0].id);
          if (sList.length > 0) setSelectedSubjectId(sList[0].id);
        }
      } catch (err: any) {
        setErrorMsg(err.message || 'Failed to load selection metadata');
      }
    };
    initMeta();
  }, [isTeacherOnly]);

  const availableSubjects =
    isTeacherOnly && assignments.length > 0
      ? subjects.filter((s) => assignments.some((a) => a.class_id === selectedClassId && a.subject_id === s.id))
      : subjects;

  useEffect(() => {
    if (availableSubjects.length > 0 && !availableSubjects.some((s) => s.id === selectedSubjectId)) {
      setSelectedSubjectId(availableSubjects[0].id);
    }
  }, [selectedClassId, availableSubjects, selectedSubjectId]);

  const loadPeriodMarks = useCallback(async () => {
    if (!selectedClassId || !selectedSubjectId || periods.length === 0) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setErrorMsg(null);
    try {
      const targetPeriods =
        selectedPeriodId === 'ALL'
          ? periods
          : periods.filter((p) => p.id === selectedPeriodId);

      const results = await Promise.all(
        targetPeriods.map(async (p) => {
          const grid = await apiRequest<{
            assessment_id: string | null;
            state: string;
            max_mark: number;
            students: PeriodGridStudent[];
          }>(`/marks/grid?class_id=${selectedClassId}&subject_id=${selectedSubjectId}&period_id=${p.id}`);
          return { period: p, grid };
        })
      );

      const map: Record<number, PeriodColumnData> = {};
      const rosterMap = new Map<string, { enrollment_id: string; admission_no: string | null; full_name: string }>();

      results.forEach(({ period, grid }) => {
        const stuMap: Record<string, { score: number | null; flag: string }> = {};
        grid.students.forEach((st) => {
          rosterMap.set(st.enrollment_id, {
            enrollment_id: st.enrollment_id,
            admission_no: st.admission_no,
            full_name: st.full_name,
          });
          stuMap[st.enrollment_id] = { score: st.score, flag: st.flag };
        });
        map[period.id] = {
          periodId: period.id,
          label: period.label,
          assessmentId: grid.assessment_id,
          maxMark: grid.max_mark,
          state: grid.state,
          students: stuMap,
        };
      });

      setPeriodDataMap(map);
      setStudentList(Array.from(rosterMap.values()));

      // If single period selected, ensure it's checked in selectedPeriodIds
      if (selectedPeriodId !== 'ALL') {
        setSelectedPeriodIds([selectedPeriodId]);
      }
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to load period marks');
    } finally {
      setLoading(false);
    }
  }, [selectedClassId, selectedSubjectId, selectedPeriodId, periods]);

  useEffect(() => {
    loadPeriodMarks();
  }, [loadPeriodMarks]);

  const visiblePeriods =
    selectedPeriodId === 'ALL' ? periods : periods.filter((p) => p.id === selectedPeriodId);

  const togglePeriod = (pid: number) => {
    if (selectedPeriodIds.includes(pid)) {
      setSelectedPeriodIds(selectedPeriodIds.filter((id) => id !== pid));
    } else {
      setSelectedPeriodIds([...selectedPeriodIds, pid]);
    }
  };

  const handleWeightChange = (pid: number, val: number) => {
    setWeights((prev) => ({ ...prev, [pid]: val }));
  };

  const totalWeights = selectedPeriodIds.reduce((sum, pid) => sum + (weights[pid] || 0), 0);
  const isWeightValid = method !== 'WEIGHTED' || totalWeights === 100;

  const firstPeriodMax =
    Object.values(periodDataMap)[0]?.maxMark || 100;

  const computeStudentSelection = (enrollmentId: string) => {
    const activePids = selectedPeriodIds.filter((pid) => periodDataMap[pid]);
    const scores = activePids
      .map((pid) => ({
        pid,
        score: periodDataMap[pid]?.students[enrollmentId]?.score ?? null,
        max: periodDataMap[pid]?.maxMark || firstPeriodMax,
      }))
      .filter((x) => x.score !== null) as { pid: number; score: number; max: number }[];

    if (scores.length === 0) return { val: 0, pct: 0 };

    let computed = 0;
    if (method === 'SINGLE') {
      computed = scores[0].score;
    } else if (method === 'AVERAGE') {
      computed = scores.reduce((s, x) => s + x.score, 0) / scores.length;
    } else if (method === 'SUM') {
      computed = scores.reduce((s, x) => s + x.score, 0);
    } else if (method === 'BEST_N') {
      const sorted = [...scores].sort((a, b) => b.score - a.score).slice(0, bestN);
      computed = sorted.reduce((s, x) => s + x.score, 0) / sorted.length;
    } else if (method === 'WEIGHTED') {
      computed = scores.reduce((s, x) => s + x.score * ((weights[x.pid] || 0) / 100), 0);
    }

    const denom = method === 'SUM' ? scores.reduce((s, x) => s + x.max, 0) : firstPeriodMax;
    const pct = denom > 0 ? (computed / denom) * 100 : 0;
    return { val: Number(computed.toFixed(1)), pct: Number(pct.toFixed(1)) };
  };

  return (
    <div>
      <PageHeader
        title="Teacher Mark Selection & Continuous Assessment"
        description="Select a class, subject, and period to inspect real student marks and configure final Continuous Assessment (CA) rules."
      />

      {errorMsg && (
        <div className="mb-4 p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {/* Class, Subject & Period Selector */}
      <div className="bg-white p-4 rounded-xl shadow-xs border border-slate-200 mb-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="flex items-center gap-4 flex-wrap">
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
            <label className="block text-xs font-semibold text-slate-500 uppercase mb-1">Subject</label>
            <select
              value={selectedSubjectId}
              onChange={(e) => setSelectedSubjectId(Number(e.target.value))}
              className="text-sm font-semibold p-2 border border-slate-300 rounded-lg text-slate-800 bg-white"
            >
              {availableSubjects.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.code} {s.name ? `— ${s.name}` : ''}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-500 uppercase mb-1">Period Filter</label>
            <select
              value={selectedPeriodId}
              onChange={(e) => setSelectedPeriodId(e.target.value === 'ALL' ? 'ALL' : Number(e.target.value))}
              className="text-sm font-semibold p-2 border border-slate-300 rounded-lg text-slate-800 bg-white"
            >
              <option value="ALL">All Periods (PR1–PR3 + Exam)</option>
              {periods.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.label}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <span
            className={`px-3 py-1 rounded-full text-xs font-bold border ${
              selectionState === 'VERIFIED'
                ? 'bg-emerald-50 text-emerald-800 border-emerald-200'
                : selectionState === 'SUBMITTED'
                ? 'bg-blue-50 text-blue-800 border-blue-200'
                : 'bg-slate-100 text-slate-700 border-slate-300'
            }`}
          >
            Selection Status: {selectionState}
          </span>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Period Pool & Method Config */}
        <div className="space-y-6">
          <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
            <h3 className="font-bold text-slate-900 text-sm mb-1 flex items-center gap-2">
              <Sliders className="w-4 h-4 text-emerald-700" />
              <span>1. Period Marks Pool</span>
            </h3>
            <p className="text-xs text-slate-500 mb-4">
              Select which periods contribute to Continuous Assessment.
            </p>

            <div className="space-y-2.5">
              {visiblePeriods.map((p) => {
                const isChecked = selectedPeriodIds.includes(p.id);
                const pInfo = periodDataMap[p.id];
                return (
                  <div
                    key={p.id}
                    className={`p-3 rounded-lg border transition-colors ${
                      isChecked ? 'border-emerald-300 bg-emerald-50/40' : 'border-slate-200 bg-white'
                    }`}
                  >
                    <label className="flex items-center justify-between cursor-pointer">
                      <div className="flex items-center gap-2.5">
                        <input
                          type="checkbox"
                          checked={isChecked}
                          disabled={selectionState !== 'DRAFT'}
                          onChange={() => togglePeriod(p.id)}
                          className="rounded text-emerald-600 focus:ring-emerald-500"
                        />
                        <div>
                          <div className="font-semibold text-xs text-slate-800">{p.label}</div>
                          <div className="text-[11px] text-slate-500">
                            Max /{pInfo?.maxMark ?? firstPeriodMax} • {pInfo?.state ?? 'DRAFT'}
                          </div>
                        </div>
                      </div>
                      {method === 'WEIGHTED' && isChecked && (
                        <div className="flex items-center gap-1">
                          <input
                            type="number"
                            value={weights[p.id] || 0}
                            onChange={(e) => handleWeightChange(p.id, Number(e.target.value))}
                            className="w-14 text-right text-xs font-mono p-1 border border-slate-300 rounded"
                          />
                          <span className="text-xs text-slate-500">%</span>
                        </div>
                      )}
                    </label>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs space-y-4">
            <h3 className="font-bold text-slate-900 text-sm flex items-center gap-2">
              <Calculator className="w-4 h-4 text-emerald-700" />
              <span>2. Aggregation Method</span>
            </h3>

            <div>
              <select
                value={method}
                disabled={selectionState !== 'DRAFT'}
                onChange={(e) => setMethod(e.target.value as any)}
                className="w-full text-sm font-semibold p-2 border border-slate-300 rounded-lg text-slate-800 bg-white"
              >
                <option value="AVERAGE">AVERAGE (Mean of selected)</option>
                <option value="BEST_N">BEST_N (Highest N scores)</option>
                <option value="WEIGHTED">WEIGHTED (Custom % weights)</option>
                <option value="SINGLE">SINGLE (One assessment)</option>
                <option value="SUM">SUM (Total points)</option>
              </select>
            </div>

            {method === 'BEST_N' && (
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">N Count</label>
                <input
                  type="number"
                  min={1}
                  max={5}
                  value={bestN}
                  onChange={(e) => setBestN(Number(e.target.value))}
                  className="w-full p-2 text-sm border border-slate-300 rounded-lg"
                />
              </div>
            )}

            {method === 'WEIGHTED' && (
              <div className={`text-xs font-semibold ${isWeightValid ? 'text-emerald-700' : 'text-red-600'}`}>
                Weight Sum: {totalWeights}% {isWeightValid ? '(Valid)' : '(Must equal 100%)'}
              </div>
            )}

            <div className="pt-2 flex gap-2">
              {selectionState === 'DRAFT' && (
                <button
                  type="button"
                  disabled={!isWeightValid || selectedPeriodIds.length === 0}
                  onClick={() => setSelectionState('SUBMITTED')}
                  className="flex-1 flex items-center justify-center gap-1.5 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white text-xs font-semibold disabled:opacity-50"
                >
                  <Send className="w-3.5 h-3.5" />
                  <span>Submit Selection</span>
                </button>
              )}
              {selectionState === 'SUBMITTED' && (hasRole('DEAN_STUDIES') || hasRole('ADMIN')) && (
                <button
                  type="button"
                  onClick={() => setSelectionState('VERIFIED')}
                  className="flex-1 flex items-center justify-center gap-1.5 py-2 rounded-lg bg-emerald-800 hover:bg-emerald-900 text-white text-xs font-semibold"
                >
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  <span>Verify Selection</span>
                </button>
              )}
            </div>
          </div>
        </div>

        {/* Right: Live Class Preview Table */}
        <div className="lg:col-span-2 bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden">
          <div className="p-4 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
            <div>
              <h3 className="font-bold text-slate-900 text-sm">Live Student Marks Preview</h3>
              <p className="text-xs text-slate-500">
                Showing real enrolled students and marks for the selected class, subject, and period(s).
              </p>
            </div>
            <span className="text-xs font-mono font-bold text-emerald-800">
              {studentList.length} Students
            </span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-slate-500 font-semibold uppercase">
                  <th className="py-2.5 px-3">Admission No</th>
                  <th className="py-2.5 px-3">Student Name</th>
                  {visiblePeriods.map((p) => (
                    <th key={p.id} className="py-2.5 px-3 text-right">
                      {p.label.replace('Periodic Report ', 'PR').replace('End-of-Term Exam', 'Exam')}
                    </th>
                  ))}
                  <th className="py-2.5 px-3 text-right text-emerald-800">Computed</th>
                  <th className="py-2.5 px-3 text-right">%</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {loading ? (
                  <tr>
                    <td colSpan={visiblePeriods.length + 4} className="py-10 text-center text-slate-400">
                      Loading student marks for selected period...
                    </td>
                  </tr>
                ) : studentList.length === 0 ? (
                  <tr>
                    <td colSpan={visiblePeriods.length + 4} className="py-10 text-center text-slate-400">
                      No students enrolled in this class yet.
                    </td>
                  </tr>
                ) : (
                  studentList.map((st) => {
                    const comp = computeStudentSelection(st.enrollment_id);
                    return (
                      <tr key={st.enrollment_id} className="hover:bg-slate-50/70">
                        <td className="py-2.5 px-3 font-mono text-emerald-700 font-semibold">
                          {st.admission_no || '—'}
                        </td>
                        <td className="py-2.5 px-3 font-semibold text-slate-800">{st.full_name}</td>
                        {visiblePeriods.map((p) => {
                          const cell = periodDataMap[p.id]?.students[st.enrollment_id];
                          return (
                            <td key={p.id} className="py-2.5 px-3 text-right font-mono">
                              {cell?.flag === 'ABSENT' ? (
                                <span className="text-red-600 font-semibold">ABS</span>
                              ) : cell?.score !== null && cell?.score !== undefined ? (
                                cell.score
                              ) : (
                                '—'
                              )}
                            </td>
                          );
                        })}
                        <td className="py-2.5 px-3 text-right font-mono font-bold text-emerald-800">
                          {comp.val}
                        </td>
                        <td className="py-2.5 px-3 text-right font-bold text-slate-800">{comp.pct}%</td>
                      </tr>
                    );
                  })
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
};
