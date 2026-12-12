import React, { useState, useEffect } from 'react';
import { PageHeader } from '@/components/common/PageHeader';
import { UnconfirmedBadge } from '@/components/common/UnconfirmedBadge';
import { useAuth } from '@/features/auth/AuthContext';
import { API_BASE_URL, apiRequest, getStoredToken } from '@/lib/api';
import {
  Calendar,
  ArrowRight,
  Cpu,
  Users,
  CheckCircle2,
  AlertTriangle,
  FileSpreadsheet,
  Award,
  BookOpen,
  Eye,
  X,
  ShieldCheck,
  ClipboardCheck,
  Layers,
  Settings,
  UserPlus,
  UserCog,
  Save,
  Trash2,
  ArrowRightLeft,
  Printer,
} from 'lucide-react';
import { Link, useSearchParams } from 'react-router-dom';

interface MyAssignment {
  id: string;
  class_id: number;
  subject_id: number;
  class_name: string;
  subject_code: string;
  subject_name: string | null;
}

interface ClassStudentItem {
  id: string;
  admission_no: string | null;
  full_name: string;
  gender: string | null;
  status: string;
}

interface ClassTeacherAssessment {
  id: string;
  class_section_id: string;
  class_code: string;
  class_name: string;
  subject_code: string;
  subject_name: string | null;
  term_name: string | null;
  assessment_name: string;
  category: string;
  max_mark: number;
  state: string;
  teacher_name: string | null;
  enrolled_count: number;
  marks_entered_count: number;
  missing_marks_count: number;
}

interface DeanMetrics {
  classes_monitored: number;
  assessments_pending_verification: number;
  assessments_returned: number;
  missing_marks_count: number;
  submission_progress_by_class: { class_name: string; submitted: number; total: number; percentage: number }[];
}

interface PrincipalMetrics {
  total_students: number;
  total_teachers: number;
  total_classes: number;
  assessments_published: number;
  assessments_pending_approval: number;
  assessments_in_draft: number;
  completion_rate_pct: number;
  top_students: { admission_no: string; name: string; class: string; percentage: number }[];
  struggling_students: { admission_no: string; name: string; class: string; percentage: number }[];
}

