import React, { useState, useEffect, useCallback } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { PageHeader } from '@/components/common/PageHeader';
import { AssessmentWorkflowBadge } from './AssessmentWorkflowBadge';
import { useAuth } from '@/features/auth/AuthContext';
import { API_BASE_URL, apiRequest, getStoredToken } from '@/lib/api';
import {
  Save,
  Send,
  CheckCircle2,
  RotateCcw,
  AlertTriangle,
  Lock,
  Unlock,
  Calculator,
  AlertCircle,
  Plus,
  Clock,
  Trash2,
  ListChecks,
  Sliders,
  Award,
  FileSpreadsheet,
  BarChart3,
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
}

interface MyAssignment {
  id: string;
  class_id: number;
  subject_id: number;
  class_name: string;
  subject_code: string;
  subject_name: string | null;
}

interface StudentMark {
  enrollment_id: string;
  student_id: string;
  admission_no: string | null;
  full_name: string;
  enteredValue: string;
  flag: 'PRESENT' | 'ABSENT' | 'EXCUSED' | 'EXEMPT' | 'MALPRACTICE';
  remarks: string;
  hasWarning?: boolean;
}

interface ExtraTestItem {
  id: string;
  class_id: number;
  subject_id: number;
  assessment_period_id: number | null;
  title: string;
  assessment_type: string;
  max_mark: number;
  held_on: string | null;
  conducted_at: string | null;
  state: string;
  marks_count: number;
  enrolled_count: number;
}

const getDefaultLocalDateTime = () => {
  const now = new Date();
  const offset = now.getTimezoneOffset() * 60000;
  return new Date(now.getTime() - offset).toISOString().slice(0, 16);
};

