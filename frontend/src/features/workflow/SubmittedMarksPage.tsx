import React, { useEffect, useState } from 'react';
import { PageHeader } from '@/components/common/PageHeader';
import { useAuth } from '@/features/auth/AuthContext';
import { API_BASE_URL, apiRequest, getStoredToken } from '@/lib/api';
import { ClipboardCheck, FileSpreadsheet, Printer, X } from 'lucide-react';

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

interface CtClassOption {
  id: string;
  code: string;
  name: string;
}

interface CtAssessment {
  id: string;
  class_section_id: string;
  class_code: string;
  class_name: string;
  subject_code: string;
  subject_name: string | null;
  assessment_name: string;
  max_mark: number;
  state: string;
  teacher_name: string | null;
  enrolled_count: number;
  marks_entered_count: number;
  missing_marks_count: number;
}

export const SubmittedMarksPage: React.FC = () => {
  const { hasRole } = useAuth();
  const isLeadership = hasRole('ADMIN') || hasRole('PRINCIPAL') || hasRole('DEAN_STUDIES');

  // Leadership (DOS / Principal / Admin) state
  const [classes, setClasses] = useState<DosClassOption[]>([]);
  const [selectedClassId, setSelectedClassId] = useState<number>(0);
  const [assessments, setAssessments] = useState<DosAssessment[]>([]);

  // Class Teacher state
  const [ctClasses, setCtClasses] = useState<CtClassOption[]>([]);
  const [ctAssessments, setCtAssessments] = useState<CtAssessment[]>([]);

  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [marksModal, setMarksModal] = useState<{ assessment: any; students: any[] } | null>(null);

  const loadDosData = async (cid?: number) => {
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

  const loadClassTeacherData = async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await apiRequest<{ classes: CtClassOption[]; assessments: CtAssessment[] }>(
        '/workflow/class-teacher/assessments'
      );
      setCtClasses(res.classes || []);
      setCtAssessments(res.assessments || []);
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to load class submitted marks.');
      setCtAssessments([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (isLeadership) {
      loadDosData(0);
    } else {
      loadClassTeacherData();
    }
  }, [isLeadership]);

  const handleViewMarks = async (assessmentId: string) => {
    setBusyId(assessmentId);
    setStatusMsg(null);
    setErrorMsg(null);
    try {
      const endpoint = isLeadership
        ? `/workflow/dos/assessments/${assessmentId}/marks`
        : `/workflow/class-teacher/assessments/${assessmentId}/marks`;
      const res = await apiRequest<{ assessment: any; students: any[] }>(endpoint);
      setMarksModal(res);
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to load assessment marks.');
    } finally {
      setBusyId(null);
    }
  };

  const handleDosVerify = async (assessmentId: string) => {
    setBusyId(assessmentId);
    setStatusMsg(null);
    setErrorMsg(null);
    try {
      await apiRequest(`/workflow/assessments/${assessmentId}/verify`, {
        method: 'POST',
        body: JSON.stringify({ comment: 'Verified by DOS' }),
      });
      setStatusMsg('Assessment verified by DOS.');
      await loadDosData(selectedClassId);
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to verify assessment.');
    } finally {
      setBusyId(null);
    }
  };

  const handleDosRequestChange = async (assessmentId: string) => {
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
      await loadDosData(selectedClassId);
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to send change request.');
    } finally {
      setBusyId(null);
    }
  };

  const handleCtApprove = async (assessmentId: string) => {
    setBusyId(assessmentId);
    setStatusMsg(null);
    setErrorMsg(null);
    try {
      await apiRequest(`/workflow/assessments/${assessmentId}/class-teacher-approve`, {
        method: 'POST',
        body: JSON.stringify({ comment: 'Verified and approved by Class Teacher' }),
      });
      setStatusMsg('Assessment approved and forwarded to DOS.');
      await loadClassTeacherData();
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to approve assessment.');
    } finally {
      setBusyId(null);
    }
  };

  const handleCtReject = async (assessmentId: string) => {
    const reason = window.prompt('Enter reason for returning marks to subject teacher:');
    if (!reason || !reason.trim()) return;
    setBusyId(assessmentId);
    setStatusMsg(null);
    setErrorMsg(null);
    try {
      await apiRequest(`/workflow/assessments/${assessmentId}/class-teacher-return`, {
        method: 'POST',
        body: JSON.stringify({ comment: reason.trim() }),
      });
      setStatusMsg('Assessment rejected and returned to subject teacher.');
      await loadClassTeacherData();
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to return assessment.');
    } finally {
      setBusyId(null);
    }
  };

  const handleDownloadClassExcel = async (classId: string, classCode: string) => {
    setErrorMsg(null);
    try {
      const token = getStoredToken();
      const resp = await fetch(`${API_BASE_URL}/workflow/class-teacher/classes/${classId}/marks-excel`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (!resp.ok) {
        const errData = await resp.json().catch(() => ({}));
        throw new Error(errData.detail || 'Failed to download periodic marks Excel.');
      }
      const blob = await resp.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${classCode.replace(/\s+/g, '_')}_Periodic_Marks.xlsx`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to download periodic marks Excel.');
    }
  };

  const handlePrintClassPeriodicReport = async (classId: string, classCode: string) => {
    setErrorMsg(null);
    try {
      const data = await apiRequest<{
        class_name: string;
        class_teacher_name: string;
        assessments: Array<{ id: string; subject_name: string; assessment_name: string; max_mark: number }>;
        students: Array<{
          rank: number;
          admission_no: string;
          full_name: string;
          marks: Record<string, number | string | null>;
          total_obtained: number | null;
          total_max: number | null;
          percentage: number | null;
        }>;
      }>(`/workflow/class-teacher/classes/${classId}/periodic-report`);

      const esc = (s: unknown) =>
        String(s ?? '')
          .replace(/&/g, '&amp;')
          .replace(/</g, '&lt;')
          .replace(/>/g, '&gt;')
          .replace(/"/g, '&quot;');

      const assessCols = data.assessments || [];
      const headerCols = assessCols
        .map((a) => `<th>${esc(a.subject_name)}<br/><small>${esc(a.assessment_name)} (/${a.max_mark})</small></th>`)
        .join('');

      const rowsHtml = (data.students || [])
        .map((st) => {
          const markCells = assessCols
            .map((a) => {
              const v = st.marks?.[a.id];
              return `<td class="num">${v === null || v === undefined ? '—' : esc(v)}</td>`;
            })
            .join('');
          return `
            <tr>
              <td class="num"><strong>${st.rank}</strong></td>
              <td>${esc(st.admission_no || '—')}</td>
              <td>${esc(st.full_name)}</td>
              ${markCells}
              <td class="num"><strong>${st.total_obtained !== null ? st.total_obtained : '—'}</strong></td>
              <td class="num">${st.total_max !== null ? st.total_max : '—'}</td>
              <td class="num"><strong>${st.percentage !== null ? `${st.percentage}%` : '—'}</strong></td>
            </tr>
          `;
        })
        .join('');

      const win = window.open('', '_blank', 'width=1100,height=800');
      if (!win) {
        setErrorMsg('Please allow pop-ups to print the periodic report.');
        return;
      }
      win.document.open();
      win.document.write(`
        <!doctype html>
        <html>
          <head>
            <meta charset="utf-8" />
            <title>${esc(data.class_name || classCode)} - Periodic Report</title>
            <style>
              @page { size: A4 landscape; margin: 12mm; }
              body { font-family: Arial, Helvetica, sans-serif; color: #0f172a; margin: 0; padding: 16px; font-size: 11px; }
              .hdr { display: flex; justify-content: space-between; align-items: flex-end; border-bottom: 2px solid #0f4c5c; padding-bottom: 8px; margin-bottom: 12px; }
              .hdr h1 { margin: 0; font-size: 16px; color: #0f4c5c; }
              .hdr p { margin: 2px 0 0; font-size: 11px; color: #475569; }
              table { width: 100%; border-collapse: collapse; }
              th, td { border: 1px solid #cbd5e1; padding: 5px 6px; text-align: left; }
              th { background: #0f4c5c; color: #ffffff; font-size: 10px; text-align: center; }
              th small { font-weight: normal; opacity: 0.9; }
              td.num { text-align: center; }
              tr:nth-child(even) { background: #f8fafc; }
              .no-print { margin-bottom: 10px; }
              @media print { .no-print { display: none; } body { padding: 0; } }
            </style>
          </head>
          <body>
            <div class="no-print">
              <button onclick="window.print()" style="padding:6px 14px;background:#0f4c5c;color:#fff;border:none;border-radius:6px;cursor:pointer;font-weight:bold;">Print Report</button>
            </div>
            <div class="hdr">
              <div>
                <h1>TTC SAVE (Code: 221311) — Class Periodic Marks Report</h1>
                <p>Class: <strong>${esc(data.class_name || classCode)}</strong> &nbsp;|&nbsp; Class Teacher: <strong>${esc(data.class_teacher_name)}</strong> &nbsp;|&nbsp; Sorted: Highest Marks to Lowest</p>
              </div>
              <div><p>Total Students: <strong>${(data.students || []).length}</strong></p></div>
            </div>
            <table>
              <thead>
                <tr>
                  <th>Rank</th>
                  <th>Student Code</th>
                  <th>Student Name</th>
                  ${headerCols}
                  <th>Total Obtained</th>
                  <th>Total Max</th>
                  <th>Percentage</th>
                </tr>
              </thead>
              <tbody>${rowsHtml}</tbody>
            </table>
            <script>window.onload = () => { setTimeout(() => window.print(), 250); };</script>
          </body>
        </html>
      `);
      win.document.close();
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to print periodic report.');
    }
  };

  const pendingCount = isLeadership
    ? assessments.filter((a) => a.state === 'UNDER_REVIEW').length
    : ctAssessments.filter((a) => a.state === 'SUBMITTED').length;

  return (
    <div>
      <PageHeader
        title="Submitted Marks Management"
        description={
          isLeadership
            ? 'Review marks verified and approved by Class Teachers class by class, inspect student scores, verify, or request changes.'
            : 'Review marks submitted by teachers in your class, approve and forward to DOS, or reject back for revision.'
        }
      >
        <div className="flex flex-wrap items-center gap-2">
          <span className="px-2.5 py-1 rounded-full bg-purple-100 text-purple-800 text-xs font-semibold">
            {pendingCount} {isLeadership ? 'Pending DOS Verification' : 'Pending Class Teacher Review'}
          </span>

          {isLeadership ? (
            <select
              value={selectedClassId}
              onChange={(e) => {
                const cid = Number(e.target.value);
                setSelectedClassId(cid);
                loadDosData(cid);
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
          ) : (
            ctClasses.map((c) => (
              <React.Fragment key={c.id}>
                <button
                  type="button"
                  onClick={() => handleDownloadClassExcel(c.id, c.code)}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold shadow-xs"
                >
                  <FileSpreadsheet className="w-3.5 h-3.5" />
                  <span>Download {c.code} Marks (.xlsx)</span>
                </button>
                <button
                  type="button"
                  onClick={() => handlePrintClassPeriodicReport(c.id, c.code)}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white text-xs font-semibold shadow-xs"
                >
                  <Printer className="w-3.5 h-3.5" />
                  <span>Print {c.code} Report</span>
                </button>
              </React.Fragment>
            ))
          )}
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
            <span>
              {isLeadership
                ? 'Class-by-Class Marks Review (Approved by Class Teachers)'
                : `Class Teacher Marks Review (${ctClasses.map((c) => c.code).join(', ') || 'No Class Assigned'})`}
            </span>
          </h2>
          <span className="text-xs text-slate-500">
            {isLeadership ? assessments.length : ctAssessments.length} assessment(s)
          </span>
        </div>

        {loading ? (
          <div className="text-center py-10 text-xs text-slate-400">Loading submitted marks...</div>
        ) : !isLeadership && ctClasses.length === 0 ? (
          <div className="text-center py-10 text-xs text-slate-500 bg-slate-50 rounded-lg border border-dashed border-slate-200">
            You are not currently assigned as a Class Teacher for any class. Ask the Dean of Studies to assign your class if needed.
          </div>
        ) : (isLeadership ? assessments : ctAssessments).length === 0 ? (
          <div className="text-center py-10 text-xs text-slate-400 bg-slate-50 rounded-lg border border-dashed border-slate-200">
            {isLeadership
              ? `No Class-Teacher-approved marks submitted ${selectedClassId > 0 ? 'for this class ' : ''}yet.`
              : 'No subject assessments submitted for your class yet.'}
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
                {(isLeadership ? assessments : ctAssessments).map((a: any) => (
                  <tr key={a.id} className="hover:bg-slate-50">
                    <td className="py-2.5 px-3 font-semibold text-slate-800">{a.class_name || a.class_code}</td>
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
                            : a.state === 'RETURNED'
                            ? 'bg-red-100 text-red-800'
                            : 'bg-slate-100 text-slate-600'
                        }`}
                      >
                        {a.state === 'UNDER_REVIEW' ? (isLeadership ? 'CT APPROVED' : 'SENT TO DOS') : a.state}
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

                        {isLeadership ? (
                          <>
                            {(a.state === 'UNDER_REVIEW' || (a.state === 'SUBMITTED' && !a.class_teacher_name)) && (
                              <button
                                type="button"
                                disabled={busyId === a.id}
                                onClick={() => handleDosVerify(a.id)}
                                className="px-2.5 py-1 rounded-md bg-emerald-700 hover:bg-emerald-800 text-white font-semibold"
                              >
                                Verify
                              </button>
                            )}
                            {['SUBMITTED', 'UNDER_REVIEW', 'VERIFIED', 'APPROVED', 'PUBLISHED'].includes(a.state) && (
                              <button
                                type="button"
                                disabled={busyId === a.id}
                                onClick={() => handleDosRequestChange(a.id)}
                                className="px-2.5 py-1 rounded-md bg-amber-50 hover:bg-amber-100 text-amber-800 border border-amber-200 font-semibold"
                              >
                                Request Change
                              </button>
                            )}
                          </>
                        ) : (
                          a.state === 'SUBMITTED' && (
                            <>
                              <button
                                type="button"
                                disabled={busyId === a.id || a.missing_marks_count > 0}
                                title={
                                  a.missing_marks_count > 0
                                    ? 'All students must have marks before approving to DOS'
                                    : 'Approve & send to DOS'
                                }
                                onClick={() => handleCtApprove(a.id)}
                                className="px-2.5 py-1 rounded-md bg-emerald-700 hover:bg-emerald-800 text-white font-semibold disabled:opacity-40"
                              >
                                Approve &amp; Send to DOS
                              </button>
                              <button
                                type="button"
                                disabled={busyId === a.id}
                                onClick={() => handleCtReject(a.id)}
                                className="px-2.5 py-1 rounded-md bg-red-50 hover:bg-red-100 text-red-700 border border-red-200 font-semibold"
                              >
                                Reject / Return
                              </button>
                            </>
                          )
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
