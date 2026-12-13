import React, { useEffect, useState } from 'react';
import { PageHeader } from '@/components/common/PageHeader';
import { apiRequest } from '@/lib/api';
import { ClipboardCheck, X } from 'lucide-react';

interface DosClassOption {
  id: number;
  display_name: string;
  class_teacher_name: string | null;
}

interface DosAssessment {
  id: string;
  class_section_id: number;
  class_name: string;
  subject_code: string;
  subject_name: string;
  assessment_name: string;
  max_mark: number;
  state: string;
  teacher_name: string | null;
  class_teacher_name: string | null;
  enrolled_count: number;
  marks_entered_count: number;
  missing_marks_count: number;
}

export const SubmittedMarksPage: React.FC = () => {
  const [classes, setClasses] = useState<DosClassOption[]>([]);
  const [selectedClassId, setSelectedClassId] = useState<number>(0); // 0 = All Classes
  const [assessments, setAssessments] = useState<DosAssessment[]>([]);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [marksModal, setMarksModal] = useState<{ assessment: any; students: any[] } | null>(null);

  const loadData = async (cid?: number) => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const qs = cid && cid > 0 ? `?class_id=${cid}` : '';
      const res = await apiRequest<{ classes: DosClassOption[]; assessments: DosAssessment[] }>(
        `/workflow/dos/assessments${qs}`
      );
      setClasses(res.classes || []);
      setAssessments(res.assessments || []);
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to load submitted marks.');
      setAssessments([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData(0);
  }, []);

  const handleViewMarks = async (assessmentId: string) => {
    setBusyId(assessmentId);
    setStatusMsg(null);
    setErrorMsg(null);
    try {
      const res = await apiRequest<{ assessment: any; students: any[] }>(
        `/workflow/dos/assessments/${assessmentId}/marks`
      );
      setMarksModal(res);
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to load assessment marks.');
    } finally {
      setBusyId(null);
    }
  };

  const handleVerify = async (assessmentId: string) => {
    setBusyId(assessmentId);
    setStatusMsg(null);
    setErrorMsg(null);
    try {
      await apiRequest(`/workflow/assessments/${assessmentId}/verify`, {
        method: 'POST',
        body: JSON.stringify({ comment: 'Verified by DOS' }),
      });
      setStatusMsg('Assessment verified by DOS.');
      await loadData(selectedClassId);
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to verify assessment.');
    } finally {
      setBusyId(null);
    }
  };

  const handleRequestChange = async (assessmentId: string) => {
    const reason = window.prompt('Enter student claim or reason for requesting a mark change:');
    if (!reason || !reason.trim()) return;
    setBusyId(assessmentId);
    setStatusMsg(null);
    setErrorMsg(null);
    try {
      await apiRequest(`/workflow/assessments/${assessmentId}/request-change`, {
        method: 'POST',
        body: JSON.stringify({ comment: reason.trim() }),
      });
      setStatusMsg('Change request sent back to teacher.');
      await loadData(selectedClassId);
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to send change request.');
    } finally {
      setBusyId(null);
    }
  };

  const pendingCount = assessments.filter((a) => a.state === 'UNDER_REVIEW').length;

  return (
    <div>
      <PageHeader
        title="Submitted Marks Review"
        description="Review marks verified and approved by Class Teachers class by class, inspect student scores, verify, or request changes."
      >
        <div className="flex items-center gap-2">
          <span className="px-2.5 py-1 rounded-full bg-purple-100 text-purple-800 text-xs font-semibold">
            {pendingCount} Pending DOS Verification
          </span>
          <select
            value={selectedClassId}
            onChange={(e) => {
              const cid = Number(e.target.value);
              setSelectedClassId(cid);
              loadData(cid);
            }}
            className="text-xs font-semibold p-2 border border-slate-300 rounded-lg bg-white text-slate-800 min-w-[200px]"
          >
            <option value={0}>All Classes ({classes.length})</option>
            {classes.map((c) => (
              <option key={c.id} value={c.id}>
                {c.display_name} {c.class_teacher_name ? `(CT: ${c.class_teacher_name})` : '(No CT)'}
              </option>
            ))}
          </select>
        </div>
      </PageHeader>

      {errorMsg && (
        <div className="mb-4 p-3 rounded-lg bg-red-50 border border-red-200 text-xs font-medium text-red-700">
          {errorMsg}
        </div>
      )}

      {statusMsg && (
        <div className="mb-4 p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-xs font-medium text-emerald-900">
          {statusMsg}
        </div>
      )}

      <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-xs">
        <div className="flex items-center justify-between mb-4">
          <h2 className="font-bold text-slate-900 text-base flex items-center gap-2">
            <ClipboardCheck className="w-5 h-5 text-emerald-700" />
            <span>Class-by-Class Marks Review (Approved by Class Teachers)</span>
          </h2>
          <span className="text-xs text-slate-500">{assessments.length} assessment(s)</span>
        </div>

        {loading ? (
          <div className="text-center py-10 text-xs text-slate-400">Loading submitted marks...</div>
        ) : assessments.length === 0 ? (
          <div className="text-center py-10 text-xs text-slate-400 bg-slate-50 rounded-lg border border-dashed border-slate-200">
            No Class-Teacher-approved marks submitted {selectedClassId > 0 ? 'for this class ' : ''}yet.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase font-semibold">
                  <th className="py-2.5 px-3">Class</th>
                  <th className="py-2.5 px-3">Subject</th>
                  <th className="py-2.5 px-3">Assessment</th>
                  <th className="py-2.5 px-3">Subject Teacher</th>
                  <th className="py-2.5 px-3 text-center">Marks Entered</th>
                  <th className="py-2.5 px-3 text-center">Status</th>
                  <th className="py-2.5 px-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {assessments.map((a) => (
                  <tr key={a.id} className="hover:bg-slate-50">
                    <td className="py-2.5 px-3 font-semibold text-slate-800">{a.class_name}</td>
                    <td className="py-2.5 px-3">
                      <div className="font-semibold text-slate-800">{a.subject_name || a.subject_code}</div>
                    </td>
                    <td className="py-2.5 px-3 text-slate-700">
                      {a.assessment_name} <span className="text-slate-400">(/ {a.max_mark})</span>
                    </td>
                    <td className="py-2.5 px-3 text-slate-600">{a.teacher_name || '—'}</td>
                    <td className="py-2.5 px-3 text-center">
                      <span
                        className={`inline-flex px-2 py-0.5 rounded-full font-semibold ${
                          a.missing_marks_count > 0
                            ? 'bg-amber-100 text-amber-800'
                            : 'bg-emerald-100 text-emerald-800'
                        }`}
                      >
                        {a.marks_entered_count}/{a.enrolled_count}
                      </span>
                    </td>
                    <td className="py-2.5 px-3 text-center">
                      <span
                        className={`inline-block px-2 py-0.5 rounded-full font-semibold ${
                          a.state === 'UNDER_REVIEW'
                            ? 'bg-purple-100 text-purple-800'
                            : a.state === 'SUBMITTED'
                            ? 'bg-blue-100 text-blue-800'
                            : a.state === 'VERIFIED' || a.state === 'APPROVED' || a.state === 'PUBLISHED'
                            ? 'bg-emerald-100 text-emerald-800'
                            : 'bg-slate-100 text-slate-600'
                        }`}
                      >
                        {a.state === 'UNDER_REVIEW' ? 'CT APPROVED' : a.state}
                      </span>
                    </td>
                    <td className="py-2.5 px-3 text-right">
                      <div className="inline-flex items-center gap-1.5">
                        <button
                          type="button"
                          disabled={busyId === a.id}
                          onClick={() => handleViewMarks(a.id)}
                          className="px-2.5 py-1 rounded-md bg-slate-100 hover:bg-slate-200 text-slate-800 font-semibold"
                        >
                          View Marks
                        </button>
                        {(a.state === 'UNDER_REVIEW' || (a.state === 'SUBMITTED' && !a.class_teacher_name)) && (
                          <button
                            type="button"
                            disabled={busyId === a.id}
                            onClick={() => handleVerify(a.id)}
                            className="px-2.5 py-1 rounded-md bg-emerald-700 hover:bg-emerald-800 text-white font-semibold"
                          >
                            Verify
                          </button>
                        )}
                        {['SUBMITTED', 'UNDER_REVIEW', 'VERIFIED', 'APPROVED', 'PUBLISHED'].includes(a.state) && (
                          <button
                            type="button"
                            disabled={busyId === a.id}
                            onClick={() => handleRequestChange(a.id)}
                            className="px-2.5 py-1 rounded-md bg-amber-50 hover:bg-amber-100 text-amber-800 border border-amber-200 font-semibold"
                          >
                            Request Change
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {marksModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl shadow-xl border border-slate-200 w-full max-w-3xl max-h-[85vh] flex flex-col overflow-hidden">
            <div className="p-4 border-b border-slate-200 flex items-center justify-between bg-slate-50">
              <div>
                <h3 className="font-bold text-slate-900 text-sm">
                  {marksModal.assessment.class_name} — {marksModal.assessment.subject_name || marksModal.assessment.subject_code} ({marksModal.assessment.assessment_name})
                </h3>
                <p className="text-xs text-slate-500">
                  Max Mark: {marksModal.assessment.max_mark} | State: {marksModal.assessment.state}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setMarksModal(null)}
                className="p-1.5 rounded-lg hover:bg-slate-200 text-slate-500"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="p-4 overflow-y-auto">
              <table className="w-full text-left border-collapse text-xs">
                <thead>
                  <tr className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase font-semibold">
                    <th className="py-2 px-3">#</th>
                    <th className="py-2 px-3">Admission No</th>
                    <th className="py-2 px-3">Student Name</th>
                    <th className="py-2 px-3 text-center">Mark (/ {marksModal.assessment.max_mark})</th>
                    <th className="py-2 px-3">Comment</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {marksModal.students.map((st, idx) => (
                    <tr key={st.student_id}>
                      <td className="py-2 px-3 text-slate-400">{idx + 1}</td>
                      <td className="py-2 px-3 font-mono text-slate-600">{st.admission_no || '—'}</td>
                      <td className="py-2 px-3 font-semibold text-slate-800">{st.full_name}</td>
                      <td className="py-2 px-3 text-center font-bold">
                        {st.is_absent ? (
                          <span className="text-amber-700">ABS</span>
                        ) : st.raw_mark !== null && st.raw_mark !== undefined ? (
                          st.raw_mark
                        ) : (
                          <span className="text-red-600">Missing</span>
                        )}
                      </td>
                      <td className="py-2 px-3 text-slate-500">{st.comment || '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