export const DashboardPage: React.FC = () => {
  const { user, hasPermission, hasRole } = useAuth();
  const isAdmin = hasRole('ADMIN');
  const isPrincipal = hasRole('PRINCIPAL') && !isAdmin;
  const isDean = hasRole('DEAN_STUDIES') && !isAdmin && !isPrincipal;
  const isTeacher = hasRole('TEACHER') && !isAdmin && !isPrincipal && !isDean;

  const [searchParams, setSearchParams] = useSearchParams();
  const [activeTab, setActiveTab] = useState<'OVERVIEW' | 'SUBMITTED_MARKS' | 'BELOW_HALF' | 'WORKFLOW' | 'LEADERBOARD'>(
    searchParams.get('tab') === 'submitted-marks'
      ? 'SUBMITTED_MARKS'
      : searchParams.get('tab') === 'below-half'
      ? 'BELOW_HALF'
      : 'OVERVIEW'
  );
  const [belowHalfData, setBelowHalfData] = useState<{
    total: number;
    by_type: Record<string, number>;
    classes: { id: number; display_name: string }[];
    records: any[];
  } | null>(null);
  const [belowHalfClassId, setBelowHalfClassId] = useState<string>('');
  const [belowHalfType, setBelowHalfType] = useState<string>('');
  const [belowHalfSearch, setBelowHalfSearch] = useState<string>('');
  const [loadingBelowHalf, setLoadingBelowHalf] = useState(false);

  useEffect(() => {
    const tabParam = searchParams.get('tab');
    if (tabParam === 'submitted-marks') {
      setActiveTab('SUBMITTED_MARKS');
    } else if (tabParam === 'below-half') {
      setActiveTab('BELOW_HALF');
    } else if (!tabParam && (activeTab === 'SUBMITTED_MARKS' || activeTab === 'BELOW_HALF')) {
      setActiveTab('OVERVIEW');
    }
  }, [searchParams]);
  const [myAssignments, setMyAssignments] = useState<MyAssignment[]>([]);
  const [selectedClassForStudents, setSelectedClassForStudents] = useState<{ className: string; subjectCode: string } | null>(null);
  const [classStudents, setClassStudents] = useState<ClassStudentItem[]>([]);
  const [loadingStudents, setLoadingStudents] = useState(false);

  const [deanMetrics, setDeanMetrics] = useState<DeanMetrics | null>(null);
  const [principalMetrics, setPrincipalMetrics] = useState<PrincipalMetrics | null>(null);

  // Class Teacher Marks Review state
  const [ctClasses, setCtClasses] = useState<{ id: string; code: string; name: string }[]>([]);
  const [ctAssessments, setCtAssessments] = useState<ClassTeacherAssessment[]>([]);
  const [ctActionMsg, setCtActionMsg] = useState<string | null>(null);
  const [ctBusyId, setCtBusyId] = useState<string | null>(null);

  // DOS Class-by-Class Marks Review & Change Request state
  const [dosClasses, setDosClasses] = useState<{ id: number; display_name: string; class_teacher_name: string | null }[]>([]);
  const [dosSelectedClassId, setDosSelectedClassId] = useState<number>(0);
  const [dosAssessments, setDosAssessments] = useState<any[]>([]);
  const [dosMsg, setDosMsg] = useState<string | null>(null);
  const [dosBusyId, setDosBusyId] = useState<string | null>(null);
  const [dosMarksModal, setDosMarksModal] = useState<{ assessment: any; students: any[] } | null>(null);

  // Assign Class Teacher Modal (DOS, Principal, Admin)
  const [isClassTeacherModalOpen, setIsClassTeacherModalOpen] = useState(false);
  const [allClasses, setAllClasses] = useState<{ id: number; display_name: string; class_teacher_id: string | null }[]>([]);
  const [allTeachers, setAllTeachers] = useState<{ id: string; full_name: string; staff_code: string | null }[]>([]);
  const [savingClassTeacherId, setSavingClassTeacherId] = useState<number | null>(null);
  const [classTeacherMsg, setClassTeacherMsg] = useState<string | null>(null);

  // Assign User Roles Modal (Principal / Head Teacher & Admin)
  const [isRoleModalOpen, setIsRoleModalOpen] = useState(false);
  const [allUsers, setAllUsers] = useState<{ id: string; username: string; full_name: string; email: string | null; is_active: boolean; roles: string[] }[]>([]);
  const [allRoles, setAllRoles] = useState<{ id: number; code: string; name: string }[]>([]);
  const [userSearch, setUserSearch] = useState('');
  const [savingUserId, setSavingUserId] = useState<string | null>(null);
  const [roleMsg, setRoleMsg] = useState<string | null>(null);

  // Manage Class Students Modal (DOS, Principal, Admin)
  const [isClassStudentsModalOpen, setIsClassStudentsModalOpen] = useState(false);
  const [manageClassId, setManageClassId] = useState<number>(0);
  const [manageClassStudents, setManageClassStudents] = useState<{ id: string; admission_no: string | null; full_name: string }[]>([]);
  const [withdrawnClassStudents, setWithdrawnClassStudents] = useState<{ id: string; admission_no: string | null; full_name: string }[]>([]);
  const [studentPoolSearch, setStudentPoolSearch] = useState('');
  const [studentPoolResults, setStudentPoolResults] = useState<{ id: string; admission_no: string | null; full_name: string; current_class?: string | null; class_id?: number | null }[]>([]);
  const [classStudentsMsg, setClassStudentsMsg] = useState<string | null>(null);
  const [bulkBusy, setBulkBusy] = useState(false);
  const [enrollSourceMode, setEnrollSourceMode] = useState<'EXISTING' | 'EXCEL'>('EXISTING');
  const [excelFile, setExcelFile] = useState<File | null>(null);

  // Manage Subject Assignments Modal (DOS, Principal, Admin)
  const [isSubjectAssignModalOpen, setIsSubjectAssignModalOpen] = useState(false);
  const [allSubjects, setAllSubjects] = useState<{ id: number; code: string; name: string | null }[]>([]);
  const [allAssignments, setAllAssignments] = useState<{ id: string; teacher_id: string; class_id: number; subject_id: number; teacher_name: string; class_name: string; subject_code: string; subject_name: string | null }[]>([]);
  const [assignClassId, setAssignClassId] = useState<number>(0);
  const [assignSubjectId, setAssignSubjectId] = useState<number>(0);
  const [assignTeacherId, setAssignTeacherId] = useState<string>('');
  const [assignFilterClassId, setAssignFilterClassId] = useState<number>(0);
  const [assignMsg, setAssignMsg] = useState<string | null>(null);

  const loadClassStudentsForManage = async (cid: number) => {
    if (!cid) return;
    try {
      const [res, wRes] = await Promise.all([
        apiRequest<{ items: { id: string; admission_no: string | null; full_name: string }[] }>(`/students?class_id=${cid}&page_size=200`),
        apiRequest<{ id: string; admission_no: string | null; full_name: string }[]>(`/students/classes/${cid}/withdrawn`),
      ]);
      setManageClassStudents(res.items || []);
      setWithdrawnClassStudents(wRes || []);
    } catch {
      setManageClassStudents([]);
      setWithdrawnClassStudents([]);
    }
  };

  const handleRemoveAllFromClass = async () => {
    if (!manageClassId) return;
    const clsName = allClasses.find((c) => c.id === manageClassId)?.display_name || 'this class';
    if (!window.confirm(`Remove ALL ${manageClassStudents.length} active students from ${clsName}? You can re-enroll them anytime.`)) {
      return;
    }
    setBulkBusy(true);
    setClassStudentsMsg(null);
    try {
      const res = await apiRequest<{ message: string }>(`/students/classes/${manageClassId}/remove-all`, {
        method: 'POST',
      });
      setClassStudentsMsg(res.message);
      await loadClassStudentsForManage(manageClassId);
      await searchAllStudentsForMove(studentPoolSearch);
    } catch (err: any) {
      setClassStudentsMsg(err.message || 'Failed to remove students from class.');
    } finally {
      setBulkBusy(false);
    }
  };

  const handleReEnrollAllWithdrawn = async () => {
    if (!manageClassId) return;
    setBulkBusy(true);
    setClassStudentsMsg(null);
    try {
      const res = await apiRequest<{ message: string }>(`/students/classes/${manageClassId}/bulk-enroll`, {
        method: 'POST',
        body: JSON.stringify({ re_enroll_withdrawn: true }),
      });
      setClassStudentsMsg(res.message);
      await loadClassStudentsForManage(manageClassId);
      await searchAllStudentsForMove(studentPoolSearch);
    } catch (err: any) {
      setClassStudentsMsg(err.message || 'Failed to re-enroll students.');
    } finally {
      setBulkBusy(false);
    }
  };

  const handleBulkEnrollShown = async () => {
    if (!manageClassId) return;
    const toEnroll = studentPoolResults.filter((s) => s.class_id !== manageClassId).map((s) => s.id);
    if (toEnroll.length === 0) return;
    setBulkBusy(true);
    setClassStudentsMsg(null);
    try {
      const res = await apiRequest<{ message: string }>(`/students/classes/${manageClassId}/bulk-enroll`, {
        method: 'POST',
        body: JSON.stringify({ student_ids: toEnroll }),
      });
      setClassStudentsMsg(res.message);
      await loadClassStudentsForManage(manageClassId);
      await searchAllStudentsForMove(studentPoolSearch);
    } catch (err: any) {
      setClassStudentsMsg(err.message || 'Failed to bulk enroll students.');
    } finally {
      setBulkBusy(false);
    }
  };

  const handleDownloadStudentTemplate = async () => {
    const token = getStoredToken();
    const resp = await fetch(`${API_BASE_URL}/imports/students-template`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!resp.ok) {
      setClassStudentsMsg('Failed to download Excel template.');
      return;
    }
    const blob = await resp.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'ttc_save_student_roster_template.xlsx';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  const handleImportExcelToClass = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!manageClassId || !excelFile) return;
    setBulkBusy(true);
    setClassStudentsMsg(null);
    try {
      const formData = new FormData();
      formData.append('file', excelFile);
      formData.append('class_id', String(manageClassId));
      const token = getStoredToken();
      const resp = await fetch(`${API_BASE_URL}/imports/students-excel`, {
        method: 'POST',
        headers: token ? { Authorization: `Bearer ${token}` } : {},
        body: formData,
      });
      const data = await resp.json();
      if (!resp.ok) {
        throw new Error(data.detail || 'Excel import failed.');
      }
      setClassStudentsMsg(
        `Imported & enrolled: ${data.created ?? 0} new, ${data.enrolled ?? data.updated ?? 0} enrolled into class.`
      );
      setExcelFile(null);
      await loadClassStudentsForManage(manageClassId);
      await searchAllStudentsForMove(studentPoolSearch);
    } catch (err: any) {
      setClassStudentsMsg(err.message || 'Failed to import Excel student list.');
    } finally {
      setBulkBusy(false);
    }
  };

  const openClassStudentsModal = async () => {
    setIsClassStudentsModalOpen(true);
    setClassStudentsMsg(null);
    try {
      const clsList = await apiRequest<{ id: number; display_name: string; class_teacher_id: string | null }[]>('/classes');
      setAllClasses(clsList);
      if (clsList.length > 0) {
        const cid = manageClassId || clsList[0].id;
        setManageClassId(cid);
        await loadClassStudentsForManage(cid);
      }
      const sRes = await apiRequest<{ items: any[] }>('/students?page_size=50');
      setStudentPoolResults(sRes.items || []);
    } catch {
      setClassStudentsMsg('Failed to load classes or students.');
    }
  };

  const searchAllStudentsForMove = async (q: string) => {
    setStudentPoolSearch(q);
    try {
      const res = await apiRequest<{ items: any[] }>(`/students?search=${encodeURIComponent(q)}&page_size=50`);
      setStudentPoolResults(res.items || []);
    } catch {
      setStudentPoolResults([]);
    }
  };

  const handleTransferStudent = async (studentId: string, targetClassId: number) => {
    setClassStudentsMsg(null);
    try {
      const res = await apiRequest<{ message: string }>(`/students/${studentId}/transfer-class`, {
        method: 'POST',
        body: JSON.stringify({ target_class_id: targetClassId }),
      });
      setClassStudentsMsg(res.message || 'Student moved to class.');
      await loadClassStudentsForManage(manageClassId);
      await searchAllStudentsForMove(studentPoolSearch);
    } catch (err: any) {
      setClassStudentsMsg(err.message || 'Failed to move student.');
    }
  };

  const openSubjectAssignModal = async () => {
    setIsSubjectAssignModalOpen(true);
    setAssignMsg(null);
    try {
      const [clsList, subjList, tRes, aList] = await Promise.all([
        apiRequest<{ id: number; display_name: string; class_teacher_id: string | null }[]>('/classes'),
        apiRequest<{ id: number; code: string; name: string | null }[]>('/subjects'),
        apiRequest<any>('/teachers?page_size=200'),
        apiRequest<any[]>('/assignments'),
      ]);
      const teachersList = Array.isArray(tRes) ? tRes : tRes?.items || [];
      setAllClasses(clsList);
      setAllSubjects(subjList);
      setAllTeachers(teachersList);
      setAllAssignments(aList || []);
      const firstCid = assignClassId || (clsList.length > 0 ? clsList[0].id : 0);
      const firstSid = assignSubjectId || (subjList.length > 0 ? subjList[0].id : 0);
      if (clsList.length > 0 && !assignClassId) setAssignClassId(firstCid);
      if (subjList.length > 0 && !assignSubjectId) setAssignSubjectId(firstSid);
      const existing = (aList || []).find((a: any) => a.class_id === firstCid && a.subject_id === firstSid);
      setAssignTeacherId(existing ? existing.teacher_id : '');
    } catch {
      setAssignMsg('Failed to load subject assignments.');
    }
  };

  const handleCreateSubjectAssignment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!assignClassId || !assignSubjectId || !assignTeacherId) return;
    setAssignMsg(null);
    try {
      const existing = allAssignments.find(
        (a) => a.class_id === assignClassId && a.subject_id === assignSubjectId
      );
      if (existing) {
        await apiRequest(`/assignments/${existing.id}`, {
          method: 'PATCH',
          body: JSON.stringify({ teacher_id: assignTeacherId }),
        });
        setAssignMsg('Subject reassigned to selected teacher.');
      } else {
        await apiRequest('/assignments', {
          method: 'POST',
          body: JSON.stringify({
            class_id: assignClassId,
            subject_id: assignSubjectId,
            teacher_id: assignTeacherId,
          }),
        });
        setAssignMsg('Subject assigned to teacher.');
      }
      const aList = await apiRequest<any[]>('/assignments');
      setAllAssignments(aList || []);
    } catch (err: any) {
      setAssignMsg(err.message || 'Failed to assign subject.');
    }
  };

  const handleReassignSubject = async (assignmentId: string, newTeacherId: string) => {
    setAssignMsg(null);
    try {
      await apiRequest(`/assignments/${assignmentId}`, {
        method: 'PATCH',
        body: JSON.stringify({ teacher_id: newTeacherId }),
      });
      setAssignMsg('Subject reassigned to new teacher.');
      const aList = await apiRequest<any[]>('/assignments');
      setAllAssignments(aList || []);
    } catch (err: any) {
      setAssignMsg(err.message || 'Failed to reassign subject.');
    }
  };

  const handleUnassignSubject = async (assignmentId: string) => {
    setAssignMsg(null);
    try {
      await apiRequest(`/assignments/${assignmentId}`, {
        method: 'DELETE',
      });
      setAssignMsg('Subject unassigned from teacher.');
      setAllAssignments((prev) => prev.filter((a) => a.id !== assignmentId));
    } catch (err: any) {
      setAssignMsg(err.message || 'Failed to unassign subject.');
    }
  };

  const openClassTeacherModal = async () => {
    setIsClassTeacherModalOpen(true);
    setClassTeacherMsg(null);
    try {
      const [clsList, tRes] = await Promise.all([
        apiRequest<{ id: number; display_name: string; class_teacher_id: string | null }[]>('/classes'),
        apiRequest<any>('/teachers?page_size=200'),
      ]);
      const teachersList = Array.isArray(tRes) ? tRes : tRes?.items || [];
      setAllClasses(clsList);
      setAllTeachers(teachersList);
    } catch {
      setClassTeacherMsg('Failed to load classes or teachers.');
    }
  };

  const handleAssignClassTeacher = async (classId: number, teacherId: string) => {
    setSavingClassTeacherId(classId);
    setClassTeacherMsg(null);
    try {
      await apiRequest(`/classes/${classId}/class-teacher`, {
        method: 'PATCH',
        body: JSON.stringify({ class_teacher_id: teacherId || null }),
      });
      setAllClasses((prev) =>
        prev.map((c) => (c.id === classId ? { ...c, class_teacher_id: teacherId || null } : c))
      );
      setClassTeacherMsg('Class teacher assignment saved.');
    } catch (err: any) {
      setClassTeacherMsg(err.message || 'Failed to update class teacher.');
    } finally {
      setSavingClassTeacherId(null);
    }
  };

  const openRoleModal = async () => {
    setIsRoleModalOpen(true);
    setRoleMsg(null);
    try {
      const [uRes, rList] = await Promise.all([
        apiRequest<{ items: { id: string; username: string; full_name: string; email: string | null; is_active: boolean; roles: string[] }[] }>('/users?page_size=100'),
        apiRequest<{ id: number; code: string; name: string }[]>('/roles'),
      ]);
      setAllUsers(uRes.items || []);
      setAllRoles(rList || []);
    } catch {
      setRoleMsg('Failed to load users or roles.');
    }
  };

  const toggleUserRole = (userId: string, roleCode: string) => {
    setAllUsers((prev) =>
      prev.map((u) => {
        if (u.id !== userId) return u;
        const has = u.roles.includes(roleCode);
        return {
          ...u,
          roles: has ? u.roles.filter((r) => r !== roleCode) : [...u.roles, roleCode],
        };
      })
    );
  };

  const handleSaveUserRoles = async (userId: string, roleCodes: string[]) => {
    setSavingUserId(userId);
    setRoleMsg(null);
    try {
      await apiRequest(`/users/${userId}`, {
        method: 'PATCH',
        body: JSON.stringify({ role_codes: roleCodes }),
      });
      setRoleMsg('User roles updated successfully.');
    } catch (err: any) {
      setRoleMsg(err.message || 'Failed to update user roles.');
    } finally {
      setSavingUserId(null);
    }
  };

  const loadClassTeacherReview = () => {
    apiRequest<{ classes: { id: string; code: string; name: string }[]; assessments: ClassTeacherAssessment[] }>(
      '/workflow/class-teacher/assessments'
    )
      .then((res) => {
        setCtClasses(res.classes || []);
        setCtAssessments(res.assessments || []);
      })
      .catch(() => {
        setCtClasses([]);
        setCtAssessments([]);
      });
  };

  const loadDosAssessments = (classId?: number) => {
    const qs = classId ? `?class_id=${classId}` : '';
    apiRequest<{ classes: { id: number; display_name: string; class_teacher_name: string | null }[]; assessments: any[] }>(
      `/workflow/dos/assessments${qs}`
    )
      .then((res) => {
        const cls = res.classes || [];
        setDosClasses(cls);
        if (!classId && cls.length > 0) {
          const firstWithPending = (res.assessments || []).find((a) => a.state === 'UNDER_REVIEW');
          const defaultCid = firstWithPending ? firstWithPending.class_section_id : cls[0].id;
          setDosSelectedClassId(defaultCid);
          setDosAssessments((res.assessments || []).filter((a) => a.class_section_id === defaultCid));
        } else {
          setDosAssessments(res.assessments || []);
        }
      })
      .catch(() => {
        setDosAssessments([]);
      });
  };

  const loadBelowHalfMarks = () => {
    setLoadingBelowHalf(true);
    const params = new URLSearchParams();
    if (belowHalfClassId) params.set('class_id', belowHalfClassId);
    if (belowHalfType) params.set('assessment_type', belowHalfType);
    if (belowHalfSearch.trim()) params.set('search', belowHalfSearch.trim());
    const qs = params.toString() ? `?${params.toString()}` : '';
    apiRequest<{
      total: number;
      by_type: Record<string, number>;
      classes: { id: number; display_name: string }[];
      records: any[];
    }>(`/workflow/below-half-marks${qs}`)
      .then(setBelowHalfData)
      .catch(() => setBelowHalfData(null))
      .finally(() => setLoadingBelowHalf(false));
  };

  useEffect(() => {
    loadBelowHalfMarks();
  }, [belowHalfClassId, belowHalfType]);

  useEffect(() => {
    if (isTeacher) {
      apiRequest<MyAssignment[]>('/assignments/my')
        .then(setMyAssignments)
        .catch(() => setMyAssignments([]));
      loadClassTeacherReview();
    } else if (isDean) {
      apiRequest<DeanMetrics>('/analytics/dean')
        .then(setDeanMetrics)
        .catch(() => setDeanMetrics(null));
      loadDosAssessments();
    } else if (isAdmin || isPrincipal) {
      apiRequest<PrincipalMetrics>('/analytics/principal')
        .then(setPrincipalMetrics)
        .catch(() => setPrincipalMetrics(null));
      loadDosAssessments();
    }
  }, [isTeacher, isDean, isAdmin, isPrincipal]);

  const handleDosViewMarks = async (assessmentId: string) => {
    setDosBusyId(assessmentId);
    setDosMsg(null);
    try {
      const res = await apiRequest<{ assessment: any; students: any[] }>(`/workflow/dos/assessments/${assessmentId}/marks`);
      setDosMarksModal(res);
    } catch (err: any) {
      setDosMsg(err.message || 'Failed to load student marks.');
    } finally {
      setDosBusyId(null);
    }
  };

  const handleDosVerify = async (assessmentId: string) => {
    setDosBusyId(assessmentId);
    setDosMsg(null);
    try {
      await apiRequest(`/workflow/assessments/${assessmentId}/verify`, {
        method: 'POST',
        body: JSON.stringify({ comment: 'Verified by DOS' }),
      });
      setDosMsg('Assessment verified successfully.');
      loadDosAssessments(dosSelectedClassId || undefined);
    } catch (err: any) {
      setDosMsg(err.message || 'Failed to verify assessment.');
    } finally {
      setDosBusyId(null);
    }
  };

  const handleDosRequestChange = async (assessmentId: string) => {
    const reason = window.prompt(
      'Enter the student claim or reason for requesting a mark change:',
      'Student claim / mark discrepancy — please review and update'
    );
    if (reason === null) return;
    setDosBusyId(assessmentId);
    setDosMsg(null);
    try {
      await apiRequest(`/workflow/assessments/${assessmentId}/request-change`, {
        method: 'POST',
        body: JSON.stringify({ comment: reason.trim() || 'Change requested by DOS due to student claim' }),
      });
      setDosMsg('Change request sent to teacher (assessment returned for update).');
      loadDosAssessments(dosSelectedClassId || undefined);
    } catch (err: any) {
      setDosMsg(err.message || 'Failed to request mark change.');
    } finally {
      setDosBusyId(null);
    }
  };

  const handleClassTeacherApprove = async (assessmentId: string) => {
    setCtBusyId(assessmentId);
    setCtActionMsg(null);
    try {
      await apiRequest(`/workflow/assessments/${assessmentId}/class-teacher-approve`, {
        method: 'POST',
        body: JSON.stringify({ comment: 'Approved by Class Teacher; all student marks verified.' }),
      });
      setCtActionMsg('Assessment approved and forwarded to DOS for final check.');
      loadClassTeacherReview();
    } catch (err: any) {
      setCtActionMsg(err.message || 'Failed to approve assessment.');
    } finally {
      setCtBusyId(null);
    }
  };

  const handleClassTeacherReturn = async (assessmentId: string) => {
    const reason = window.prompt('Enter reason for returning marks to the subject teacher:', 'Missing or incomplete student marks');
    if (reason === null) return;
    setCtBusyId(assessmentId);
    setCtActionMsg(null);
    try {
      await apiRequest(`/workflow/assessments/${assessmentId}/class-teacher-return`, {
        method: 'POST',
        body: JSON.stringify({ comment: reason.trim() || 'Returned by Class Teacher for revision' }),
      });
      setCtActionMsg('Assessment returned to subject teacher for revision.');
      loadClassTeacherReview();
    } catch (err: any) {
      setCtActionMsg(err.message || 'Failed to return assessment.');
    } finally {
      setCtBusyId(null);
    }
  };

  const handleDownloadClassMarksExcel = async (classId: string, classCode: string) => {
    setCtActionMsg(null);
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
      setCtActionMsg(err.message || 'Failed to download periodic marks Excel.');
    }
  };

  const handlePrintPeriodicReport = async (classId: string, classCode: string) => {
    setCtActionMsg(null);
    try {
      const data = await apiRequest<{
        class_name: string;
        class_teacher_name: string;
        assessments: Array<{
          id: string;
          subject_code: string;
          subject_name: string;
          assessment_name: string;
          max_mark: number;
          state: string;
        }>;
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
        setCtActionMsg('Please allow pop-ups to print the periodic report.');
        return;
      }

      win.document.open();
      win.document.write(`
        <!doctype html>
        <html>
          <head>
            <meta charset="utf-8" />
            <title>${esc(data.class_name || classCode)} - Periodic Report (Ranked High to Low)</title>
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
              <div>
                <p>Total Students: <strong>${(data.students || []).length}</strong></p>
              </div>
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
              <tbody>
                ${rowsHtml || '<tr><td colspan="6" style="text-align:center;">No students or marks recorded yet.</td></tr>'}
              </tbody>
            </table>
            <script>window.onload = () => { setTimeout(() => window.print(), 250); };</script>
          </body>
        </html>
      `);
      win.document.close();
    } catch (err: any) {
      setCtActionMsg(err.message || 'Failed to load periodic report for printing.');
    }
  };

  const handleViewClassStudents = async (a: MyAssignment) => {
    setSelectedClassForStudents({ className: a.class_name, subjectCode: a.subject_code });
    setLoadingStudents(true);
    try {
      const res = await apiRequest<{ items: ClassStudentItem[] }>(`/students?class_id=${a.class_id}&page_size=200`);
      setClassStudents(res.items);
    } catch {
      setClassStudents([]);
    } finally {
      setLoadingStudents(false);
    }
  };

  const uniqueTeacherClasses = new Set(myAssignments.map((a) => a.class_id)).size;

  const renderDosMarksReviewCard = () => (
    <div className="lg:col-span-2 bg-white p-6 rounded-xl border border-emerald-200 shadow-xs">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
        <div>
          <h2 className="font-bold text-slate-900 text-base flex items-center gap-2">
            <ClipboardCheck className="w-5 h-5 text-emerald-700" />
            <span>Class-by-Class Marks Review (Approved by Class Teachers)</span>
          </h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Only marks verified and approved by the Class Teacher appear here for DOS final verification or claim-based change requests.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <label className="text-xs font-semibold text-slate-500 uppercase">Class:</label>
          <select
            value={dosSelectedClassId}
            onChange={(e) => {
              const cid = Number(e.target.value);
              setDosSelectedClassId(cid);
              loadDosAssessments(cid);
            }}
            className="text-xs font-semibold p-2 border border-slate-300 rounded-lg bg-white text-slate-800"
          >
            {dosClasses.map((c) => (
              <option key={c.id} value={c.id}>
                {c.display_name} {c.class_teacher_name ? `(CT: ${c.class_teacher_name})` : '(No CT)'}
              </option>
            ))}
          </select>
        </div>
      </div>

      {dosMsg && (
        <div className="mb-3 p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-xs font-medium text-emerald-900">
          {dosMsg}
        </div>
      )}

      {dosAssessments.length === 0 ? (
        <div className="text-center py-8 text-xs text-slate-400 bg-slate-50 rounded-lg border border-dashed border-slate-200">
          No Class-Teacher-approved marks submitted for this class yet.
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase font-semibold">
                <th className="py-2.5 px-3">Subject</th>
                <th className="py-2.5 px-3">Assessment</th>
                <th className="py-2.5 px-3">Subject Teacher</th>
                <th className="py-2.5 px-3 text-center">Marks Entered</th>
                <th className="py-2.5 px-3 text-center">Status</th>
                <th className="py-2.5 px-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {dosAssessments.map((a) => (
                <tr key={a.id} className="hover:bg-slate-50">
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
                      {a.state === 'UNDER_REVIEW' ? 'CT APPROVED' : a.state}
                    </span>
                  </td>
                  <td className="py-2.5 px-3 text-right">
                    <div className="inline-flex items-center gap-1.5">
                      <button
                        type="button"
                        disabled={dosBusyId === a.id}
                        onClick={() => handleDosViewMarks(a.id)}
                        className="px-2.5 py-1 rounded-md bg-slate-100 hover:bg-slate-200 text-slate-800 font-semibold"
                      >
                        View Marks
                      </button>
                      {(a.state === 'UNDER_REVIEW' || (a.state === 'SUBMITTED' && !a.class_teacher_name)) && (
                        <button
                          type="button"
                          disabled={dosBusyId === a.id}
                          onClick={() => handleDosVerify(a.id)}
                          className="px-2.5 py-1 rounded-md bg-emerald-700 hover:bg-emerald-800 text-white font-semibold"
                        >
                          Verify
                        </button>
                      )}
                      {['SUBMITTED', 'UNDER_REVIEW', 'VERIFIED', 'APPROVED', 'PUBLISHED'].includes(a.state) && (
                        <button
                          type="button"
                          disabled={dosBusyId === a.id}
                          onClick={() => handleDosRequestChange(a.id)}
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
  );

  const renderBelowHalfTrackerCard = () => (
    <div className="bg-white p-6 rounded-xl border border-rose-200 shadow-xs">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
        <div>
          <h2 className="font-bold text-slate-900 text-base flex items-center gap-2">
            <AlertTriangle className="w-5 h-5 text-rose-600" />
            <span>Students Below Half (&lt; 50%) — Quiz, Test, CAT &amp; Exam Tracker</span>
          </h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Tracks every student who scored strictly less than half of the maximum mark in any quiz, test, CAT, periodic report, or exam.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <input
            type="text"
            value={belowHalfSearch}
            onChange={(e) => setBelowHalfSearch(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter') loadBelowHalfMarks();
            }}
            placeholder="Search student name / code..."
            className="text-xs px-2.5 py-1.5 border border-slate-300 rounded-lg bg-white text-slate-800 w-48"
          />
          <select
            value={belowHalfType}
            onChange={(e) => setBelowHalfType(e.target.value)}
            className="text-xs font-semibold p-2 border border-slate-300 rounded-lg bg-white text-slate-800"
          >
            <option value="">All Types</option>
            <option value="QUIZ">Quiz</option>
            <option value="TEST">Test</option>
            <option value="CAT">CAT</option>
            <option value="EXAM">Exam</option>
            <option value="PERIODIC">Periodic</option>
          </select>
          <select
            value={belowHalfClassId}
            onChange={(e) => setBelowHalfClassId(e.target.value)}
            className="text-xs font-semibold p-2 border border-slate-300 rounded-lg bg-white text-slate-800"
          >
            <option value="">All Classes</option>
            {(belowHalfData?.classes || []).map((c) => (
              <option key={c.id} value={String(c.id)}>
                {c.display_name}
              </option>
            ))}
          </select>
          <button
            type="button"
            onClick={loadBelowHalfMarks}
            className="px-3 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold"
          >
            {loadingBelowHalf ? 'Refreshing...' : 'Filter'}
          </button>
        </div>
      </div>

      {belowHalfData && (
        <div className="flex flex-wrap items-center gap-2 mb-4">
          <span className="px-2.5 py-1 rounded-full bg-rose-100 text-rose-800 text-xs font-bold">
            Total Below Half: {belowHalfData.total}
          </span>
          {Object.entries(belowHalfData.by_type || {}).map(([t, cnt]) => (
            <span key={t} className="px-2.5 py-1 rounded-full bg-slate-100 text-slate-700 text-xs font-semibold">
              {t}: {cnt}
            </span>
          ))}
        </div>
      )}

      {!belowHalfData || belowHalfData.records.length === 0 ? (
        <div className="text-center py-8 text-xs text-slate-400 bg-slate-50 rounded-lg border border-dashed border-slate-200">
          No students scored below half (&lt; 50%) matching the selected filters.
        </div>
      ) : (
        <div className="overflow-x-auto max-h-[460px] overflow-y-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead className="sticky top-0 bg-slate-50 z-10">
              <tr className="border-b border-slate-200 text-slate-500 uppercase font-semibold">
                <th className="py-2.5 px-3">Student</th>
                <th className="py-2.5 px-3">Class</th>
                <th className="py-2.5 px-3">Subject</th>
                <th className="py-2.5 px-3">Type</th>
                <th className="py-2.5 px-3">Assessment</th>
                <th className="py-2.5 px-3 text-center">Score / Half</th>
                <th className="py-2.5 px-3 text-center">%</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {belowHalfData.records.map((r, idx) => (
                <tr key={`${r.assessment_id}-${r.student_id}-${idx}`} className="hover:bg-rose-50/40">
                  <td className="py-2 px-3">
                    <div className="font-semibold text-slate-800">{r.student_name}</div>
                    <div className="text-[11px] text-slate-400 font-mono">{r.admission_no || '—'}</div>
                  </td>
                  <td className="py-2 px-3 font-semibold text-slate-700">{r.class_name}</td>
                  <td className="py-2 px-3 text-slate-700">{r.subject_name || r.subject_code}</td>
                  <td className="py-2 px-3">
                    <span className="px-2 py-0.5 rounded-full bg-slate-100 text-slate-700 font-semibold">
                      {r.assessment_type}
                    </span>
                  </td>
                  <td className="py-2 px-3 text-slate-700">{r.assessment_title}</td>
                  <td className="py-2 px-3 text-center">
                    <span className="font-bold text-rose-700">{r.score}</span>
                    <span className="text-slate-400"> / {r.max_mark}</span>
                    <span className="ml-1 text-[11px] text-rose-500">(&lt; {r.half_mark})</span>
                  </td>
                  <td className="py-2 px-3 text-center">
                    <span className="px-2 py-0.5 rounded-full bg-rose-100 text-rose-800 font-bold">
                      {r.percentage}%
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );

  const roleBadgeLabel = isAdmin
    ? 'System Administrator Console'
    : isPrincipal
    ? 'College Principal Executive View'
    : isDean
    ? 'Dean of Studies Academic Operations'
    : isTeacher
    ? 'Teacher Workspace'
    : 'Academic Portal';

  return (
    <div className="text-base [&_h2]:text-lg [&_.text-xs]:text-sm [&_.text-sm]:text-base [&_.text-2xl]:text-3xl">
      <PageHeader
        title={`Welcome, ${user?.full_name || 'Academic Staff'}`}
        description={`${roleBadgeLabel} • TTC SAVE (221311) • Academic Year 2026/2027`}
      >
        {!isTeacher && (
          <div className="flex flex-wrap items-center gap-2">
            {(isDean || isAdmin || isPrincipal) && (
              <>
                <button
                  type="button"
                  onClick={openClassTeacherModal}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white text-xs font-semibold shadow-xs transition-colors"
                >
                  <UserPlus className="w-3.5 h-3.5" />
                  <span>Assign Class Teacher</span>
                </button>
                <button
                  type="button"
                  onClick={openClassStudentsModal}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-blue-700 hover:bg-blue-800 text-white text-xs font-semibold shadow-xs transition-colors"
                >
                  <ArrowRightLeft className="w-3.5 h-3.5" />
                  <span>Manage Class Students</span>
                </button>
                <button
                  type="button"
                  onClick={openSubjectAssignModal}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-purple-700 hover:bg-purple-800 text-white text-xs font-semibold shadow-xs transition-colors"
                >
                  <BookOpen className="w-3.5 h-3.5" />
                  <span>Manage Subject Assignments</span>
                </button>
              </>
            )}
            {(isAdmin || isPrincipal) && (
              <button
                type="button"
                onClick={openRoleModal}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold shadow-xs transition-colors"
              >
                <UserCog className="w-3.5 h-3.5" />
                <span>Assign User Roles</span>
              </button>
            )}
            <div className="flex items-center gap-2 bg-slate-100 p-1 rounded-lg border border-slate-200">
            <button
              onClick={() => {
                setActiveTab('OVERVIEW');
                if (searchParams.get('tab')) setSearchParams({});
              }}
              className={`px-3 py-1.5 rounded-md text-xs font-semibold transition-colors ${
                activeTab === 'OVERVIEW' ? 'bg-white text-emerald-800 shadow-xs' : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Overview
            </button>
            <button
              onClick={() => {
                setActiveTab('SUBMITTED_MARKS');
                setSearchParams({ tab: 'submitted-marks' });
              }}
              className={`px-3 py-1.5 rounded-md text-xs font-semibold transition-colors inline-flex items-center gap-1.5 ${
                activeTab === 'SUBMITTED_MARKS' ? 'bg-white text-emerald-800 shadow-xs' : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              <span>Submitted Marks</span>
              {dosAssessments.filter((a) => a.state === 'UNDER_REVIEW').length > 0 && (
                <span className="px-1.5 py-0.5 rounded-full bg-emerald-600 text-white text-[10px] font-bold leading-none">
                  {dosAssessments.filter((a) => a.state === 'UNDER_REVIEW').length}
                </span>
              )}
            </button>
            <button
              onClick={() => {
                setActiveTab('BELOW_HALF');
                setSearchParams({ tab: 'below-half' });
              }}
              className={`px-3 py-1.5 rounded-md text-xs font-semibold transition-colors inline-flex items-center gap-1.5 ${
                activeTab === 'BELOW_HALF' ? 'bg-white text-rose-800 shadow-xs' : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              <span>Below Half (&lt;50%)</span>
              {(belowHalfData?.total || 0) > 0 && (
                <span className="px-1.5 py-0.5 rounded-full bg-rose-600 text-white text-[10px] font-bold leading-none">
                  {belowHalfData?.total}
                </span>
              )}
            </button>
            <button
              onClick={() => {
                setActiveTab('WORKFLOW');
                if (searchParams.get('tab')) setSearchParams({});
              }}
              className={`px-3 py-1.5 rounded-md text-xs font-semibold transition-colors ${
                activeTab === 'WORKFLOW' ? 'bg-white text-emerald-800 shadow-xs' : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Workflow Status
            </button>
            <button
              onClick={() => {
                setActiveTab('LEADERBOARD');
                if (searchParams.get('tab')) setSearchParams({});
              }}
              className={`px-3 py-1.5 rounded-md text-xs font-semibold transition-colors ${
                activeTab === 'LEADERBOARD' ? 'bg-white text-emerald-800 shadow-xs' : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Top Performers
            </button>
            </div>
          </div>
        )}
      </PageHeader>

      {/* ROLE-SPECIFIC KPI CARDS */}
      {isTeacher && (
        <div className="grid grid-cols-1 md:grid-cols-4 gap-5 mb-8">
          <div className="bg-white p-5 rounded-xl border border-emerald-200 shadow-xs">
            <div className="flex items-center justify-between text-slate-500 mb-2">
              <span className="text-xs font-semibold uppercase tracking-wider">Assigned Courses</span>
              <BookOpen className="w-4 h-4 text-emerald-600" />
            </div>
            <div className="text-2xl font-bold text-slate-900">{myAssignments.length}</div>
            <div className="text-xs text-emerald-700 font-semibold mt-1">Active teaching load</div>
          </div>

          <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
            <div className="flex items-center justify-between text-slate-500 mb-2">
              <span className="text-xs font-semibold uppercase tracking-wider">Assigned Classes</span>
              <Users className="w-4 h-4 text-emerald-600" />
            </div>
            <div className="text-2xl font-bold text-slate-900">{uniqueTeacherClasses}</div>
            <div className="text-xs text-slate-500 mt-1">Distinct class sections</div>
          </div>

          <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
            <div className="flex items-center justify-between text-slate-500 mb-2">
              <span className="text-xs font-semibold uppercase tracking-wider">Active Term</span>
              <Calendar className="w-4 h-4 text-blue-600" />
            </div>
            <div className="text-2xl font-bold text-slate-900">Term 1</div>
            <div className="text-xs text-slate-500 mt-1">PR1, PR2, PR3 & Exam</div>
          </div>

          <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
            <div className="flex items-center justify-between text-slate-500 mb-2">
              <span className="text-xs font-semibold uppercase tracking-wider">Marks Entry</span>
              <FileSpreadsheet className="w-4 h-4 text-purple-600" />
            </div>
            <div className="text-2xl font-bold text-emerald-700">Live Grid</div>
            <div className="text-xs text-slate-500 mt-1">Edit & submit to DOS</div>
          </div>
        </div>
      )}

      {isDean && (
        <div className="grid grid-cols-1 md:grid-cols-4 gap-5 mb-8">
          <div className="bg-white p-5 rounded-xl border border-emerald-200 shadow-xs">
            <div className="flex items-center justify-between text-slate-500 mb-2">
              <span className="text-xs font-semibold uppercase tracking-wider">Classes Monitored</span>
              <Layers className="w-4 h-4 text-emerald-600" />
            </div>
            <div className="text-2xl font-bold text-slate-900">{deanMetrics?.classes_monitored ?? '—'}</div>
            <div className="text-xs text-emerald-700 font-semibold mt-1">Years 1–3 active streams</div>
          </div>

          <div className="bg-white p-5 rounded-xl border border-amber-200 shadow-xs">
            <div className="flex items-center justify-between text-slate-500 mb-2">
              <span className="text-xs font-semibold uppercase tracking-wider">Pending Verification</span>
              <ClipboardCheck className="w-4 h-4 text-amber-600" />
            </div>
            <div className="text-2xl font-bold text-amber-700">{deanMetrics?.assessments_pending_verification ?? 0}</div>
            <div className="text-xs text-slate-500 mt-1">Submitted by teachers</div>
          </div>

          <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
            <div className="flex items-center justify-between text-slate-500 mb-2">
              <span className="text-xs font-semibold uppercase tracking-wider">Returned Marks</span>
              <AlertTriangle className="w-4 h-4 text-red-500" />
            </div>
            <div className="text-2xl font-bold text-slate-900">{deanMetrics?.assessments_returned ?? 0}</div>
            <div className="text-xs text-slate-500 mt-1">Awaiting teacher revision</div>
          </div>

          <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
            <div className="flex items-center justify-between text-slate-500 mb-2">
              <span className="text-xs font-semibold uppercase tracking-wider">Academic Term</span>
              <Calendar className="w-4 h-4 text-blue-600" />
            </div>
            <div className="text-2xl font-bold text-slate-900">2026/2027</div>
            <div className="text-xs text-slate-500 mt-1">Term 1 Active</div>
          </div>
        </div>
      )}

      {(isAdmin || isPrincipal) && (
        <div className="grid grid-cols-1 md:grid-cols-4 gap-5 mb-8">
          <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
            <div className="flex items-center justify-between text-slate-500 mb-2">
              <span className="text-xs font-semibold uppercase tracking-wider">Active Students</span>
              <Users className="w-4 h-4 text-emerald-600" />
            </div>
            <div className="text-2xl font-bold text-slate-900">{principalMetrics?.total_students ?? '—'}</div>
            <div className="text-xs text-emerald-700 font-semibold mt-1">Enrolled in 2026/2027</div>
          </div>

          <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
            <div className="flex items-center justify-between text-slate-500 mb-2">
              <span className="text-xs font-semibold uppercase tracking-wider">Teaching Staff</span>
              <BookOpen className="w-4 h-4 text-emerald-600" />
            </div>
            <div className="text-2xl font-bold text-slate-900">{principalMetrics?.total_teachers ?? '—'}</div>
            <div className="text-xs text-slate-500 mt-1">Active teacher accounts</div>
          </div>

          <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
            <div className="flex items-center justify-between text-slate-500 mb-2">
              <span className="text-xs font-semibold uppercase tracking-wider">Class Sections</span>
              <Layers className="w-4 h-4 text-blue-600" />
            </div>
            <div className="text-2xl font-bold text-slate-900">{principalMetrics?.total_classes ?? '—'}</div>
            <div className="text-xs text-slate-500 mt-1">Across Years 1–3</div>
          </div>

          <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
            <div className="flex items-center justify-between text-slate-500 mb-2">
              <span className="text-xs font-semibold uppercase tracking-wider">
                {isAdmin ? 'System Security' : 'Publication Rate'}
              </span>
              {isAdmin ? <ShieldCheck className="w-4 h-4 text-emerald-600" /> : <Cpu className="w-4 h-4 text-purple-600" />}
            </div>
            <div className="text-2xl font-bold text-emerald-700">
              {isAdmin ? 'Argon2id' : `${principalMetrics?.completion_rate_pct ?? 0}%`}
            </div>
            <div className="text-xs text-slate-500 mt-1">
              {isAdmin ? 'RBAC + Append-only Audit' : `${principalMetrics?.assessments_published ?? 0} published`}
            </div>
          </div>
        </div>
      )}

      {/* TEACHER DASHBOARD BODY */}
      {isTeacher && (
        <>
          <div className="bg-white p-6 rounded-xl border border-emerald-200 shadow-xs mb-6">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h2 className="font-bold text-slate-900 text-base flex items-center gap-2">
                  <BookOpen className="w-4 h-4 text-emerald-700" />
                  <span>My Assigned Courses & Classes ({myAssignments.length})</span>
                </h2>
                <p className="text-xs text-slate-500 mt-0.5">
                  View students enrolled in your class or open the period marks grid to enter/edit marks.
                </p>
              </div>
            </div>
            {myAssignments.length === 0 ? (
              <div className="text-xs text-slate-400 italic py-4">
                No courses assigned to your account yet. Contact the Dean of Studies.
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
                {myAssignments.map((a) => (
                  <div key={a.id} className="p-3.5 rounded-lg border border-slate-200 bg-slate-50/70 flex flex-col justify-between gap-3">
                    <div>
                      <div className="text-xs font-bold text-emerald-700">{a.subject_name || a.subject_code}</div>
                      <div className="font-bold text-sm text-slate-900">{a.class_name}</div>
                    </div>
                    <div className="flex items-center gap-2 pt-2 border-t border-slate-200">
                      <button
                        type="button"
                        onClick={() => handleViewClassStudents(a)}
                        className="flex-1 inline-flex items-center justify-center gap-1 px-2.5 py-1.5 rounded-md border border-slate-300 bg-white hover:bg-slate-100 text-xs font-semibold text-slate-700"
                      >
                        <Eye className="w-3.5 h-3.5" />
                        <span>Students</span>
                      </button>
                      <Link
                        to={`/marks?class_id=${a.class_id}&subject_id=${a.subject_id}`}
                        className="flex-1 inline-flex items-center justify-center gap-1 px-2.5 py-1.5 rounded-md bg-emerald-700 hover:bg-emerald-800 text-xs font-semibold text-white"
                      >
                        <FileSpreadsheet className="w-3.5 h-3.5" />
                        <span>Marks</span>
                      </Link>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {selectedClassForStudents && (
            <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-xs mb-6">
              <div className="flex items-center justify-between mb-3">
                <h3 className="font-bold text-slate-900 text-sm">
                  Enrolled Students — {selectedClassForStudents.className} ({selectedClassForStudents.subjectCode})
                </h3>
                <button
                  type="button"
                  onClick={() => setSelectedClassForStudents(null)}
                  className="text-slate-400 hover:text-slate-700"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
              {loadingStudents ? (
                <div className="text-xs text-slate-500 py-4">Loading students...</div>
              ) : classStudents.length === 0 ? (
                <div className="text-xs text-slate-400 italic py-4">No students enrolled in this class yet.</div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left border-collapse text-xs">
                    <thead>
                      <tr className="bg-slate-50 border-y border-slate-200 text-slate-600 font-semibold">
                        <th className="py-2 px-3">Admission No</th>
                        <th className="py-2 px-3">Student Name</th>
                        <th className="py-2 px-3 text-center">Gender</th>
                        <th className="py-2 px-3">Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {classStudents.map((st) => (
                        <tr key={st.id}>
                          <td className="py-2 px-3 font-mono text-emerald-700">{st.admission_no || '—'}</td>
                          <td className="py-2 px-3 font-semibold text-slate-800">{st.full_name}</td>
                          <td className="py-2 px-3 text-center">{st.gender || '—'}</td>
                          <td className="py-2 px-3">{st.status}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}

          {ctClasses.length > 0 && (
            <div className="bg-white p-6 rounded-xl border border-emerald-200 shadow-xs mb-6">
              <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
                <div>
                  <h2 className="font-bold text-slate-900 text-base flex items-center gap-2">
                    <ShieldCheck className="w-5 h-5 text-emerald-700" />
                    <span>Class Teacher Marks Approval ({ctClasses.map((c) => c.code).join(', ')})</span>
                  </h2>
                  <p className="text-xs text-slate-500 mt-0.5">
                    Verify that all enrolled students have marks before forwarding subject assessments to the DOS for final check & report publishing.
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  {ctClasses.map((c) => (
                    <React.Fragment key={c.id}>
                      <button
                        type="button"
                        onClick={() => handleDownloadClassMarksExcel(c.id, c.code)}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold shadow-xs transition-colors"
                      >
                        <FileSpreadsheet className="w-3.5 h-3.5" />
                        <span>Download {c.code} Marks (.xlsx)</span>
                      </button>
                      <button
                        type="button"
                        onClick={() => handlePrintPeriodicReport(c.id, c.code)}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white text-xs font-semibold shadow-xs transition-colors"
                      >
                        <Printer className="w-3.5 h-3.5" />
                        <span>Print {c.code} Periodic Report</span>
                      </button>
                    </React.Fragment>
                  ))}
                  <span className="px-2.5 py-1 rounded-full bg-emerald-50 text-emerald-800 border border-emerald-200 text-xs font-semibold">
                    {ctAssessments.filter((a) => a.state === 'SUBMITTED').length} Pending Review
                  </span>
                </div>
              </div>

              {ctActionMsg && (
                <div className="mb-3 p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-xs font-medium text-emerald-900">
                  {ctActionMsg}
                </div>
              )}

              {ctAssessments.length === 0 ? (
                <div className="text-center py-6 text-xs text-slate-400 bg-slate-50 rounded-lg border border-dashed border-slate-200">
                  No subject assessments recorded yet for your class.
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left border-collapse text-xs">
                    <thead>
                      <tr className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase font-semibold">
                        <th className="py-2.5 px-3">Class</th>
                        <th className="py-2.5 px-3">Subject</th>
                        <th className="py-2.5 px-3">Assessment</th>
                        <th className="py-2.5 px-3">Teacher</th>
                        <th className="py-2.5 px-3 text-center">Completeness</th>
                        <th className="py-2.5 px-3 text-center">Status</th>
                        <th className="py-2.5 px-3 text-right">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {ctAssessments.map((a) => (
                        <tr key={a.id} className="hover:bg-slate-50">
                          <td className="py-2.5 px-3 font-semibold text-slate-800">{a.class_code}</td>
                          <td className="py-2.5 px-3">
                            <div className="font-semibold text-slate-800">{a.subject_name || a.subject_code}</div>
                          </td>
                          <td className="py-2.5 px-3 text-slate-700">
                            {a.assessment_name} <span className="text-slate-400">(/ {a.max_mark})</span>
                          </td>
                          <td className="py-2.5 px-3 text-slate-600">{a.teacher_name || '—'}</td>
                          <td className="py-2.5 px-3 text-center">
                            {a.missing_marks_count > 0 ? (
                              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-amber-100 text-amber-800 font-semibold">
                                {a.marks_entered_count}/{a.enrolled_count} ({a.missing_marks_count} missing)
                              </span>
                            ) : (
                              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 font-semibold">
                                {a.marks_entered_count}/{a.enrolled_count} Complete
                              </span>
                            )}
                          </td>
                          <td className="py-2.5 px-3 text-center">
                            <span
                              className={`inline-block px-2 py-0.5 rounded-full font-semibold ${
                                a.state === 'SUBMITTED'
                                  ? 'bg-blue-100 text-blue-800'
                                  : a.state === 'UNDER_REVIEW'
                                  ? 'bg-purple-100 text-purple-800'
                                  : a.state === 'VERIFIED' || a.state === 'APPROVED' || a.state === 'PUBLISHED'
                                  ? 'bg-emerald-100 text-emerald-800'
                                  : a.state === 'RETURNED'
                                  ? 'bg-red-100 text-red-800'
                                  : 'bg-slate-100 text-slate-600'
                              }`}
                            >
                              {a.state === 'UNDER_REVIEW' ? 'SENT TO DOS' : a.state}
                            </span>
                          </td>
                          <td className="py-2.5 px-3 text-right">
                            {a.state === 'SUBMITTED' ? (
                              <div className="inline-flex items-center gap-1.5">
                                <button
                                  type="button"
                                  disabled={ctBusyId === a.id || a.missing_marks_count > 0}
                                  title={
                                    a.missing_marks_count > 0
                                      ? 'All students must have marks before approving to DOS'
                                      : 'Approve & forward to DOS'
                                  }
                                  onClick={() => handleClassTeacherApprove(a.id)}
                                  className="px-2.5 py-1 rounded-md bg-emerald-700 hover:bg-emerald-800 text-white font-semibold disabled:opacity-40"
                                >
                                  Approve & Send to DOS
                                </button>
                                <button
                                  type="button"
                                  disabled={ctBusyId === a.id}
                                  onClick={() => handleClassTeacherReturn(a.id)}
                                  className="px-2.5 py-1 rounded-md bg-red-50 hover:bg-red-100 text-red-700 border border-red-200 font-semibold"
                                >
                                  Reject / Return
                                </button>
                              </div>
                            ) : (
                              <span className="text-slate-400">—</span>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}

          <div className="mb-8">{renderBelowHalfTrackerCard()}</div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <Link
              to="/marks"
              className="bg-white p-5 rounded-xl border border-slate-200 hover:border-emerald-400 flex items-center justify-between group"
            >
              <div>
                <div className="font-bold text-sm text-slate-900 group-hover:text-emerald-800">Marks Entry Grid</div>
                <div className="text-xs text-slate-500 mt-0.5">Select period (PR1–PR3 / Exam) and edit student marks</div>
              </div>
              <ArrowRight className="w-4 h-4 text-slate-400 group-hover:text-emerald-600" />
            </Link>
            <Link
              to="/selections"
              className="bg-white p-5 rounded-xl border border-slate-200 hover:border-emerald-400 flex items-center justify-between group"
            >
              <div>
                <div className="font-bold text-sm text-slate-900 group-hover:text-emerald-800">Final Mark Selections</div>
                <div className="text-xs text-slate-500 mt-0.5">Choose which periodic marks count for term Continuous Assessment</div>
              </div>
              <ArrowRight className="w-4 h-4 text-slate-400 group-hover:text-emerald-600" />
            </Link>
          </div>
        </>
      )}

      {/* DOS / PRINCIPAL / ADMIN OVERVIEW TAB */}
      {!isTeacher && activeTab === 'OVERVIEW' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-xs">
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-bold text-slate-900 text-base">
                {isAdmin ? 'System & Security Overview' : 'Class Submission Progress'}
              </h2>
              <span className="text-xs font-medium text-slate-500">Term 1 (2026/2027)</span>
            </div>
            {isAdmin ? (
              <div className="space-y-3 text-xs">
                <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-between">
                  <span className="font-semibold text-slate-700">Authentication & Passwords</span>
                  <span className="font-mono text-emerald-700 font-bold">Argon2id + 5-attempt Lockout</span>
                </div>
                <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-between">
                  <span className="font-semibold text-slate-700">Database Audit Trail</span>
                  <span className="font-mono text-emerald-700 font-bold">ops.audit_logs (Append-only)</span>
                </div>
                <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-between">
                  <span className="font-semibold text-slate-700">Calculation Engine</span>
                  <span className="font-mono text-emerald-700 font-bold">ttc_engine (Pure Decimal)</span>
                </div>
              </div>
            ) : (
              <div className="space-y-4 max-h-80 overflow-y-auto pr-1">
                {(deanMetrics?.submission_progress_by_class ?? []).length === 0 ? (
                  <div className="text-xs text-slate-400 py-6 text-center">
                    Loading live class submission progress...
                  </div>
                ) : (
                  (deanMetrics?.submission_progress_by_class ?? []).map((c) => (
                    <div key={c.class_name} className="space-y-1.5">
                      <div className="flex items-center justify-between text-xs">
                        <span className="font-semibold text-slate-800">{c.class_name}</span>
                        <span className="text-slate-500">
                          {c.submitted}/{c.total} subjects ({c.percentage}%)
                        </span>
                      </div>
                      <div className="w-full bg-slate-100 h-2 rounded-full overflow-hidden">
                        <div
                          className="bg-emerald-600 h-full rounded-full transition-all"
                          style={{ width: `${c.percentage}%` }}
                        />
                      </div>
                    </div>
                  ))
                )}
              </div>
            )}
          </div>

          <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-xs">
            <h2 className="font-bold text-slate-900 text-base mb-2">Quick Navigation</h2>
            <p className="text-xs text-slate-500 mb-4">Access key modules for your role.</p>
            <div className="grid grid-cols-2 gap-3">
              {(hasPermission('teachers.assign') || hasPermission('users.manage')) && (
                <Link
                  to="/teachers"
                  className="p-3.5 rounded-lg border border-emerald-200 bg-emerald-50/30 hover:border-emerald-400 hover:bg-emerald-50/70 transition-all flex items-center justify-between group"
                >
                  <div>
                    <div className="font-semibold text-sm text-emerald-900">Teachers & Courses</div>
                    <div className="text-xs text-emerald-700/80">Register & Assign</div>
                  </div>
                  <ArrowRight className="w-4 h-4 text-emerald-600" />
                </Link>
              )}

              {hasPermission('acad.config') && (
                <Link
                  to="/academic"
                  className="p-3.5 rounded-lg border border-emerald-200 bg-emerald-50/30 hover:border-emerald-400 hover:bg-emerald-50/70 transition-all flex items-center justify-between group"
                >
                  <div>
                    <div className="font-semibold text-sm text-emerald-900">Courses & Combinations</div>
                    <div className="text-xs text-emerald-700/80">Classes & Subjects</div>
                  </div>
                  <ArrowRight className="w-4 h-4 text-emerald-600" />
                </Link>
              )}

              {hasPermission('students.manage') && (
                <Link
                  to="/students"
                  className="p-3.5 rounded-lg border border-slate-200 hover:border-emerald-300 hover:bg-emerald-50/40 transition-all flex items-center justify-between group"
                >
                  <div>
                    <div className="font-semibold text-sm text-slate-800">Students & Rosters</div>
                    <div className="text-xs text-slate-400">Profiles & Excel Import</div>
                  </div>
                  <ArrowRight className="w-4 h-4 text-slate-400 group-hover:text-emerald-600" />
                </Link>
              )}

              {hasPermission('results.run') || hasPermission('results.approve') ? (
                <Link
                  to="/results"
                  className="p-3.5 rounded-lg border border-slate-200 hover:border-emerald-300 hover:bg-emerald-50/40 transition-all flex items-center justify-between group"
                >
                  <div>
                    <div className="font-semibold text-sm text-slate-800">Term Results</div>
                    <div className="text-xs text-slate-400">Rankings & Publish</div>
                  </div>
                  <ArrowRight className="w-4 h-4 text-slate-400 group-hover:text-emerald-600" />
                </Link>
              ) : null}

              {(isAdmin || isPrincipal) && (
                <Link
                  to="/settings"
                  className="p-3.5 rounded-lg border border-slate-200 hover:border-emerald-300 hover:bg-emerald-50/40 transition-all flex items-center justify-between group"
                >
                  <div>
                    <div className="font-semibold text-sm text-slate-800 flex items-center gap-1.5">
                      <Settings className="w-3.5 h-3.5" />
                      <span>System Settings</span>
                    </div>
                    <div className="text-xs text-slate-400">Policies & Rules</div>
                  </div>
                  <ArrowRight className="w-4 h-4 text-slate-400 group-hover:text-emerald-600" />
                </Link>
              )}

              <Link
                to="/reports"
                className="p-3.5 rounded-lg border border-slate-200 hover:border-emerald-300 hover:bg-emerald-50/40 transition-all flex items-center justify-between group"
              >
                <div>
                  <div className="font-semibold text-sm text-slate-800">Report Cards</div>
                  <div className="text-xs text-slate-400">Printable A4 MINEDUC</div>
                </div>
                <ArrowRight className="w-4 h-4 text-slate-400 group-hover:text-emerald-600" />
              </Link>
            </div>
          </div>

          {/* DOS / PRINCIPAL / ADMIN: Class-by-Class Marks Review & Change Request (Student Claim) */}
          {renderDosMarksReviewCard()}
        </div>
      )}

      {!isTeacher && activeTab === 'SUBMITTED_MARKS' && (
        <div className="grid grid-cols-1 gap-6">
          {renderDosMarksReviewCard()}
        </div>
      )}

      {!isTeacher && activeTab === 'BELOW_HALF' && (
        <div className="grid grid-cols-1 gap-6">
          {renderBelowHalfTrackerCard()}
        </div>
      )}

      {/* DOS Student Marks & Claims Modal */}
      {dosMarksModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl shadow-xl border border-slate-200 w-full max-w-3xl max-h-[85vh] flex flex-col overflow-hidden">
            <div className="p-4 border-b border-slate-200 flex items-center justify-between bg-slate-50">
              <div>
                <h3 className="font-bold text-slate-900 text-sm">
                  {dosMarksModal.assessment.class_name} — {dosMarksModal.assessment.subject_code} ({dosMarksModal.assessment.assessment_name})
                </h3>
                <p className="text-xs text-slate-500">
                  Max Mark: {dosMarksModal.assessment.max_mark} | State: {dosMarksModal.assessment.state}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setDosMarksModal(null)}
                className="p-1.5 rounded-lg hover:bg-slate-200 text-slate-500"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="overflow-y-auto p-4 flex-1">
              <table className="w-full text-left border-collapse text-xs">
                <thead>
                  <tr className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase font-semibold">
                    <th className="py-2 px-3">#</th>
                    <th className="py-2 px-3">Student Code</th>
                    <th className="py-2 px-3">Student Name</th>
                    <th className="py-2 px-3 text-right">Mark (/ {dosMarksModal.assessment.max_mark})</th>
                    <th className="py-2 px-3">Claim / Remark</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {dosMarksModal.students.map((st, idx) => (
                    <tr key={st.student_id}>
                      <td className="py-2 px-3 text-slate-400">{idx + 1}</td>
                      <td className="py-2 px-3 font-mono text-emerald-800">{st.admission_no}</td>
                      <td className="py-2 px-3 font-medium text-slate-800">{st.full_name}</td>
                      <td className="py-2 px-3 text-right font-mono font-bold">
                        {st.is_absent ? (
                          <span className="text-amber-700">ABSENT</span>
                        ) : st.raw_mark !== null ? (
                          st.raw_mark
                        ) : (
                          <span className="text-slate-400">—</span>
                        )}
                      </td>
                      <td className="py-2 px-3 text-slate-600">{st.comment || '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {!isTeacher && activeTab === 'WORKFLOW' && (
        <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-xs">
          <h2 className="font-bold text-slate-900 text-base mb-4">Academic Workflow & Quality Gates</h2>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="p-4 rounded-xl border border-emerald-200 bg-emerald-50/50">
              <div className="flex items-center gap-2 text-emerald-800 font-bold text-sm mb-1">
                <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                <span>1. Entry & Save</span>
              </div>
              <p className="text-xs text-slate-600">
                Teachers record marks with real-time score-against-max validation and comma-decimal normalisation.
              </p>
            </div>
            <div className="p-4 rounded-xl border border-blue-200 bg-blue-50/50">
              <div className="flex items-center gap-2 text-blue-800 font-bold text-sm mb-1">
                <FileSpreadsheet className="w-4 h-4 text-blue-600" />
                <span>2. Selection & CATs</span>
              </div>
              <p className="text-xs text-slate-600">
                Teacher selects periodic scores & extra tests to submit for final term report using pure formulas.
              </p>
            </div>
            <div className="p-4 rounded-xl border border-amber-200 bg-amber-50/50">
              <div className="flex items-center gap-2 text-amber-800 font-bold text-sm mb-1">
                <AlertTriangle className="w-4 h-4 text-amber-600" />
                <span>3. DOS Verification</span>
              </div>
              <p className="text-xs text-slate-600">
                Dean of Studies verifies completeness, verifies marks or returns with revision feedback.
              </p>
            </div>
            <div className="p-4 rounded-xl border border-purple-200 bg-purple-50/50">
              <div className="flex items-center gap-2 text-purple-800 font-bold text-sm mb-1">
                <Award className="w-4 h-4 text-purple-600" />
                <span>4. Publish & Reports</span>
              </div>
              <p className="text-xs text-slate-600">
                Principal approves, result runs freeze into immutable snapshots, and printable A4 report cards are generated.
              </p>
            </div>
          </div>
        </div>
      )}

      {!isTeacher && activeTab === 'LEADERBOARD' && (
        <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-xs">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="font-bold text-slate-900 text-base">Top Performing Students</h2>
              <p className="text-xs text-slate-500">School-wide executive summary</p>
            </div>
            <UnconfirmedBadge title="Term 1 weights 50/50 pending confirmation" />
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="bg-slate-50 border-y border-slate-200 text-slate-600 font-semibold">
                  <th className="py-2.5 px-3">Admission No</th>
                  <th className="py-2.5 px-3">Student Name</th>
                  <th className="py-2.5 px-3">Class</th>
                  <th className="py-2.5 px-3 text-right">%</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(principalMetrics?.top_students ?? []).map((s) => (
                  <tr key={s.admission_no} className="hover:bg-slate-50/60">
                    <td className="py-2 px-3 font-mono text-slate-600">{s.admission_no}</td>
                    <td className="py-2 px-3 font-semibold text-slate-800">{s.name}</td>
                    <td className="py-2 px-3 text-slate-600">{s.class}</td>
                    <td className="py-2 px-3 text-right font-bold text-emerald-700">{s.percentage}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Assign Class Teacher Modal (DOS, Head Teacher, Admin) */}
      {isClassTeacherModalOpen && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl shadow-xl border border-slate-200 w-full max-w-2xl max-h-[85vh] flex flex-col">
            <div className="p-4 border-b border-slate-200 flex items-center justify-between">
              <div>
                <h3 className="font-bold text-slate-900 text-base">Assign Class Teacher</h3>
                <p className="text-xs text-slate-500">
                  Each Class Teacher can view Progressive &amp; Term Reports for their assigned class only.
                </p>
              </div>
              <button
                type="button"
                onClick={() => setIsClassTeacherModalOpen(false)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            {classTeacherMsg && (
              <div className="mx-4 mt-3 px-3 py-2 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-medium">
                {classTeacherMsg}
              </div>
            )}
            <div className="p-4 overflow-y-auto space-y-2.5">
              {allClasses.map((cls) => (
                <div
                  key={cls.id}
                  className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 p-3 rounded-xl border border-slate-200 bg-slate-50/50"
                >
                  <div className="font-bold text-sm text-slate-800">{cls.display_name}</div>
                  <div className="flex items-center gap-2">
                    <select
                      value={cls.class_teacher_id || ''}
                      onChange={(e) => handleAssignClassTeacher(cls.id, e.target.value)}
                      disabled={savingClassTeacherId === cls.id}
                      className="text-xs font-semibold p-2 border border-slate-300 rounded-lg bg-white text-slate-800 min-w-[220px]"
                    >
                      <option value="">-- No Class Teacher Assigned --</option>
                      {allTeachers.map((t) => (
                        <option key={t.id} value={t.id}>
                          {t.full_name} {t.staff_code ? `(${t.staff_code})` : ''}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Assign User Roles Modal (Head Teacher & Admin) */}
      {isRoleModalOpen && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl shadow-xl border border-slate-200 w-full max-w-3xl max-h-[85vh] flex flex-col">
            <div className="p-4 border-b border-slate-200 flex items-center justify-between">
              <div>
                <h3 className="font-bold text-slate-900 text-base">Assign Roles to Users</h3>
                <p className="text-xs text-slate-500">
                  Head Teacher &amp; Admin can grant or revoke roles to control what each user can view and manage.
                </p>
              </div>
              <button
                type="button"
                onClick={() => setIsRoleModalOpen(false)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="px-4 pt-3">
              <input
                type="text"
                placeholder="Search user by name or username..."
                value={userSearch}
                onChange={(e) => setUserSearch(e.target.value)}
                className="w-full text-xs p-2 border border-slate-300 rounded-lg"
              />
            </div>
            {roleMsg && (
              <div className="mx-4 mt-3 px-3 py-2 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-medium">
                {roleMsg}
              </div>
            )}
            <div className="p-4 overflow-y-auto space-y-3">
              {allUsers
                .filter(
                  (u) =>
                    u.full_name.toLowerCase().includes(userSearch.toLowerCase()) ||
                    u.username.toLowerCase().includes(userSearch.toLowerCase())
                )
                .map((u) => (
                  <div key={u.id} className="p-3 rounded-xl border border-slate-200 bg-slate-50/50 space-y-2">
                    <div className="flex items-center justify-between">
                      <div>
                        <span className="font-bold text-sm text-slate-900">{u.full_name}</span>
                        <span className="ml-2 text-xs font-mono text-slate-500">@{u.username}</span>
                      </div>
                      <button
                        type="button"
                        onClick={() => handleSaveUserRoles(u.id, u.roles)}
                        disabled={savingUserId === u.id}
                        className="flex items-center gap-1 px-3 py-1.5 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white text-xs font-semibold"
                      >
                        <Save className="w-3 h-3" />
                        <span>{savingUserId === u.id ? 'Saving...' : 'Save Roles'}</span>
                      </button>
                    </div>
                    <div className="flex flex-wrap gap-2">
                      {allRoles.map((r) => {
                        const checked = u.roles.includes(r.code);
                        return (
                          <label
                            key={r.code}
                            className={`flex items-center gap-1.5 px-2.5 py-1 rounded-md border text-[11px] font-semibold cursor-pointer ${
                              checked
                                ? 'bg-emerald-50 border-emerald-400 text-emerald-800'
                                : 'bg-white border-slate-200 text-slate-600'
                            }`}
                          >
                            <input
                              type="checkbox"
                              checked={checked}
                              onChange={() => toggleUserRole(u.id, r.code)}
                              className="rounded border-slate-300 text-emerald-600"
                            />
                            <span>{r.name}</span>
                          </label>
                        );
                      })}
                    </div>
                  </div>
                ))}
            </div>
          </div>
        </div>
      )}

      {/* Manage Class Students Modal (Move/Add existing students between classes) */}
      {isClassStudentsModalOpen && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl shadow-xl border border-slate-200 w-full max-w-4xl max-h-[88vh] flex flex-col">
            <div className="p-4 border-b border-slate-200 flex items-center justify-between">
              <div>
                <h3 className="font-bold text-slate-900 text-base">Manage Class Student List</h3>
                <p className="text-xs text-slate-500">
                  Add or move existing students between classes (e.g. Class A → Class B) without registering new students.
                </p>
              </div>
              <button
                type="button"
                onClick={() => setIsClassStudentsModalOpen(false)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            {classStudentsMsg && (
              <div className="mx-4 mt-3 px-3 py-2 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-medium">
                {classStudentsMsg}
              </div>
            )}
            <div className="p-4 grid grid-cols-1 md:grid-cols-2 gap-4 overflow-y-auto">
              {/* Left: Current Students in Target Class */}
              <div className="border border-slate-200 rounded-xl p-3 flex flex-col max-h-[60vh]">
                <label className="block text-xs font-semibold text-slate-500 uppercase mb-1">
                  Target Class ({manageClassStudents.length} students)
                </label>
                <select
                  value={manageClassId}
                  onChange={(e) => {
                    const cid = Number(e.target.value);
                    setManageClassId(cid);
                    loadClassStudentsForManage(cid);
                  }}
                  className="w-full text-xs font-semibold p-2 border border-slate-300 rounded-lg mb-2 bg-white"
                >
                  {allClasses.map((c) => (
                    <option key={c.id} value={c.id}>{c.display_name}</option>
                  ))}
                </select>
                <div className="flex flex-wrap gap-2 mb-3">
                  <button
                    type="button"
                    onClick={handleRemoveAllFromClass}
                    disabled={bulkBusy || manageClassStudents.length === 0}
                    className="flex-1 px-2.5 py-1.5 rounded-lg bg-red-600 hover:bg-red-700 disabled:opacity-40 text-white text-xs font-semibold"
                  >
                    Remove All ({manageClassStudents.length})
                  </button>
                  <button
                    type="button"
                    onClick={handleReEnrollAllWithdrawn}
                    disabled={bulkBusy || withdrawnClassStudents.length === 0}
                    className="flex-1 px-2.5 py-1.5 rounded-lg bg-emerald-700 hover:bg-emerald-800 disabled:opacity-40 text-white text-xs font-semibold"
                  >
                    Re-enroll Removed ({withdrawnClassStudents.length})
                  </button>
                </div>
                <div className="overflow-y-auto space-y-1.5 flex-1">
                  {manageClassStudents.map((st) => (
                    <div key={st.id} className="flex items-center justify-between gap-2 p-2 rounded-lg bg-slate-50 border border-slate-200 text-xs">
                      <div>
                        <div className="font-bold text-slate-800">{st.full_name}</div>
                        <div className="text-[11px] font-mono text-slate-500">{st.admission_no || '—'}</div>
                      </div>
                      <select
                        value=""
                        onChange={(e) => {
                          if (e.target.value) handleTransferStudent(st.id, Number(e.target.value));
                        }}
                        className="text-[11px] p-1 border border-slate-300 rounded bg-white text-slate-700"
                      >
                        <option value="">Move to...</option>
                        {allClasses.filter((c) => c.id !== manageClassId).map((c) => (
                          <option key={c.id} value={c.id}>{c.display_name}</option>
                        ))}
                      </select>
                    </div>
                  ))}
                </div>
              </div>

              {/* Right: Choose Existing List OR New (Import Excel File) */}
              <div className="border border-slate-200 rounded-xl p-3 flex flex-col max-h-[60vh]">
                <div className="flex items-center gap-2 mb-3 border-b border-slate-200 pb-2">
                  <button
                    type="button"
                    onClick={() => setEnrollSourceMode('EXISTING')}
                    className={`flex-1 px-2.5 py-1.5 rounded-lg text-xs font-bold transition-colors ${
                      enrollSourceMode === 'EXISTING'
                        ? 'bg-slate-900 text-white'
                        : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                    }`}
                  >
                    From Existing List
                  </button>
                  <button
                    type="button"
                    onClick={() => setEnrollSourceMode('EXCEL')}
                    className={`flex-1 px-2.5 py-1.5 rounded-lg text-xs font-bold transition-colors ${
                      enrollSourceMode === 'EXCEL'
                        ? 'bg-emerald-700 text-white'
                        : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                    }`}
                  >
                    New (Import Excel File)
                  </button>
                </div>

                {enrollSourceMode === 'EXISTING' ? (
                  <>
                    <div className="flex items-center justify-between gap-2 mb-1">
                      <label className="block text-xs font-semibold text-slate-500 uppercase">
                        Search Existing Students
                      </label>
                      <button
                        type="button"
                        onClick={handleBulkEnrollShown}
                        disabled={bulkBusy || studentPoolResults.filter((s) => s.class_id !== manageClassId).length === 0}
                        className="px-2.5 py-1 rounded bg-emerald-700 hover:bg-emerald-800 disabled:opacity-40 text-white text-xs font-semibold"
                      >
                        Enroll All Shown
                      </button>
                    </div>
                    <input
                      type="text"
                      value={studentPoolSearch}
                      onChange={(e) => searchAllStudentsForMove(e.target.value)}
                      placeholder="Type student name or admission no..."
                      className="w-full text-xs p-2 border border-slate-300 rounded-lg mb-3"
                    />
                    <div className="overflow-y-auto space-y-1.5 flex-1">
                      {studentPoolResults.map((st) => (
                        <div key={st.id} className="flex items-center justify-between gap-2 p-2 rounded-lg bg-slate-50 border border-slate-200 text-xs">
                          <div>
                            <div className="font-bold text-slate-800">{st.full_name}</div>
                            <div className="text-[11px] text-slate-500">
                              {st.admission_no || '—'} {st.current_class ? `• Currently: ${st.current_class}` : ''}
                            </div>
                          </div>
                          <button
                            type="button"
                            onClick={() => handleTransferStudent(st.id, manageClassId)}
                            disabled={st.class_id === manageClassId}
                            className="px-2.5 py-1 rounded bg-blue-700 hover:bg-blue-800 disabled:opacity-40 text-white text-[11px] font-semibold shrink-0"
                          >
                            {st.class_id === manageClassId ? 'In Class' : 'Add / Move Here'}
                          </button>
                        </div>
                      ))}
                    </div>
                  </>
                ) : (
                  <form onSubmit={handleImportExcelToClass} className="space-y-3 flex-1 flex flex-col justify-between">
                    <div className="space-y-3">
                      <p className="text-xs text-slate-600">
                        Upload an Excel (<code>.xlsx</code>, <code>.xls</code>) or CSV file containing the list of students to enroll directly into{' '}
                        <strong>{allClasses.find((c) => c.id === manageClassId)?.display_name || 'the selected class'}</strong>.
                      </p>
                      <button
                        type="button"
                        onClick={handleDownloadStudentTemplate}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-800 text-xs font-semibold border border-slate-300"
                      >
                        Download Excel Template (.xlsx)
                      </button>
                      <div>
                        <label className="block text-xs font-semibold text-slate-600 mb-1">
                          Select Excel / CSV File
                        </label>
                        <input
                          type="file"
                          accept=".xlsx,.xls,.csv"
                          required
                          onChange={(e) => setExcelFile(e.target.files?.[0] || null)}
                          className="block w-full text-xs text-slate-700 file:mr-3 file:py-2 file:px-3 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-emerald-50 file:text-emerald-800 hover:file:bg-emerald-100"
                        />
                      </div>
                    </div>
                    <button
                      type="submit"
                      disabled={bulkBusy || !excelFile}
                      className="w-full py-2.5 px-4 rounded-lg bg-emerald-700 hover:bg-emerald-800 disabled:opacity-50 text-white text-xs font-bold"
                    >
                      {bulkBusy ? 'Importing & Enrolling...' : 'Import Excel & Enroll All Students'}
                    </button>
                  </form>
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Manage Subject Assignments Modal (Assign, Reassign, Unassign) */}
      {isSubjectAssignModalOpen && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl shadow-xl border border-slate-200 w-full max-w-4xl max-h-[88vh] flex flex-col">
            <div className="p-4 border-b border-slate-200 flex items-center justify-between">
              <div>
                <h3 className="font-bold text-slate-900 text-base">Manage Teacher Subject Assignments</h3>
                <p className="text-xs text-slate-500">
                  Assign a subject to a teacher, reassign to another teacher, or unassign when needed.
                </p>
              </div>
              <button
                type="button"
                onClick={() => setIsSubjectAssignModalOpen(false)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleCreateSubjectAssignment} className="p-4 bg-slate-50 border-b border-slate-200 grid grid-cols-1 sm:grid-cols-4 gap-2 items-end">
              <div>
                <label className="block text-[11px] font-semibold text-slate-500 uppercase mb-1">Class</label>
                <select
                  value={assignClassId}
                  onChange={(e) => {
                    const nextCid = Number(e.target.value);
                    setAssignClassId(nextCid);
                    const existing = allAssignments.find((a) => a.class_id === nextCid && a.subject_id === assignSubjectId);
                    setAssignTeacherId(existing ? existing.teacher_id : '');
                  }}
                  className="w-full text-xs font-semibold p-2 border border-slate-300 rounded-lg bg-white"
                >
                  {allClasses.map((c) => (
                    <option key={c.id} value={c.id}>{c.display_name}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-[11px] font-semibold text-slate-500 uppercase mb-1">Subject</label>
                <select
                  value={assignSubjectId}
                  onChange={(e) => {
                    const nextSid = Number(e.target.value);
                    setAssignSubjectId(nextSid);
                    const existing = allAssignments.find((a) => a.class_id === assignClassId && a.subject_id === nextSid);
                    setAssignTeacherId(existing ? existing.teacher_id : '');
                  }}
                  className="w-full text-xs font-semibold p-2 border border-slate-300 rounded-lg bg-white"
                >
                  {allSubjects.map((s) => (
                    <option key={s.id} value={s.id}>{s.name || s.code}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-[11px] font-semibold text-slate-500 uppercase mb-1">Teacher</label>
                <select
                  value={assignTeacherId}
                  onChange={(e) => setAssignTeacherId(e.target.value)}
                  className="w-full text-xs font-semibold p-2 border border-slate-300 rounded-lg bg-white"
                >
                  <option value="">-- Select Teacher (Unassigned) --</option>
                  {allTeachers.map((t) => {
                    const isCurrent = allAssignments.some(
                      (a) => a.class_id === assignClassId && a.subject_id === assignSubjectId && a.teacher_id === t.id
                    );
                    return (
                      <option key={t.id} value={t.id}>
                        {t.full_name}{isCurrent ? ' (Assigned)' : ''}
                      </option>
                    );
                  })}
                </select>
              </div>
              <button
                type="submit"
                disabled={!assignTeacherId}
                className="px-3 py-2 rounded-lg bg-purple-700 hover:bg-purple-800 disabled:opacity-50 text-white text-xs font-semibold"
              >
                {allAssignments.some((a) => a.class_id === assignClassId && a.subject_id === assignSubjectId)
                  ? 'Reassign Subject'
                  : 'Assign Subject'}
              </button>
            </form>

            {assignMsg && (
              <div className="mx-4 mt-3 px-3 py-2 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-medium">
                {assignMsg}
              </div>
            )}

            <div className="px-4 pt-3 flex items-center justify-between gap-2">
              <span className="text-xs font-semibold text-slate-600">
                Current Assignments ({allAssignments.filter((a) => !assignFilterClassId || a.class_id === assignFilterClassId).length})
              </span>
              <select
                value={assignFilterClassId}
                onChange={(e) => setAssignFilterClassId(Number(e.target.value))}
                className="text-xs p-1.5 border border-slate-300 rounded-lg bg-white"
              >
                <option value={0}>All Classes</option>
                {allClasses.map((c) => (
                  <option key={c.id} value={c.id}>{c.display_name}</option>
                ))}
              </select>
            </div>

            <div className="p-4 overflow-y-auto space-y-2">
              {allAssignments
                .filter((a) => !assignFilterClassId || a.class_id === assignFilterClassId)
                .map((a) => (
                  <div key={a.id} className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 p-2.5 rounded-xl border border-slate-200 bg-white text-xs">
                    <div>
                      <span className="font-bold text-slate-900">{a.class_name}</span>
                      <span className="mx-1.5 text-slate-400">•</span>
                      <span className="font-semibold text-purple-800">{a.subject_name || a.subject_code}</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <select
                        value={a.teacher_id}
                        onChange={(e) => handleReassignSubject(a.id, e.target.value)}
                        className="text-xs font-semibold p-1.5 border border-slate-300 rounded-lg bg-slate-50 text-slate-800"
                      >
                        {allTeachers.map((t) => (
                          <option key={t.id} value={t.id}>{t.full_name}</option>
                        ))}
                      </select>
                      <button
                        type="button"
                        onClick={() => handleUnassignSubject(a.id)}
                        title="Unassign subject from teacher"
                        className="flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-red-50 hover:bg-red-100 text-red-700 border border-red-200 font-semibold"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                        <span>Unassign</span>
                      </button>
                    </div>
                  </div>
                ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
