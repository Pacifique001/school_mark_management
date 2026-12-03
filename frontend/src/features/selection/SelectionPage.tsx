import React, { useState, useEffect, useCallback } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { PageHeader } from '@/components/common/PageHeader';
import { useAuth } from '@/features/auth/AuthContext';
import { apiRequest } from '@/lib/api';
import {
  Send,
  CheckCircle2,
  Calculator,
  Sliders,
  AlertCircle,
  Clock,
  ListChecks,
  Save,
  PlusCircle,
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

interface ColumnData {
  key: string; // periodId (string) or quiz assessment_id
  label: string;
  subLabel?: string;
  assessmentId: string | null;
  maxMark: number;
  state: string;
  students: Record<string, { score: number | null; flag: string }>;
}

interface ExtraTestItem {
  id: string;
  title: string;
  assessment_type: string;
  max_mark: number;
  held_on: string | null;
  conducted_at: string | null;
  state: string;
  marks_count: number;
  enrolled_count: number;
}

export const SelectionPage: React.FC = () => {
  const { hasRole } = useAuth();
  const [searchParams] = useSearchParams();
  const isTeacherOnly =
    hasRole('TEACHER') && !hasRole('DEAN_STUDIES') && !hasRole('ADMIN') && !hasRole('PRINCIPAL');

  const [classes, setClasses] = useState<ClassOption[]>([]);
  const [subjects, setSubjects] = useState<SubjectOption[]>([]);
  const [periods, setPeriods] = useState<PeriodOption[]>([]);
  const [assignments, setAssignments] = useState<MyAssignment[]>([]);

  const [selectedClassId, setSelectedClassId] = useState<number>(0);
  const [selectedSubjectId, setSelectedSubjectId] = useState<number>(0);
  const [selectedPeriodId, setSelectedPeriodId] = useState<number | 'ALL'>('ALL');

  const [method, setMethod] = useState<'AVERAGE' | 'BEST_N' | 'SINGLE' | 'WEIGHTED' | 'SUM'>('AVERAGE');
  const [bestN, setBestN] = useState<number>(2);
  const [selectedKeys, setSelectedKeys] = useState<string[]>([]);
  const [weights, setWeights] = useState<Record<string, number>>({});
  const [selectionState, setSelectionState] = useState<'DRAFT' | 'SUBMITTED' | 'VERIFIED'>('DRAFT');

  const [quizPool, setQuizPool] = useState<ExtraTestItem[]>([]);
  const [reportMaxMark, setReportMaxMark] = useState<number>(100);
  const [columnsMap, setColumnsMap] = useState<Record<string, ColumnData>>({});
  const [studentList, setStudentList] = useState<
    { enrollment_id: string; admission_no: string | null; full_name: string }[]
  >([]);

  const [loading, setLoading] = useState(true);
  const [applying, setApplying] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  useEffect(() => {
    const initMeta = async () => {
      try {
        const pList = await apiRequest<PeriodOption[]>('/periods');
        setPeriods(pList);

        const paramClass = Number(searchParams.get('class_id') || '0');
        const paramSubj = Number(searchParams.get('subject_id') || '0');
        const paramPeriod = Number(searchParams.get('period_id') || '0');

        if (paramPeriod && pList.some((p) => p.id === paramPeriod)) {
          setSelectedPeriodId(paramPeriod);
        } else if (pList.length > 0) {
          // Default to first periodic period so teachers immediately see their quizzes for Periodic Report 1
          const firstPeriodic = pList.find((p) => p.kind === 'PERIODIC') || pList[0];
          setSelectedPeriodId(firstPeriodic.id);
        }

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
          setSelectedClassId(paramClass && seenC.has(paramClass) ? paramClass : uniqC[0]?.id ?? 0);
          setSelectedSubjectId(
            paramSubj && seenS.has(paramSubj) ? paramSubj : myAssigns[0]?.subject_id ?? 0
          );
        } else {
          const [cList, sList] = await Promise.all([
            apiRequest<ClassOption[]>('/classes'),
            apiRequest<SubjectOption[]>('/subjects'),
          ]);
          setClasses(cList);
          setSubjects(sList);
          setSelectedClassId(paramClass || (cList[0]?.id ?? 0));
          setSelectedSubjectId(paramSubj || (sList[0]?.id ?? 0));
        }
      } catch (err: any) {
        setErrorMsg(err.message || 'Failed to load selection metadata');
      }
    };
    initMeta();
  }, [isTeacherOnly, searchParams]);

  const availableSubjects =
    isTeacherOnly && assignments.length > 0
      ? subjects.filter((s) =>
          assignments.some((a) => a.class_id === selectedClassId && a.subject_id === s.id)
        )
      : subjects;

  useEffect(() => {
    if (availableSubjects.length > 0 && !availableSubjects.some((s) => s.id === selectedSubjectId)) {
      setSelectedSubjectId(availableSubjects[0].id);
    }
  }, [selectedClassId, availableSubjects, selectedSubjectId]);

  const loadSelectionData = useCallback(async () => {
    if (!selectedClassId || !selectedSubjectId || periods.length === 0) return;
    setLoading(true);
    setErrorMsg(null);

    try {
      const firstRosterStudents: {
        enrollment_id: string;
        admission_no: string | null;
        full_name: string;
      }[] = [];
      const seenSt = new Set<string>();
      const newMap: Record<string, ColumnData> = {};

      if (selectedPeriodId !== 'ALL') {
        // 1. Fetch main period report assessment to know target max_mark and state
        const reportGrid = await apiRequest<{
          assessment_id: string | null;
          title: string;
          state: string;
          max_mark: number;
          students: PeriodGridStudent[];
        }>(
          `/marks/grid?class_id=${selectedClassId}&subject_id=${selectedSubjectId}&period_id=${selectedPeriodId}`
        );
        setReportMaxMark(reportGrid.max_mark || 100);

        // 2. Fetch recorded class quizzes/tests for this class, subject, and period
        const pool = await apiRequest<ExtraTestItem[]>(
          `/test-pool?class_id=${selectedClassId}&subject_id=${selectedSubjectId}&period_id=${selectedPeriodId}`
        );
        setQuizPool(pool);

        if (pool.length > 0) {
          // Load marks for each recorded quiz/test
          const quizGrids = await Promise.all(
            pool.map(async (q) => {
              const g = await apiRequest<{
                assessment_id: string | null;
                title: string;
                state: string;
                max_mark: number;
                students: PeriodGridStudent[];
              }>(
                `/marks/grid?class_id=${selectedClassId}&subject_id=${selectedSubjectId}&period_id=${selectedPeriodId}&assessment_id=${q.id}`
              );
              return { quiz: q, grid: g };
            })
          );

          quizGrids.forEach(({ quiz, grid }) => {
            const stMap: Record<string, { score: number | null; flag: string }> = {};
            grid.students.forEach((st) => {
              if (!seenSt.has(st.enrollment_id)) {
                seenSt.add(st.enrollment_id);
                firstRosterStudents.push({
                  enrollment_id: st.enrollment_id,
                  admission_no: st.admission_no,
                  full_name: st.full_name,
                });
              }
              stMap[st.enrollment_id] = { score: st.score, flag: st.flag };
            });

            const dtShort = quiz.conducted_at
              ? new Date(quiz.conducted_at).toLocaleString([], {
                  month: 'short',
                  day: 'numeric',
                  hour: '2-digit',
                  minute: '2-digit',
                })
              : quiz.held_on || '';

            newMap[quiz.id] = {
              key: quiz.id,
              label: quiz.title,
              subLabel: `${quiz.assessment_type}${dtShort ? ` • ${dtShort}` : ''}`,
              assessmentId: quiz.id,
              maxMark: quiz.max_mark || 10,
              state: quiz.state,
              students: stMap,
            };
          });

          setSelectedKeys(pool.map((q) => q.id));
          const wInit: Record<string, number> = {};
          pool.forEach((q) => {
            wInit[q.id] = Math.round(100 / pool.length);
          });
          setWeights(wInit);
        } else {
          // No quizzes recorded yet for this period -> show the Period Report column itself
          const pObj = periods.find((p) => p.id === selectedPeriodId);
          const stMap: Record<string, { score: number | null; flag: string }> = {};
          reportGrid.students.forEach((st) => {
            if (!seenSt.has(st.enrollment_id)) {
              seenSt.add(st.enrollment_id);
              firstRosterStudents.push({
                enrollment_id: st.enrollment_id,
                admission_no: st.admission_no,
                full_name: st.full_name,
              });
            }
            stMap[st.enrollment_id] = { score: st.score, flag: st.flag };
          });
          const key = `period-${selectedPeriodId}`;
          newMap[key] = {
            key,
            label: pObj?.label || reportGrid.title,
            subLabel: 'Period Report',
            assessmentId: reportGrid.assessment_id,
            maxMark: reportGrid.max_mark || 100,
            state: reportGrid.state,
            students: stMap,
          };
          setSelectedKeys([key]);
        }
      } else {
        // ALL Periods view: compare across all periods
        setQuizPool([]);
        setReportMaxMark(100);
        const results = await Promise.all(
          periods.map(async (p) => {
            const grid = await apiRequest<{
              assessment_id: string | null;
              title: string;
              state: string;
              max_mark: number;
              students: PeriodGridStudent[];
            }>(
              `/marks/grid?class_id=${selectedClassId}&subject_id=${selectedSubjectId}&period_id=${p.id}`
            );
            return { period: p, grid };
          })
        );

        results.forEach(({ period, grid }) => {
          const key = `period-${period.id}`;
          const stMap: Record<string, { score: number | null; flag: string }> = {};
          grid.students.forEach((st) => {
            if (!seenSt.has(st.enrollment_id)) {
              seenSt.add(st.enrollment_id);
              firstRosterStudents.push({
                enrollment_id: st.enrollment_id,
                admission_no: st.admission_no,
                full_name: st.full_name,
              });
            }
            stMap[st.enrollment_id] = { score: st.score, flag: st.flag };
          });
          newMap[key] = {
            key,
            label: period.label,
            subLabel: period.kind,
            assessmentId: grid.assessment_id,
            maxMark: grid.max_mark || 100,
            state: grid.state,
            students: stMap,
          };
        });
        const allKeys = results.map((r) => `period-${r.period.id}`);
        setSelectedKeys(allKeys);
        const wInit: Record<string, number> = {};
        allKeys.forEach((k) => {
          wInit[k] = Math.round(100 / Math.max(allKeys.length, 1));
        });
        setWeights(wInit);
      }

      firstRosterStudents.sort((a, b) => a.full_name.localeCompare(b.full_name));
      setColumnsMap(newMap);
      setStudentList(firstRosterStudents);
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to load marks for selection');
    } finally {
      setLoading(false);
    }
  }, [selectedClassId, selectedSubjectId, selectedPeriodId, periods]);

  useEffect(() => {
    loadSelectionData();
  }, [loadSelectionData]);

  const toggleKey = (key: string) => {
    if (method === 'SINGLE') {
      setSelectedKeys([key]);
      return;
    }
    setSelectedKeys((prev) => (prev.includes(key) ? prev.filter((x) => x !== key) : [...prev, key]));
  };

  const orderedColumns = Object.values(columnsMap);
  const activeColumns = orderedColumns.filter((c) => selectedKeys.includes(c.key));

  const computeStudentScore = (enrollmentId: string): { pct: number | null; scaled: number | null } => {
    const entries: { key: string; score: number; maxMark: number; pct: number }[] = [];
    for (const col of activeColumns) {
      const cell = col.students[enrollmentId];
      if (!cell || cell.score === null || cell.flag === 'EXCUSED' || cell.flag === 'EXEMPT') continue;
      const pct = col.maxMark > 0 ? (cell.score / col.maxMark) * 100 : 0;
      entries.push({ key: col.key, score: cell.score, maxMark: col.maxMark, pct });
    }
    if (entries.length === 0) return { pct: null, scaled: null };

    let pctVal = 0;
    if (method === 'SINGLE') {
      pctVal = entries[0].pct;
    } else if (method === 'AVERAGE') {
      pctVal = entries.reduce((a, b) => a + b.pct, 0) / entries.length;
    } else if (method === 'SUM') {
      const rawSum = entries.reduce((a, b) => a + b.score, 0);
      const maxSum = entries.reduce((a, b) => a + b.maxMark, 0);
      pctVal = maxSum > 0 ? (rawSum / maxSum) * 100 : 0;
    } else if (method === 'BEST_N') {
      const sorted = [...entries].sort((a, b) => b.pct - a.pct).slice(0, bestN);
      pctVal = sorted.reduce((a, b) => a + b.pct, 0) / sorted.length;
    } else if (method === 'WEIGHTED') {
      let wTotal = 0;
      let wSum = 0;
      entries.forEach((e) => {
        const w = weights[e.key] ?? 1;
        wSum += e.pct * w;
        wTotal += w;
      });
      pctVal = wTotal > 0 ? wSum / wTotal : 0;
    }

    const roundedPct = Number(pctVal.toFixed(1));
    const scaled = Number(((pctVal / 100) * reportMaxMark).toFixed(2));
    return { pct: roundedPct, scaled };
  };

  const handleApplyToReport = async (submitToDos: boolean) => {
    if (selectedPeriodId === 'ALL' || quizPool.length === 0) {
      setSelectionState(submitToDos ? 'SUBMITTED' : 'DRAFT');
      setSuccessMsg(
        submitToDos
          ? 'Mark selection marked as SUBMITTED.'
          : 'Mark selection saved as DRAFT.'
      );
      return;
    }
    if (selectedKeys.length === 0) {
      setErrorMsg('Please select at least one quiz or test to average.');
      return;
    }

    setApplying(true);
    setErrorMsg(null);
    setSuccessMsg(null);
    try {
      const res = await apiRequest<{
        report_title: string;
        report_max_mark: number;
        report_state: string;
        students_updated: number;
        quizzes_used: number;
      }>('/test-pool/apply-to-report', {
        method: 'POST',
        body: JSON.stringify({
          class_id: selectedClassId,
          subject_id: selectedSubjectId,
          period_id: selectedPeriodId,
          assessment_ids: selectedKeys,
          method,
          best_n: method === 'BEST_N' ? bestN : null,
          weights: method === 'WEIGHTED' ? weights : null,
          submit_to_dos: submitToDos,
        }),
      });
      setSelectionState(submitToDos ? 'SUBMITTED' : 'DRAFT');
      setSuccessMsg(
        `Applied ${method} of ${res.quizzes_used} quiz/test(s) to "${res.report_title}" (/${res.report_max_mark}) for ${res.students_updated} students${
          submitToDos ? ' and submitted to DOS for verification!' : ' as Draft.'
        }`
      );
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to apply selection to period report');
    } finally {
      setApplying(false);
    }
  };

  const isQuizMode = selectedPeriodId !== 'ALL' && quizPool.length > 0;

  return (
    <div>
      <PageHeader
        title="Mark Selection & Period Average Builder"
        description="Pick recorded class quizzes/tests (e.g. 2 or 3 out of 10+), compute the average, and submit directly to the DOS Period Report."
      >
        <div className="flex items-center gap-2">
          <span
            className={`px-3 py-1 rounded-full text-xs font-bold border ${
              selectionState === 'SUBMITTED'
                ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                : 'bg-amber-50 text-amber-700 border-amber-200'
            }`}
          >
            Status: {selectionState}
          </span>
          {isQuizMode && (
            <button
              type="button"
              disabled={applying || selectedKeys.length === 0}
              onClick={() => handleApplyToReport(false)}
              className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-white border border-slate-300 hover:bg-slate-50 text-slate-700 font-semibold text-xs shadow-xs disabled:opacity-50"
            >
              <Save className="w-4 h-4 text-emerald-700" />
              <span>Apply to Report (Draft)</span>
            </button>
          )}
          <button
            type="button"
            disabled={applying || selectedKeys.length === 0}
            onClick={() => handleApplyToReport(true)}
            className="flex items-center gap-1.5 px-4 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-xs shadow-xs transition-colors disabled:opacity-50"
          >
            <Send className="w-4 h-4" />
            <span>{isQuizMode ? 'Apply Average & Submit to DOS' : 'Submit Selection to DOS'}</span>
          </button>
        </div>
      </PageHeader>

      {errorMsg && (
        <div className="mb-4 p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {successMsg && (
        <div className="mb-4 p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
          <span>{successMsg}</span>
        </div>
      )}

      {/* Selectors */}
      <div className="bg-white p-4 rounded-xl shadow-xs border border-slate-200 mb-6 grid grid-cols-1 md:grid-cols-3 gap-4">
        <div>
          <label className="block text-xs font-semibold text-slate-500 uppercase mb-1">Class Section</label>
          <select
            value={selectedClassId}
            onChange={(e) => setSelectedClassId(Number(e.target.value))}
            className="w-full text-sm font-semibold p-2 border border-slate-300 rounded-lg bg-white text-slate-800"
          >
            {classes.map((c) => (
              <option key={c.id} value={c.id}>
                {c.display_name}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-500 uppercase mb-1">Subject / Course</label>
          <select
            value={selectedSubjectId}
            onChange={(e) => setSelectedSubjectId(Number(e.target.value))}
            className="w-full text-sm font-semibold p-2 border border-slate-300 rounded-lg bg-white text-slate-800"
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
            onChange={(e) =>
              setSelectedPeriodId(e.target.value === 'ALL' ? 'ALL' : Number(e.target.value))
            }
            className="w-full text-sm font-semibold p-2 border border-slate-300 rounded-lg bg-white text-slate-800"
          >
            <option value="ALL">All Periods (Compare Reports)</option>
            {periods.map((p) => (
              <option key={p.id} value={p.id}>
                {p.label}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Info banner when no quizzes recorded yet for selected period */}
      {selectedPeriodId !== 'ALL' && !loading && quizPool.length === 0 && (
        <div className="mb-6 p-4 rounded-xl bg-amber-50 border border-amber-200 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-start gap-2.5 text-xs text-amber-900">
            <ListChecks className="w-4 h-4 text-amber-700 mt-0.5 shrink-0" />
            <div>
              <div className="font-bold">No individual class quizzes or tests recorded for this period yet.</div>
              <div className="text-amber-800 mt-0.5">
                Go to <strong>Marks Entry → Class Quizzes & Tests</strong> to record 10+ quizzes/tests with their date & time, then come back here to pick which ones to average for the DOS report.
              </div>
            </div>
          </div>
          <Link
            to={`/marks?class_id=${selectedClassId}&subject_id=${selectedSubjectId}`}
            className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-amber-700 hover:bg-amber-800 text-white text-xs font-semibold shrink-0"
          >
            <PlusCircle className="w-4 h-4" />
            <span>Record Quizzes / Tests</span>
          </Link>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Method & Quiz/Period Selection Panel */}
        <div className="space-y-6">
          <div className="bg-white rounded-xl shadow-xs border border-slate-200 p-5">
            <div className="flex items-center gap-2 mb-4">
              <Sliders className="w-4 h-4 text-emerald-700" />
              <h2 className="font-bold text-slate-900 text-sm">Computation Method</h2>
            </div>

            <div className="space-y-2">
              {[
                { id: 'AVERAGE', label: 'Simple Average (Recommended)', desc: 'Averages the selected quizzes/tests evenly' },
                { id: 'BEST_N', label: 'Best-N Scores', desc: 'Picks the highest N scores per student' },
                { id: 'WEIGHTED', label: 'Weighted Average', desc: 'Custom percentage weight per quiz/test' },
                { id: 'SINGLE', label: 'Single Assessment', desc: 'Uses one selected quiz/test directly' },
                { id: 'SUM', label: 'Total Points Ratio', desc: 'Total earned marks divided by total max marks' },
              ].map((m) => (
                <label
                  key={m.id}
                  className={`flex items-start gap-3 p-3 rounded-lg border cursor-pointer transition-all ${
                    method === m.id
                      ? 'border-emerald-600 bg-emerald-50/70'
                      : 'border-slate-200 hover:border-slate-300'
                  }`}
                >
                  <input
                    type="radio"
                    name="method"
                    checked={method === m.id}
                    onChange={() => setMethod(m.id as any)}
                    className="mt-0.5 text-emerald-600"
                  />
                  <div>
                    <div className="text-xs font-bold text-slate-900">{m.label}</div>
                    <div className="text-[11px] text-slate-500">{m.desc}</div>
                  </div>
                </label>
              ))}
            </div>

            {method === 'BEST_N' && (
              <div className="mt-4 pt-3 border-t border-slate-100">
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Number of Top Scores (N)
                </label>
                <input
                  type="number"
                  min={1}
                  max={Math.max(orderedColumns.length, 1)}
                  value={bestN}
                  onChange={(e) => setBestN(Math.max(1, Number(e.target.value)))}
                  className="w-full p-2 text-sm border border-slate-300 rounded-lg font-mono"
                />
              </div>
            )}
          </div>

          <div className="bg-white rounded-xl shadow-xs border border-slate-200 p-5">
            <div className="flex items-center justify-between mb-3">
              <h2 className="font-bold text-slate-900 text-sm">
                {isQuizMode
                  ? `Recorded Quizzes & Tests (${quizPool.length})`
                  : 'Included Assessments'}
              </h2>
              {orderedColumns.length > 1 && method !== 'SINGLE' && (
                <button
                  type="button"
                  onClick={() =>
                    setSelectedKeys(
                      selectedKeys.length === orderedColumns.length
                        ? []
                        : orderedColumns.map((c) => c.key)
                    )
                  }
                  className="text-[11px] font-semibold text-emerald-700 hover:underline"
                >
                  {selectedKeys.length === orderedColumns.length ? 'Clear All' : 'Select All'}
                </button>
              )}
            </div>
            <div className="space-y-2 max-h-96 overflow-y-auto pr-1">
              {orderedColumns.map((col) => {
                const checked = selectedKeys.includes(col.key);
                return (
                  <div
                    key={col.key}
                    onClick={() => toggleKey(col.key)}
                    className={`p-3 rounded-lg border cursor-pointer flex items-center justify-between transition-colors ${
                      checked
                        ? 'border-emerald-500 bg-emerald-50/40'
                        : 'border-slate-200 bg-white'
                    }`}
                  >
                    <div className="flex items-center gap-2.5">
                      <input
                        type="checkbox"
                        checked={checked}
                        onChange={() => {}}
                        className="rounded text-emerald-600"
                      />
                      <div>
                        <div className="text-xs font-bold text-slate-800">{col.label}</div>
                        <div className="text-[10px] text-slate-500 flex items-center gap-1">
                          {col.subLabel && (
                            <>
                              <Clock className="w-2.5 h-2.5" />
                              <span>{col.subLabel}</span>
                              <span>•</span>
                            </>
                          )}
                          <span>Max: {col.maxMark}</span>
                        </div>
                      </div>
                    </div>
                    {method === 'WEIGHTED' && checked && (
                      <div
                        className="flex items-center gap-1"
                        onClick={(e) => e.stopPropagation()}
                      >
                        <input
                          type="number"
                          value={weights[col.key] ?? 0}
                          onChange={(e) =>
                            setWeights({ ...weights, [col.key]: Number(e.target.value) })
                          }
                          className="w-14 text-right text-xs font-mono p-1 border border-slate-300 rounded"
                        />
                        <span className="text-[10px] text-slate-500">%</span>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        </div>

        {/* Right: Live Preview Table */}
        <div className="lg:col-span-2 bg-white rounded-xl shadow-xs border border-slate-200 overflow-hidden">
          <div className="p-4 border-b border-slate-200 bg-slate-50 flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Calculator className="w-4 h-4 text-emerald-700" />
              <span className="font-bold text-slate-800 text-sm">
                Live Preview ({studentList.length} students • {activeColumns.length} selected)
              </span>
            </div>
            <div className="text-xs text-slate-600 font-semibold">
              Method: <span className="text-emerald-800">{method}</span>
              {isQuizMode && (
                <span className="ml-2 px-2 py-0.5 rounded bg-emerald-100 text-emerald-800">
                  Report Max: /{reportMaxMark}
                </span>
              )}
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50/70 text-[11px] font-bold text-slate-500 uppercase">
                  <th className="py-3 px-4">Student</th>
                  {activeColumns.map((c) => (
                    <th key={c.key} className="py-3 px-3 text-center">
                      <div>{c.label}</div>
                      <div className="text-[10px] font-normal text-slate-400">/{c.maxMark}</div>
                    </th>
                  ))}
                  <th className="py-3 px-4 text-right bg-emerald-50/70 text-emerald-900">
                    Computed Avg
                  </th>
                  {isQuizMode && (
                    <th className="py-3 px-4 text-right bg-emerald-100/60 text-emerald-950">
                      Report Mark (/{reportMaxMark})
                    </th>
                  )}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-sm">
                {loading ? (
                  <tr>
                    <td colSpan={activeColumns.length + 3} className="py-10 text-center text-slate-500">
                      Loading marks from database...
                    </td>
                  </tr>
                ) : studentList.length === 0 ? (
                  <tr>
                    <td colSpan={activeColumns.length + 3} className="py-10 text-center text-slate-500">
                      No students enrolled in this class yet.
                    </td>
                  </tr>
                ) : (
                  studentList.map((st) => {
                    const { pct, scaled } = computeStudentScore(st.enrollment_id);
                    return (
                      <tr key={st.enrollment_id} className="hover:bg-slate-50">
                        <td className="py-2.5 px-4">
                          <div className="font-semibold text-slate-900">{st.full_name}</div>
                          <div className="text-xs font-mono text-slate-400">{st.admission_no || '—'}</div>
                        </td>
                        {activeColumns.map((col) => {
                          const cell = col.students[st.enrollment_id];
                          return (
                            <td key={col.key} className="py-2.5 px-3 text-center font-mono text-xs text-slate-700">
                              {cell && cell.score !== null ? cell.score.toFixed(1) : '—'}
                            </td>
                          );
                        })}
                        <td className="py-2.5 px-4 text-right font-mono font-bold text-emerald-800 bg-emerald-50/40">
                          {pct !== null ? `${pct.toFixed(1)}%` : '—'}
                        </td>
                        {isQuizMode && (
                          <td className="py-2.5 px-4 text-right font-mono font-bold text-emerald-950 bg-emerald-100/30">
                            {scaled !== null ? scaled.toFixed(2) : '—'}
                          </td>
                        )}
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