export const MarksEntryPage: React.FC = () => {
  const { hasPermission, hasRole } = useAuth();
  const [searchParams] = useSearchParams();
  const isTeacherOnly = hasRole('TEACHER') && !hasRole('DEAN_STUDIES') && !hasRole('ADMIN') && !hasRole('PRINCIPAL');

  const [classes, setClasses] = useState<ClassOption[]>([]);
  const [subjects, setSubjects] = useState<SubjectOption[]>([]);
  const [periods, setPeriods] = useState<PeriodOption[]>([]);
  const [assignments, setAssignments] = useState<MyAssignment[]>([]);

  const [selectedClassId, setSelectedClassId] = useState<number>(0);
  const [selectedSubjectId, setSelectedSubjectId] = useState<number>(0);
  const [selectedPeriodId, setSelectedPeriodId] = useState<number>(0);

  const [assessmentId, setAssessmentId] = useState<string | null>(null);
  const [workflowState, setWorkflowState] = useState<'NOT_ENTERED' | 'DRAFT' | 'SUBMITTED' | 'UNDER_REVIEW' | 'RETURNED' | 'VERIFIED' | 'APPROVED' | 'PUBLISHED'>('DRAFT');
  const [maxMark, setMaxMark] = useState<number>(100);
  const [entryMax, setEntryMax] = useState<number | null>(null);

  const [marks, setMarks] = useState<StudentMark[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [downloadingCamis, setDownloadingCamis] = useState(false);
  const [showStandings, setShowStandings] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [saveSuccess, setSaveSuccess] = useState<string | null>(null);
  const [reopenReason, setReopenReason] = useState('');
  const [isReopenModalOpen, setIsReopenModalOpen] = useState(false);

  // Class Quizzes & Tests Pool
  const [entryMode, setEntryMode] = useState<'REPORT' | 'QUIZ'>('REPORT');
  const [quizPool, setQuizPool] = useState<ExtraTestItem[]>([]);
  const [selectedQuizId, setSelectedQuizId] = useState<string>('');
  const [isQuizModalOpen, setIsQuizModalOpen] = useState(false);
  const [quizTitle, setQuizTitle] = useState('');
  const [quizType, setQuizType] = useState('QUIZ');
  const [quizMaxMark, setQuizMaxMark] = useState('10');
  const [quizConductedAt, setQuizConductedAt] = useState(getDefaultLocalDateTime());
  const [creatingQuiz, setCreatingQuiz] = useState(false);

  // Load metadata (periods, and either teacher's assignments or all classes/subjects)
  useEffect(() => {
    const initMeta = async () => {
      try {
        const pList = await apiRequest<PeriodOption[]>('/periods');
        setPeriods(pList);
        if (pList.length > 0) setSelectedPeriodId(pList[0].id);

        const paramClass = Number(searchParams.get('class_id') || '0');
        const paramSubj = Number(searchParams.get('subject_id') || '0');

        if (isTeacherOnly) {
          const myAssigns = await apiRequest<MyAssignment[]>('/assignments/my');
          setAssignments(myAssigns);
          const uniqClasses: ClassOption[] = [];
          const seenC = new Set<number>();
          const uniqSubjs: SubjectOption[] = [];
          const seenS = new Set<number>();
          myAssigns.forEach((a) => {
            if (!seenC.has(a.class_id)) {
              seenC.add(a.class_id);
              uniqClasses.push({ id: a.class_id, display_name: a.class_name });
            }
            if (!seenS.has(a.subject_id)) {
              seenS.add(a.subject_id);
              uniqSubjs.push({ id: a.subject_id, code: a.subject_code, name: a.subject_name });
            }
          });
          setClasses(uniqClasses);
          setSubjects(uniqSubjs);
          if (paramClass && seenC.has(paramClass)) {
            setSelectedClassId(paramClass);
          } else if (uniqClasses.length > 0) {
            setSelectedClassId(uniqClasses[0].id);
          }
          if (paramSubj && seenS.has(paramSubj)) {
            setSelectedSubjectId(paramSubj);
          } else if (myAssigns.length > 0) {
            setSelectedSubjectId(myAssigns[0].subject_id);
          }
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
        setErrorMsg(err.message || 'Failed to load assessment metadata');
      }
    };
    initMeta();
  }, [isTeacherOnly, searchParams]);

  // Filter subjects for teacher based on selected class
  const availableSubjects = isTeacherOnly && assignments.length > 0
    ? subjects.filter((s) => assignments.some((a) => a.class_id === selectedClassId && a.subject_id === s.id))
    : subjects;

  useEffect(() => {
    if (availableSubjects.length > 0 && !availableSubjects.some((s) => s.id === selectedSubjectId)) {
      setSelectedSubjectId(availableSubjects[0].id);
    }
  }, [selectedClassId, availableSubjects, selectedSubjectId]);

  // Load quizzes/tests pool for current class, subject, and period
  const loadQuizPool = useCallback(async () => {
    if (!selectedClassId || !selectedSubjectId || !selectedPeriodId) return;
    try {
      const list = await apiRequest<ExtraTestItem[]>(
        `/test-pool?class_id=${selectedClassId}&subject_id=${selectedSubjectId}&period_id=${selectedPeriodId}`
      );
      setQuizPool(list);
      setSelectedQuizId((prev) => (prev && list.some((q) => q.id === prev) ? prev : list[0]?.id || ''));
    } catch {
      setQuizPool([]);
    }
  }, [selectedClassId, selectedSubjectId, selectedPeriodId]);

  useEffect(() => {
    loadQuizPool();
  }, [loadQuizPool]);

  // Load marks grid whenever class, subject, period, mode, or selected quiz changes
  const loadGrid = useCallback(async () => {
    if (!selectedClassId || !selectedSubjectId || !selectedPeriodId) {
      setLoading(false);
      return;
    }
    if (entryMode === 'QUIZ' && !selectedQuizId) {
      setAssessmentId(null);
      setMarks([]);
      setLoading(false);
      return;
    }
    setLoading(true);
    setErrorMsg(null);
    try {
      const url =
        entryMode === 'QUIZ' && selectedQuizId
          ? `/marks/grid?class_id=${selectedClassId}&subject_id=${selectedSubjectId}&period_id=${selectedPeriodId}&assessment_id=${selectedQuizId}`
          : `/marks/grid?class_id=${selectedClassId}&subject_id=${selectedSubjectId}&period_id=${selectedPeriodId}`;

      const data = await apiRequest<{
        assessment_id: string | null;
        title: string;
        state: any;
        max_mark: number;
        entry_max: number | null;
        students: any[];
      }>(url);

      setAssessmentId(data.assessment_id);
      setWorkflowState(data.state || 'DRAFT');
      setMaxMark(data.max_mark || 100);
      setEntryMax(data.entry_max);
      setMarks(
        data.students.map((st) => ({
          enrollment_id: st.enrollment_id,
          student_id: st.student_id,
          admission_no: st.admission_no,
          full_name: st.full_name,
          enteredValue: st.entered_value !== null && st.entered_value !== undefined ? String(st.entered_value) : '',
          flag: st.flag || 'PRESENT',
          remarks: st.comment || '',
        }))
      );
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to pull marks for selected period');
      setMarks([]);
    } finally {
      setLoading(false);
    }
  }, [selectedClassId, selectedSubjectId, selectedPeriodId, entryMode, selectedQuizId]);

  useEffect(() => {
    loadGrid();
  }, [loadGrid]);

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

  const handleRemarksChange = (index: number, val: string) => {
    const updated = [...marks];
    updated[index].remarks = val;
    setMarks(updated);
  };

  const isLocked = workflowState !== 'DRAFT' && workflowState !== 'NOT_ENTERED' && workflowState !== 'RETURNED';

  const validateScore = (val: string): { isValid: boolean; error?: string } => {
    if (!val || val.trim() === '') return { isValid: true };
    const num = parseFloat(val.replace(',', '.'));
    if (isNaN(num)) return { isValid: false, error: 'Invalid number' };
    if (num < 0) return { isValid: false, error: 'Negative not allowed' };
    const limit = entryMax ?? maxMark;
    if (num > limit) return { isValid: false, error: `Exceeds max of ${limit}` };
    return { isValid: true };
  };

  const missingMarksStudents = marks.filter(
    (m) => m.flag === 'PRESENT' && m.enteredValue.trim() === ''
  );

  const handleSave = async () => {
    if (!assessmentId) {
      setErrorMsg('No active assessment cell found for this class/subject/period.');
      return;
    }
    if (missingMarksStudents.length > 0) {
      const preview = missingMarksStudents
        .slice(0, 5)
        .map((m) => m.full_name)
        .join(', ');
      const extra =
        missingMarksStudents.length > 5
          ? ` and ${missingMarksStudents.length - 5} more`
          : '';
      const proceed = window.confirm(
        `Missing Marks Alert: ${missingMarksStudents.length} PRESENT student(s) have no mark entered (${preview}${extra}).\n\nSave as draft anyway?`
      );
      if (!proceed) return;
    }
    setSaving(true);
    setErrorMsg(null);
    setSaveSuccess(null);
    try {
      await apiRequest('/marks/batch', {
        method: 'POST',
        body: JSON.stringify({
          assessment_id: assessmentId,
          marks: marks.map((m) => ({
            enrollment_id: m.enrollment_id,
            entered_value: m.enteredValue.trim() === '' ? null : m.enteredValue.trim(),
            flag: m.flag,
            remarks: m.remarks.trim() || null,
          })),
        }),
      });
      setSaveSuccess(
        entryMode === 'QUIZ'
          ? 'Quiz/test marks saved to PostgreSQL successfully.'
          : missingMarksStudents.length > 0
          ? `Draft saved, but ${missingMarksStudents.length} student(s) still missing marks.`
          : 'All student marks saved to PostgreSQL successfully.'
      );
      setShowStandings(true);
      await loadGrid();
      if (entryMode === 'QUIZ') {
        await loadQuizPool();
      }
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to save marks');
    } finally {
      setSaving(false);
    }
  };

  const handleDownloadCamis = async () => {
    if (!assessmentId) return;
    setDownloadingCamis(true);
    setErrorMsg(null);
    try {
      const token = getStoredToken();
      const resp = await fetch(`${API_BASE_URL}/marks/assessments/${assessmentId}/export-camis`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (!resp.ok) {
        const errData = await resp.json().catch(() => ({}));
        throw new Error(errData.detail || 'Failed to download CAMIS Excel.');
      }
      const disp = resp.headers.get('Content-Disposition') || '';
      const match = disp.match(/filename="?([^"]+)"?/i);
      const clsName = classes.find((c) => c.id === selectedClassId)?.display_name || 'Class';
      const subjCode = subjects.find((s) => s.id === selectedSubjectId)?.code || 'Subject';
      const filename = match?.[1] || `${clsName}_${subjCode}_CAMIS.xlsx`.replace(/\s+/g, '_');
      const blob = await resp.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to download CAMIS Excel.');
    } finally {
      setDownloadingCamis(false);
    }
  };

  const standingsStats = React.useMemo(() => {
    const denom = entryMax && entryMax > 0 ? entryMax : maxMark > 0 ? maxMark : 100;
    const half = denom / 2;
    const graded = marks
      .map((m) => {
        if (m.flag !== 'PRESENT' || m.enteredValue.trim() === '') return null;
        const num = Number(m.enteredValue.replace(',', '.'));
        if (Number.isNaN(num)) return null;
        return {
          ...m,
          num,
          pct: Math.round((num / denom) * 1000) / 10,
        };
      })
      .filter((x): x is StudentMark & { num: number; pct: number } => x !== null);

    const belowHalf = graded
      .filter((g) => g.num < half)
      .sort((a, b) => a.num - b.num);
    const passed = graded.filter((g) => g.num >= half);
    const total = graded.reduce((acc, g) => acc + g.num, 0);
    const avg = graded.length > 0 ? Math.round((total / graded.length) * 100) / 100 : 0;
    const avgPct = graded.length > 0 ? Math.round((avg / denom) * 1000) / 10 : 0;
    const highest = graded.length > 0 ? Math.max(...graded.map((g) => g.num)) : 0;
    const lowest = graded.length > 0 ? Math.min(...graded.map((g) => g.num)) : 0;
    const passRate = graded.length > 0 ? Math.round((passed.length / graded.length) * 1000) / 10 : 0;

    return {
      denom,
      half,
      gradedCount: graded.length,
      passedCount: passed.length,
      belowHalfCount: belowHalf.length,
      belowHalf,
      avg,
      avgPct,
      highest,
      lowest,
      passRate,
    };
  }, [marks, maxMark, entryMax]);

  const handleCreateQuiz = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!quizTitle.trim() || !selectedClassId || !selectedSubjectId || !selectedPeriodId) return;
    setCreatingQuiz(true);
    setErrorMsg(null);
    try {
      const created = await apiRequest<ExtraTestItem>('/test-pool', {
        method: 'POST',
        body: JSON.stringify({
          class_id: selectedClassId,
          subject_id: selectedSubjectId,
          period_id: selectedPeriodId,
          title: quizTitle.trim(),
          assessment_type: quizType,
          max_mark: Number(quizMaxMark) || 10,
          conducted_at: quizConductedAt ? new Date(quizConductedAt).toISOString() : undefined,
        }),
      });
      setIsQuizModalOpen(false);
      setQuizTitle('');
      setQuizMaxMark('10');
      setQuizConductedAt(getDefaultLocalDateTime());
      await loadQuizPool();
      setEntryMode('QUIZ');
      setSelectedQuizId(created.id);
      setSaveSuccess(`Recorded "${created.title}" — you can now enter student marks below.`);
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to record quiz/test');
    } finally {
      setCreatingQuiz(false);
    }
  };

  const handleDeleteQuiz = async (quizId: string, title: string) => {
    if (!confirm(`Delete "${title}" and its entered marks?`)) return;
    setErrorMsg(null);
    try {
      await apiRequest(`/test-pool/${quizId}`, { method: 'DELETE' });
      setSaveSuccess(`Deleted "${title}".`);
      await loadQuizPool();
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to delete quiz/test');
    }
  };

  const handleWorkflowAction = async (action: 'submit' | 'verify' | 'return', body: any = {}) => {
    if (!assessmentId) return;
    if (action === 'submit' && missingMarksStudents.length > 0) {
      const preview = missingMarksStudents
        .slice(0, 5)
        .map((m) => m.full_name)
        .join(', ');
      const extra =
        missingMarksStudents.length > 5
          ? ` and ${missingMarksStudents.length - 5} more`
          : '';
      setErrorMsg(
        `Cannot submit to Class Teacher: ${missingMarksStudents.length} PRESENT student(s) are missing marks (${preview}${extra}). Please enter all marks or mark them Absent/Excused.`
      );
      return;
    }
    setErrorMsg(null);
    setSaveSuccess(null);
    try {
      await apiRequest(`/workflow/assessments/${assessmentId}/${action}`, {
        method: 'POST',
        body: JSON.stringify(body),
      });
      setSaveSuccess(
        action === 'submit'
          ? 'Marks submitted to Class Teacher for review.'
          : `Assessment ${action}ed successfully.`
      );
      await loadGrid();
    } catch (err: any) {
      setErrorMsg(err.message || `Failed to ${action} assessment`);
    }
  };

  const handleReopenSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!reopenReason.trim() || !assessmentId) return;
    setErrorMsg(null);
    try {
      await apiRequest(`/workflow/assessments/${assessmentId}/reopen`, {
        method: 'POST',
        body: JSON.stringify({ reason: reopenReason.trim() }),
      });
      setIsReopenModalOpen(false);
      setReopenReason('');
      setSaveSuccess('Assessment formally reopened to DRAFT.');
      await loadGrid();
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to reopen assessment');
    }
  };

  const hasInvalidErrors = marks.some((m) => !validateScore(m.enteredValue).isValid);
  const enteredCount = marks.filter((m) => m.enteredValue.trim() !== '').length;

  return (
    <div>
      <PageHeader
        title="Marks Entry & Verification"
        description="Select a class, subject, and period to pull enrolled students and edit or verify marks."
      >
        <AssessmentWorkflowBadge state={workflowState === 'NOT_ENTERED' ? 'DRAFT' : (workflowState as any)} />

        {assessmentId && (
          <>
            <button
              type="button"
              onClick={() => setShowStandings((v) => !v)}
              className={`flex items-center gap-1.5 px-3 py-2 rounded-lg border font-semibold text-xs shadow-xs transition-colors ${
                showStandings
                  ? 'bg-emerald-50 border-emerald-300 text-emerald-800'
                  : 'bg-white border-slate-300 hover:bg-slate-50 text-slate-700'
              }`}
            >
              <BarChart3 className="w-4 h-4 text-emerald-700" />
              <span>Standings</span>
            </button>
            <button
              type="button"
              onClick={handleDownloadCamis}
              disabled={downloadingCamis}
              className="flex items-center gap-1.5 px-3 py-2 rounded-lg bg-slate-900 hover:bg-slate-800 text-white font-semibold text-xs shadow-xs transition-colors disabled:opacity-50"
            >
              <FileSpreadsheet className="w-4 h-4 text-emerald-400" />
              <span>{downloadingCamis ? 'Exporting...' : 'Download to CAMIS'}</span>
            </button>
          </>
        )}

        {!isLocked && hasPermission('marks.enter') && (
          <>
            <button
              onClick={handleSave}
              disabled={hasInvalidErrors || saving || !assessmentId}
              className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-white border border-slate-300 hover:bg-slate-50 text-slate-700 font-semibold text-xs shadow-xs transition-colors disabled:opacity-50"
            >
              <Save className="w-4 h-4 text-emerald-700" />
              <span>{saving ? 'Saving...' : 'Save Draft'}</span>
            </button>
            <button
              onClick={() => handleWorkflowAction('submit')}
              disabled={hasInvalidErrors || !assessmentId}
              className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-xs shadow-xs transition-colors disabled:opacity-50"
            >
              <Send className="w-4 h-4" />
              <span>Submit to Class Teacher</span>
            </button>
          </>
        )}

        {(workflowState === 'SUBMITTED' || workflowState === 'UNDER_REVIEW') && hasPermission('marks.verify') && (
          <>
            <button
              onClick={() => handleWorkflowAction('return', { comment: 'Returned by DOS for revision' })}
              className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-red-50 border border-red-200 hover:bg-red-100 text-red-700 font-semibold text-xs"
            >
              <RotateCcw className="w-4 h-4" />
              <span>Return</span>
            </button>
            <button
              onClick={() => handleWorkflowAction('verify')}
              className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-xs shadow-xs"
            >
              <CheckCircle2 className="w-4 h-4" />
              <span>Verify Marks</span>
            </button>
          </>
        )}

        {isLocked && (hasRole('PRINCIPAL') || hasRole('DEAN_STUDIES') || hasRole('ADMIN')) && (
          <button
            onClick={() => setIsReopenModalOpen(true)}
            className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-amber-50 border border-amber-300 hover:bg-amber-100 text-amber-800 font-semibold text-xs"
          >
            <Unlock className="w-4 h-4" />
            <span>Reopen (Audited)</span>
          </button>
        )}
      </PageHeader>

      {errorMsg && (
        <div className="mb-4 p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {saveSuccess && (
        <div className="mb-4 p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 text-emerald-600" />
          <span>{saveSuccess}</span>
        </div>
      )}

      {showStandings && standingsStats.gradedCount > 0 && (
        <div className="mb-6 bg-white p-5 rounded-xl border border-emerald-200 shadow-xs">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
            <div>
              <h3 className="font-bold text-slate-900 text-sm flex items-center gap-2">
                <BarChart3 className="w-4 h-4 text-emerald-700" />
                <span>Student Standings Analytics (Saved Assessment)</span>
              </h3>
              <p className="text-xs text-slate-500">
                Pass mark (&ge; 50%): <strong>{standingsStats.half} / {standingsStats.denom}</strong> &middot; {standingsStats.gradedCount} student(s) graded
              </p>
            </div>
            <button
              type="button"
              onClick={() => setShowStandings(false)}
              className="text-xs font-semibold text-slate-500 hover:text-slate-800 px-2 py-1 rounded-md hover:bg-slate-100"
            >
              Hide
            </button>
          </div>

          <div className="grid grid-cols-2 md:grid-cols-5 gap-3 mb-4">
            <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
              <div className="text-[11px] font-semibold text-slate-500 uppercase">Class Average</div>
              <div className="text-lg font-bold text-slate-900 mt-0.5">
                {standingsStats.avg} <span className="text-xs font-normal text-slate-500">/ {standingsStats.denom}</span>
              </div>
              <div className="text-xs font-semibold text-emerald-700">{standingsStats.avgPct}%</div>
            </div>
            <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200">
              <div className="text-[11px] font-semibold text-emerald-700 uppercase">Passed (&ge; 50%)</div>
              <div className="text-lg font-bold text-emerald-900 mt-0.5">{standingsStats.passedCount}</div>
              <div className="text-xs font-semibold text-emerald-700">{standingsStats.passRate}% of class</div>
            </div>
            <div className="p-3 rounded-lg bg-rose-50 border border-rose-200">
              <div className="text-[11px] font-semibold text-rose-700 uppercase">Below Half (&lt; 50%)</div>
              <div className="text-lg font-bold text-rose-900 mt-0.5">{standingsStats.belowHalfCount}</div>
              <div className="text-xs font-semibold text-rose-700">
                {(100 - standingsStats.passRate).toFixed(1)}% need support
              </div>
            </div>
            <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
              <div className="text-[11px] font-semibold text-slate-500 uppercase">Highest Mark</div>
              <div className="text-lg font-bold text-slate-900 mt-0.5">{standingsStats.highest}</div>
              <div className="text-xs text-slate-500">out of {standingsStats.denom}</div>
            </div>
            <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
              <div className="text-[11px] font-semibold text-slate-500 uppercase">Lowest Mark</div>
              <div className="text-lg font-bold text-slate-900 mt-0.5">{standingsStats.lowest}</div>
              <div className="text-xs text-slate-500">out of {standingsStats.denom}</div>
            </div>
          </div>

          {/* Visual Pass vs Below-Half Standings Bar */}
          <div className="mb-4">
            <div className="w-full h-3 rounded-full bg-rose-200 overflow-hidden flex">
              <div
                className="h-full bg-emerald-600 transition-all"
                style={{ width: `${standingsStats.passRate}%` }}
                title={`Passed: ${standingsStats.passedCount}`}
              />
            </div>
          </div>

          {standingsStats.belowHalfCount > 0 ? (
            <div className="border border-rose-200 rounded-lg overflow-hidden">
              <div className="bg-rose-50 px-3 py-2 text-xs font-bold text-rose-900 flex items-center gap-1.5">
                <AlertTriangle className="w-3.5 h-3.5 text-rose-600" />
                <span>Students Below Half (&lt; {standingsStats.half}) — {standingsStats.belowHalfCount} student(s)</span>
              </div>
              <div className="max-h-48 overflow-y-auto divide-y divide-rose-100">
                {standingsStats.belowHalf.map((st) => (
                  <div key={st.enrollment_id} className="px-3 py-2 flex items-center justify-between text-xs">
                    <div>
                      <span className="font-semibold text-slate-800">{st.full_name}</span>
                      <span className="ml-2 text-[11px] font-mono text-slate-400">{st.admission_no}</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="font-bold text-rose-700">
                        {st.num} / {standingsStats.denom}
                      </span>
                      <span className="px-2 py-0.5 rounded-full bg-rose-100 text-rose-800 font-bold">
                        {st.pct}%
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-xs font-semibold text-emerald-800">
              All graded students scored at least 50% (&ge; {standingsStats.half}).
            </div>
          )}
        </div>
      )}

      {/* Selectors Bar */}
      <div className="bg-white p-4 rounded-xl shadow-xs border border-slate-200 mb-6 grid grid-cols-1 md:grid-cols-4 gap-4 items-center">
        <div>
          <label className="block text-xs font-semibold text-slate-500 uppercase mb-1">Class Section</label>
          <select
            value={selectedClassId}
            onChange={(e) => setSelectedClassId(Number(e.target.value))}
            className="w-full text-sm font-semibold p-2 border border-slate-300 rounded-lg text-slate-800 bg-white"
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
            className="w-full text-sm font-semibold p-2 border border-slate-300 rounded-lg text-slate-800 bg-white"
          >
            {availableSubjects.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name || s.code}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-500 uppercase mb-1">Assessment Period</label>
          <select
            value={selectedPeriodId}
            onChange={(e) => setSelectedPeriodId(Number(e.target.value))}
            className="w-full text-sm font-semibold p-2 border border-slate-300 rounded-lg text-slate-800 bg-white"
          >
            {periods.map((p) => (
              <option key={p.id} value={p.id}>
                {p.label}
              </option>
            ))}
          </select>
        </div>

        <div className="bg-slate-50 p-2.5 rounded-lg border border-slate-200 flex items-center justify-between">
          <div>
            <div className="text-[11px] font-semibold text-slate-500 uppercase">Max Mark</div>
            <div className="text-base font-bold text-emerald-800 font-mono">
              / {maxMark} {entryMax ? `(Entry / ${entryMax})` : ''}
            </div>
          </div>
          <Calculator className="w-5 h-5 text-emerald-600" />
        </div>
      </div>

      {/* Mode Switcher: Period Report Marks vs Class Quizzes & Tests */}
      <div className="bg-white rounded-xl shadow-xs border border-slate-200 p-4 mb-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            {(() => {
              const examPeriod = periods.find(
                (p) => p.kind === 'END_TERM_EXAM' || p.label.toLowerCase().includes('exam')
              );
              const firstPeriodic = periods.find((p) => p.kind === 'PERIODIC') || periods[0];
              const isExamSelected =
                entryMode === 'REPORT' && examPeriod !== undefined && selectedPeriodId === examPeriod.id;

              return (
                <>
                  <button
                    type="button"
                    onClick={() => {
                      setEntryMode('REPORT');
                      if (isExamSelected && firstPeriodic) {
                        setSelectedPeriodId(firstPeriodic.id);
                      }
                    }}
                    className={`flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-bold transition-colors ${
                      entryMode === 'REPORT' && !isExamSelected
                        ? 'bg-emerald-700 text-white shadow-xs'
                        : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                    }`}
                  >
                    <CheckCircle2 className="w-4 h-4" />
                    <span>Period Report Marks (DOS)</span>
                  </button>
                  {examPeriod && (
                    <button
                      type="button"
                      onClick={() => {
                        setEntryMode('REPORT');
                        setSelectedPeriodId(examPeriod.id);
                      }}
                      className={`flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-bold transition-colors ${
                        isExamSelected
                          ? 'bg-amber-600 text-white shadow-xs'
                          : 'bg-amber-50 text-amber-900 border border-amber-200 hover:bg-amber-100'
                      }`}
                    >
                      <Award className="w-4 h-4" />
                      <span>Record Final End-Term Exam</span>
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => setEntryMode('QUIZ')}
                    className={`flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-bold transition-colors ${
                      entryMode === 'QUIZ'
                        ? 'bg-emerald-700 text-white shadow-xs'
                        : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                    }`}
                  >
                    <ListChecks className="w-4 h-4" />
                    <span>Class Quizzes & Tests ({quizPool.length})</span>
                  </button>
                </>
              );
            })()}
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => {
                setQuizConductedAt(getDefaultLocalDateTime());
                setIsQuizModalOpen(true);
              }}
              className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold shadow-xs transition-colors"
            >
              <Plus className="w-4 h-4" />
              <span>Record Quiz / Test</span>
            </button>
            <Link
              to={`/selections?class_id=${selectedClassId}&subject_id=${selectedSubjectId}&period_id=${selectedPeriodId}`}
              className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-emerald-50 hover:bg-emerald-100 text-emerald-800 border border-emerald-200 text-xs font-semibold transition-colors"
            >
              <Sliders className="w-4 h-4" />
              <span>Pick & Average for DOS Report</span>
            </Link>
          </div>
        </div>

        {entryMode === 'QUIZ' && (
          <div className="mt-4 pt-4 border-t border-slate-100">
            {quizPool.length === 0 ? (
              <div className="text-center py-6 bg-slate-50 rounded-lg border border-dashed border-slate-300">
                <p className="text-sm font-semibold text-slate-700">No class quizzes or tests recorded yet for this period.</p>
                <p className="text-xs text-slate-500 mt-1">
                  Click <strong>Record Quiz / Test</strong> to log quizzes or tests with the date & time they were done, then enter marks for each student.
                </p>
              </div>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
                {quizPool.map((q) => {
                  const isSelected = q.id === selectedQuizId;
                  const dtLabel = q.conducted_at
                    ? new Date(q.conducted_at).toLocaleString([], {
                        year: 'numeric',
                        month: 'short',
                        day: 'numeric',
                        hour: '2-digit',
                        minute: '2-digit',
                      })
                    : q.held_on || 'No date';
                  return (
                    <div
                      key={q.id}
                      onClick={() => setSelectedQuizId(q.id)}
                      className={`cursor-pointer rounded-xl border p-3 transition-all ${
                        isSelected
                          ? 'border-emerald-600 bg-emerald-50/70 ring-1 ring-emerald-500'
                          : 'border-slate-200 bg-white hover:border-slate-300'
                      }`}
                    >
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <div className="flex items-center gap-1.5">
                            <span className="px-1.5 py-0.5 rounded bg-slate-800 text-white text-[10px] font-bold">
                              {q.assessment_type}
                            </span>
                            <span className="text-xs font-mono font-bold text-emerald-700">/ {q.max_mark}</span>
                          </div>
                          <div className="font-bold text-slate-900 text-sm mt-1">{q.title}</div>
                        </div>
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            handleDeleteQuiz(q.id, q.title);
                          }}
                          className="p-1 text-slate-400 hover:text-red-600 rounded"
                          title="Delete quiz/test"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                      <div className="mt-2 flex items-center justify-between text-[11px] text-slate-500">
                        <span className="flex items-center gap-1">
                          <Clock className="w-3 h-3" />
                          {dtLabel}
                        </span>
                        <span className="font-semibold text-slate-700">
                          {q.marks_count}/{q.enrolled_count} marks
                        </span>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        )}
      </div>

      {isLocked && (
        <div className="mb-4 p-3 rounded-lg bg-slate-100 border border-slate-300 text-slate-700 text-xs flex items-center gap-2 font-medium">
          <Lock className="w-4 h-4 text-slate-500" />
          <span>
            This assessment is in <strong>{workflowState}</strong> state. Marks cannot be edited directly without formal reopening.
          </span>
        </div>
      )}

      {/* Marks Entry Grid */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden">
        <div className="p-3 px-4 bg-slate-50 border-b border-slate-200 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-600">
          <div className="flex flex-wrap items-center gap-2">
            <span>
              Showing <strong>{marks.length}</strong> enrolled students ({enteredCount} entered)
            </span>
            {marks.length > 0 && missingMarksStudents.length > 0 && (
              <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-amber-100 text-amber-800 font-semibold border border-amber-200">
                {missingMarksStudents.length} missing mark{missingMarksStudents.length === 1 ? '' : 's'}
              </span>
            )}
            {marks.length > 0 && missingMarksStudents.length === 0 && (
              <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-emerald-100 text-emerald-800 font-semibold border border-emerald-200">
                All students marked
              </span>
            )}
          </div>
          <span className="font-mono text-slate-500">Comma decimals (e.g. "28,43") auto-normalise</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-xs font-semibold text-slate-500 uppercase">
                <th className="py-2.5 px-4 w-12 text-center">#</th>
                <th className="py-2.5 px-4 w-32">Admission No</th>
                <th className="py-2.5 px-4">Student Name</th>
                <th className="py-2.5 px-4 w-36 text-center">Mark (/ {entryMax ?? maxMark})</th>
                <th className="py-2.5 px-4 w-36">Attendance Flag</th>
                <th className="py-2.5 px-4">Claim / Remark Note</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-sm">
              {loading ? (
                <tr>
                  <td colSpan={6} className="py-10 text-center text-slate-400">
                    Loading students & marks for selected period...
                  </td>
                </tr>
              ) : marks.length === 0 ? (
                <tr>
                  <td colSpan={6} className="py-10 text-center text-slate-400">
                    No enrolled students found in this class yet.
                  </td>
                </tr>
              ) : (
                marks.map((m, idx) => {
                  const valCheck = validateScore(m.enteredValue);
                  return (
                    <tr key={m.enrollment_id} className="hover:bg-slate-50/70 transition-colors">
                      <td className="py-2 px-4 text-center font-mono text-xs text-slate-500">{idx + 1}</td>
                      <td className="py-2 px-4 font-mono text-xs text-emerald-700 font-semibold">
                        {m.admission_no || '—'}
                      </td>
                      <td className="py-2 px-4 font-semibold text-slate-800">{m.full_name}</td>
                      <td className="py-2 px-4 text-center">
                        <div className="relative">
                          <input
                            type="text"
                            disabled={isLocked || m.flag === 'ABSENT' || m.flag === 'EXCUSED'}
                            value={m.enteredValue}
                            onChange={(e) => handleMarkChange(idx, e.target.value)}
                            placeholder="Blank"
                            className={`w-24 text-center font-mono text-sm py-1 px-2 rounded-md border focus:outline-hidden focus:ring-2 ${
                              !valCheck.isValid
                                ? 'border-red-500 bg-red-50 text-red-700 focus:ring-red-400'
                                : m.hasWarning
                                ? 'border-amber-400 bg-amber-50 text-amber-800 focus:ring-amber-400'
                                : 'border-slate-300 bg-white text-slate-900 focus:ring-emerald-500'
                            } disabled:bg-slate-100 disabled:text-slate-400`}
                          />
                          {!valCheck.isValid && (
                            <div className="text-[10px] text-red-600 font-semibold mt-0.5">{valCheck.error}</div>
                          )}
                          {valCheck.isValid && m.hasWarning && (
                            <div className="text-[10px] text-amber-600 font-medium mt-0.5 flex items-center justify-center gap-0.5">
                              <AlertTriangle className="w-2.5 h-2.5" /> Comma normalised
                            </div>
                          )}
                        </div>
                      </td>
                      <td className="py-2 px-4">
                        <select
                          disabled={isLocked}
                          value={m.flag}
                          onChange={(e) => handleFlagChange(idx, e.target.value)}
                          className="text-xs font-semibold p-1.5 border border-slate-300 rounded-md bg-white text-slate-700 disabled:bg-slate-100"
                        >
                          <option value="PRESENT">PRESENT</option>
                          <option value="ABSENT">ABSENT</option>
                          <option value="EXCUSED">EXCUSED</option>
                          <option value="EXEMPT">EXEMPT</option>
                          <option value="MALPRACTICE">MALPRACTICE</option>
                        </select>
                      </td>
                      <td className="py-2 px-4">
                        <input
                          type="text"
                          disabled={isLocked}
                          value={m.remarks}
                          onChange={(e) => handleRemarksChange(idx, e.target.value)}
                          placeholder="Optional claim / remark..."
                          className="w-full text-xs px-2 py-1 border border-slate-200 rounded-md bg-white disabled:bg-slate-100"
                        />
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Formal Reopen Modal */}
      {isReopenModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4">
          <div className="bg-white rounded-xl shadow-xl border border-slate-200 w-full max-w-md p-6">
            <h3 className="font-bold text-slate-900 text-base mb-1">Formal Assessment Reopening</h3>
            <p className="text-xs text-slate-500 mb-4">
              Reopening an assessment from <strong>{workflowState}</strong> to <strong>DRAFT</strong> is audited with your ID and reason.
            </p>
            <form onSubmit={handleReopenSubmit} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Justification Reason</label>
                <textarea
                  required
                  rows={3}
                  value={reopenReason}
                  onChange={(e) => setReopenReason(e.target.value)}
                  placeholder="e.g. Student claim verified by DOS..."
                  className="w-full p-2.5 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-amber-500"
                />
              </div>
              <div className="flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setIsReopenModalOpen(false)}
                  className="px-4 py-2 text-xs font-semibold text-slate-600 hover:text-slate-800"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 rounded-lg bg-amber-600 hover:bg-amber-700 text-white text-xs font-semibold"
                >
                  Authorize Reopen
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Record New Quiz / Test Modal */}
      {isQuizModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4">
          <div className="bg-white rounded-xl shadow-xl border border-slate-200 w-full max-w-md p-6">
            <h3 className="font-bold text-slate-900 text-base mb-1">Record Class Quiz / Test</h3>
            <p className="text-xs text-slate-500 mb-4">
              Log a quiz, test, or assignment for this class, subject, and period with the exact date and time it was done.
            </p>
            <form onSubmit={handleCreateQuiz} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Title</label>
                <input
                  type="text"
                  required
                  value={quizTitle}
                  onChange={(e) => setQuizTitle(e.target.value)}
                  placeholder="e.g. Quiz 1: Quadratic Equations"
                  className="w-full p-2.5 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-emerald-500"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Type</label>
                  <select
                    value={quizType}
                    onChange={(e) => setQuizType(e.target.value)}
                    className="w-full p-2.5 text-sm border border-slate-300 rounded-lg bg-white"
                  >
                    <option value="QUIZ">Quiz</option>
                    <option value="TEST">Test</option>
                    <option value="CAT">CAT</option>
                    <option value="ASSIGNMENT">Assignment</option>
                    <option value="PRACTICAL">Practical</option>
                    <option value="PROJECT">Project</option>
                    <option value="ORAL">Oral</option>
                    <option value="OTHER">Other</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Max Mark</label>
                  <input
                    type="number"
                    min="1"
                    max="1000"
                    step="0.5"
                    required
                    value={quizMaxMark}
                    onChange={(e) => setQuizMaxMark(e.target.value)}
                    className="w-full p-2.5 text-sm border border-slate-300 rounded-lg font-mono"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Date & Time Done</label>
                <input
                  type="datetime-local"
                  required
                  value={quizConductedAt}
                  onChange={(e) => setQuizConductedAt(e.target.value)}
                  className="w-full p-2.5 text-sm border border-slate-300 rounded-lg"
                />
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setIsQuizModalOpen(false)}
                  className="px-4 py-2 text-xs font-semibold text-slate-600 hover:text-slate-800"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={creatingQuiz}
                  className="px-4 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white text-xs font-semibold disabled:opacity-50"
                >
                  {creatingQuiz ? 'Saving...' : 'Create & Enter Marks'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
