import React, { useState, useEffect, useCallback } from 'react';
import { PageHeader } from '@/components/common/PageHeader';
import { apiRequest } from '@/lib/api';
import { useAuth } from '@/features/auth/AuthContext';
import {
  UserPlus,
  BookOpen,
  Users,
  Plus,
  Pencil,
  Trash2,
  X,
  AlertCircle,
  CheckCircle2,
} from 'lucide-react';

interface TeacherItem {
  id: string;
  user_id: string;
  staff_no: string | null;
  username: string;
  full_name: string;
  email: string | null;
  phone: string | null;
  is_active: boolean;
}

interface ClassItem {
  id: number;
  display_name: string;
  level_id: number;
  combination_id: number;
  stream: string;
}

interface SubjectItem {
  id: number;
  code: string;
  name: string | null;
  category: string | null;
}

interface AssignmentItem {
  id: string;
  teacher_id: string;
  class_id: number;
  subject_id: number;
  teacher_name: string;
  staff_no: string | null;
  class_name: string;
  subject_code: string;
  subject_name: string | null;
}

export const TeachersPage: React.FC = () => {
  const { hasPermission } = useAuth();
  const canManageTeachers = hasPermission('teachers.assign') || hasPermission('users.manage');

  const [activeTab, setActiveTab] = useState<'teachers' | 'assignments'>('teachers');
  const [teachers, setTeachers] = useState<TeacherItem[]>([]);
  const [assignments, setAssignments] = useState<AssignmentItem[]>([]);
  const [classes, setClasses] = useState<ClassItem[]>([]);
  const [subjects, setSubjects] = useState<SubjectItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  // Register Teacher Modal State
  const [showTeacherModal, setShowTeacherModal] = useState(false);
  const [tFullName, setTFullName] = useState('');
  const [tStaffNo, setTStaffNo] = useState('');
  const [tUsername, setTUsername] = useState('');
  const [tEmail, setTEmail] = useState('');
  const [tPhone, setTPhone] = useState('');
  const [tPassword, setTPassword] = useState('');
  const [showTeacherPw, setShowTeacherPw] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  // Assign Course Modal State
  const [showAssignModal, setShowAssignModal] = useState(false);
  const [aTeacherId, setATeacherId] = useState('');
  const [aClassId, setAClassId] = useState<number>(0);
  const [aSubjectId, setASubjectId] = useState<number>(0);

  // Edit Assignment Modal State
  const [editingAssignment, setEditingAssignment] = useState<AssignmentItem | null>(null);
  const [eaTeacherId, setEaTeacherId] = useState('');
  const [eaClassId, setEaClassId] = useState<number>(0);
  const [eaSubjectId, setEaSubjectId] = useState<number>(0);

  // Filters
  const [teacherSearch, setTeacherSearch] = useState('');
  const [assignClassFilter, setAssignClassFilter] = useState<string>('ALL');
  const [assignSubjectFilter, setAssignSubjectFilter] = useState<string>('ALL');
  const [assignSearch, setAssignSearch] = useState('');

  // Edit Teacher Modal State
  const [editingTeacher, setEditingTeacher] = useState<TeacherItem | null>(null);
  const [eFullName, setEFullName] = useState('');
  const [eStaffNo, setEStaffNo] = useState('');
  const [eEmail, setEEmail] = useState('');
  const [ePhone, setEPhone] = useState('');
  const [eIsActive, setEIsActive] = useState(true);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [tList, aList, cList, sList] = await Promise.all([
        apiRequest<TeacherItem[]>('/teachers?active_only=false'),
        apiRequest<AssignmentItem[]>('/assignments'),
        apiRequest<ClassItem[]>('/classes'),
        apiRequest<SubjectItem[]>('/subjects'),
      ]);
      setTeachers(tList);
      setAssignments(aList);
      setClasses(cList);
      setSubjects(sList);
      if (tList.length > 0 && !aTeacherId) setATeacherId(tList[0].id);
      if (cList.length > 0 && !aClassId) setAClassId(cList[0].id);
      if (sList.length > 0 && !aSubjectId) setASubjectId(sList[0].id);
    } catch (err: any) {
      setError(err.message || 'Failed to load teachers and assignments');
    } finally {
      setLoading(false);
    }
  }, [aTeacherId, aClassId, aSubjectId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleRegisterTeacher = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    setSuccessMsg(null);
    try {
      await apiRequest('/teachers', {
        method: 'POST',
        body: JSON.stringify({
          full_name: tFullName,
          staff_no: tStaffNo || null,
          username: tUsername,
          email: tEmail || null,
          phone: tPhone || null,
          password: tPassword,
        }),
      });
      setSuccessMsg(`Teacher '${tFullName}' registered. Login username: '${tUsername}'.`);
      setShowTeacherModal(false);
      setTFullName('');
      setTStaffNo('');
      setTUsername('');
      setTEmail('');
      setTPhone('');
      setTPassword('');
      await loadData();
    } catch (err: any) {
      setError(err.message || 'Failed to register teacher');
    } finally {
      setSubmitting(false);
    }
  };

  const handleAssignCourse = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    setSuccessMsg(null);
    try {
      await apiRequest('/assignments', {
        method: 'POST',
        body: JSON.stringify({
          teacher_id: aTeacherId,
          class_id: Number(aClassId),
          subject_id: Number(aSubjectId),
        }),
      });
      setSuccessMsg('Course assigned to teacher successfully.');
      setShowAssignModal(false);
      setActiveTab('assignments');
      await loadData();
    } catch (err: any) {
      setError(err.message || 'Failed to assign course');
    } finally {
      setSubmitting(false);
    }
  };

  const handleRemoveAssignment = async (id: string) => {
    setError(null);
    setSuccessMsg(null);
    try {
      await apiRequest(`/assignments/${id}`, { method: 'DELETE' });
      setSuccessMsg('Assignment removed.');
      await loadData();
    } catch (err: any) {
      setError(err.message || 'Failed to remove assignment');
    }
  };

  const openEditAssignment = (a: AssignmentItem) => {
    setEditingAssignment(a);
    setEaTeacherId(a.teacher_id);
    setEaClassId(a.class_id);
    setEaSubjectId(a.subject_id);
  };

  const handleUpdateAssignment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingAssignment) return;
    setSubmitting(true);
    setError(null);
    setSuccessMsg(null);
    try {
      await apiRequest(`/assignments/${editingAssignment.id}`, {
        method: 'PATCH',
        body: JSON.stringify({
          teacher_id: eaTeacherId,
          class_id: Number(eaClassId),
          subject_id: Number(eaSubjectId),
        }),
      });
      setSuccessMsg('Course assignment updated successfully.');
      setEditingAssignment(null);
      await loadData();
    } catch (err: any) {
      setError(err.message || 'Failed to update course assignment');
    } finally {
      setSubmitting(false);
    }
  };

  const openEditTeacher = (t: TeacherItem) => {
    setEditingTeacher(t);
    setEFullName(t.full_name);
    setEStaffNo(t.staff_no || '');
    setEEmail(t.email || '');
    setEPhone(t.phone || '');
    setEIsActive(t.is_active);
  };

  const handleUpdateTeacher = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingTeacher) return;
    setSubmitting(true);
    setError(null);
    setSuccessMsg(null);
    try {
      await apiRequest(`/teachers/${editingTeacher.id}`, {
        method: 'PATCH',
        body: JSON.stringify({
          full_name: eFullName.trim(),
          staff_no: eStaffNo.trim() || null,
          email: eEmail.trim() || null,
          phone: ePhone.trim() || null,
          is_active: eIsActive,
        }),
      });
      setSuccessMsg(`Teacher '${eFullName.trim()}' updated.`);
      setEditingTeacher(null);
      await loadData();
    } catch (err: any) {
      setError(err.message || 'Failed to update teacher');
    } finally {
      setSubmitting(false);
    }
  };

  const handleDeleteTeacher = async (t: TeacherItem) => {
    if (!window.confirm(`Delete teacher '${t.full_name}' and remove their course assignments?`)) return;
    setError(null);
    setSuccessMsg(null);
    try {
      await apiRequest(`/teachers/${t.id}`, { method: 'DELETE' });
      setSuccessMsg(`Teacher '${t.full_name}' removed.`);
      await loadData();
    } catch (err: any) {
      setError(err.message || 'Failed to delete teacher');
    }
  };

  return (
    <div>
      <PageHeader
        title="Teachers & Course Assignments"
        description="Register teaching staff and assign subjects/courses across TTC SAVE class sections."
      >
        {canManageTeachers && (
          <div className="flex items-center gap-2">
            <button
              onClick={() => setShowTeacherModal(true)}
              className="flex items-center gap-2 px-3.5 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-xs shadow-xs transition-colors"
            >
              <UserPlus className="w-4 h-4" />
              <span>Register New Teacher</span>
            </button>
            <button
              onClick={() => setShowAssignModal(true)}
              className="flex items-center gap-2 px-3.5 py-2 rounded-lg bg-slate-800 hover:bg-slate-900 text-white font-semibold text-xs shadow-xs transition-colors"
            >
              <Plus className="w-4 h-4" />
              <span>Assign Course</span>
            </button>
          </div>
        )}
      </PageHeader>

      {error && (
        <div className="mb-4 p-3 rounded-lg bg-red-50 border border-red-200 flex items-center gap-2 text-xs text-red-700">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {successMsg && (
        <div className="mb-4 p-3 rounded-lg bg-emerald-50 border border-emerald-200 flex items-center gap-2 text-xs text-emerald-800">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{successMsg}</span>
        </div>
      )}

      {/* Tabs */}
      <div className="flex border-b border-slate-200 mb-6 space-x-6">
        <button
          onClick={() => setActiveTab('teachers')}
          className={`flex items-center gap-2 pb-3 px-1 text-sm font-semibold border-b-2 transition-colors ${
            activeTab === 'teachers'
              ? 'border-emerald-600 text-emerald-800'
              : 'border-transparent text-slate-500 hover:text-slate-800'
          }`}
        >
          <Users className="w-4 h-4" />
          <span>Teachers ({teachers.length})</span>
        </button>

        <button
          onClick={() => setActiveTab('assignments')}
          className={`flex items-center gap-2 pb-3 px-1 text-sm font-semibold border-b-2 transition-colors ${
            activeTab === 'assignments'
              ? 'border-emerald-600 text-emerald-800'
              : 'border-transparent text-slate-500 hover:text-slate-800'
          }`}
        >
          <BookOpen className="w-4 h-4" />
          <span>Course Assignments ({assignments.length})</span>
        </button>
      </div>

      {loading ? (
        <div className="bg-white p-8 rounded-xl border border-slate-200 text-center text-sm text-slate-500">
          Loading teachers and course assignments...
        </div>
      ) : activeTab === 'teachers' ? (
        <div>
          <div className="mb-3 flex items-center gap-3">
            <input
              type="text"
              placeholder="Filter teachers by name, username, or staff no..."
              value={teacherSearch}
              onChange={(e) => setTeacherSearch(e.target.value)}
              className="w-full max-w-md px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
            />
          </div>
          <div className="bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-xs font-semibold text-slate-500 uppercase">
                <th className="py-3 px-4">Staff No</th>
                <th className="py-3 px-4">Full Name</th>
                <th className="py-3 px-4">Username</th>
                <th className="py-3 px-4">Email</th>
                <th className="py-3 px-4">Phone</th>
                <th className="py-3 px-4">Status</th>
                {canManageTeachers && <th className="py-3 px-4 text-right">Actions</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-sm">
              {teachers.filter((t) => {
                const q = teacherSearch.trim().toLowerCase();
                if (!q) return true;
                return (
                  t.full_name.toLowerCase().includes(q) ||
                  t.username.toLowerCase().includes(q) ||
                  (t.staff_no || '').toLowerCase().includes(q)
                );
              }).length === 0 ? (
                <tr>
                  <td colSpan={7} className="py-8 text-center text-slate-400">
                    No teachers match your filter.
                  </td>
                </tr>
              ) : (
                teachers
                  .filter((t) => {
                    const q = teacherSearch.trim().toLowerCase();
                    if (!q) return true;
                    return (
                      t.full_name.toLowerCase().includes(q) ||
                      t.username.toLowerCase().includes(q) ||
                      (t.staff_no || '').toLowerCase().includes(q)
                    );
                  })
                  .map((t) => (
                  <tr key={t.id} className="hover:bg-slate-50/70">
                    <td className="py-3 px-4 font-mono text-xs text-slate-600">{t.staff_no || '—'}</td>
                    <td className="py-3 px-4 font-semibold text-slate-800">{t.full_name}</td>
                    <td className="py-3 px-4 font-mono text-xs text-slate-600">{t.username}</td>
                    <td className="py-3 px-4 text-slate-600">{t.email || '—'}</td>
                    <td className="py-3 px-4 text-slate-600">{t.phone || '—'}</td>
                    <td className="py-3 px-4">
                      <span
                        className={`px-2 py-0.5 rounded-full text-xs font-semibold ${
                          t.is_active ? 'bg-emerald-100 text-emerald-800' : 'bg-slate-100 text-slate-600'
                        }`}
                      >
                        {t.is_active ? 'Active' : 'Inactive'}
                      </span>
                    </td>
                    {canManageTeachers && (
                      <td className="py-3 px-4 text-right whitespace-nowrap">
                        <button
                          onClick={() => openEditTeacher(t)}
                          title="Edit Teacher"
                          className="p-1.5 rounded-lg text-slate-500 hover:text-emerald-700 hover:bg-emerald-50 transition-colors mr-1"
                        >
                          <Pencil className="w-4 h-4" />
                        </button>
                        <button
                          onClick={() => handleDeleteTeacher(t)}
                          title="Delete Teacher"
                          className="p-1.5 rounded-lg text-slate-400 hover:text-red-600 hover:bg-red-50 transition-colors"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </td>
                    )}
                  </tr>
                ))
              )}
            </tbody>
          </table>
          </div>
        </div>
      ) : (
        <div>
          <div className="mb-3 flex flex-wrap items-center gap-3">
            <input
              type="text"
              placeholder="Filter assignments by teacher, class, or subject..."
              value={assignSearch}
              onChange={(e) => setAssignSearch(e.target.value)}
              className="flex-1 min-w-[200px] max-w-sm px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
            />
            <select
              value={assignClassFilter}
              onChange={(e) => setAssignClassFilter(e.target.value)}
              className="px-3 py-2 text-xs font-semibold border border-slate-300 rounded-lg bg-white text-slate-700"
            >
              <option value="ALL">All Classes</option>
              {classes.map((c) => (
                <option key={c.id} value={String(c.id)}>
                  {c.display_name}
                </option>
              ))}
            </select>
            <select
              value={assignSubjectFilter}
              onChange={(e) => setAssignSubjectFilter(e.target.value)}
              className="px-3 py-2 text-xs font-semibold border border-slate-300 rounded-lg bg-white text-slate-700"
            >
              <option value="ALL">All Courses</option>
              {subjects.map((s) => (
                <option key={s.id} value={String(s.id)}>
                  {s.code} {s.name ? `— ${s.name}` : ''}
                </option>
              ))}
            </select>
          </div>
          <div className="bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-xs font-semibold text-slate-500 uppercase">
                <th className="py-3 px-4">Class Section</th>
                <th className="py-3 px-4">Course / Subject</th>
                <th className="py-3 px-4">Assigned Teacher</th>
                <th className="py-3 px-4">Staff No</th>
                {canManageTeachers && <th className="py-3 px-4 text-right">Actions</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-sm">
              {assignments.filter((a) => {
                if (assignClassFilter !== 'ALL' && String(a.class_id) !== assignClassFilter) return false;
                if (assignSubjectFilter !== 'ALL' && String(a.subject_id) !== assignSubjectFilter) return false;
                const q = assignSearch.trim().toLowerCase();
                if (!q) return true;
                return (
                  a.teacher_name.toLowerCase().includes(q) ||
                  a.class_name.toLowerCase().includes(q) ||
                  a.subject_code.toLowerCase().includes(q) ||
                  (a.subject_name || '').toLowerCase().includes(q)
                );
              }).length === 0 ? (
                <tr>
                  <td colSpan={5} className="py-8 text-center text-slate-400">
                    No course assignments match your filter.
                  </td>
                </tr>
              ) : (
                assignments
                  .filter((a) => {
                    if (assignClassFilter !== 'ALL' && String(a.class_id) !== assignClassFilter) return false;
                    if (assignSubjectFilter !== 'ALL' && String(a.subject_id) !== assignSubjectFilter) return false;
                    const q = assignSearch.trim().toLowerCase();
                    if (!q) return true;
                    return (
                      a.teacher_name.toLowerCase().includes(q) ||
                      a.class_name.toLowerCase().includes(q) ||
                      a.subject_code.toLowerCase().includes(q) ||
                      (a.subject_name || '').toLowerCase().includes(q)
                    );
                  })
                  .map((a) => (
                  <tr key={a.id} className="hover:bg-slate-50/70">
                    <td className="py-3 px-4 font-semibold text-slate-800">{a.class_name}</td>
                    <td className="py-3 px-4">
                      <span className="font-mono text-xs font-bold text-emerald-700 mr-2">{a.subject_code}</span>
                      <span className="text-slate-600">{a.subject_name || ''}</span>
                    </td>
                    <td className="py-3 px-4 font-medium text-slate-800">{a.teacher_name}</td>
                    <td className="py-3 px-4 font-mono text-xs text-slate-500">{a.staff_no || '—'}</td>
                    {canManageTeachers && (
                      <td className="py-3 px-4 text-right whitespace-nowrap">
                        <button
                          onClick={() => openEditAssignment(a)}
                          title="Edit Assignment"
                          className="p-1.5 rounded-lg text-slate-500 hover:text-emerald-700 hover:bg-emerald-50 transition-colors mr-1"
                        >
                          <Pencil className="w-4 h-4" />
                        </button>
                        <button
                          onClick={() => handleRemoveAssignment(a.id)}
                          title="Remove Assignment"
                          className="p-1.5 rounded-lg text-slate-400 hover:text-red-600 hover:bg-red-50 transition-colors"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </td>
                    )}
                  </tr>
                ))
              )}
            </tbody>
          </table>
          </div>
        </div>
      )}

      {/* Register Teacher Modal */}
      {showTeacherModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6 border border-slate-200">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-base font-bold text-slate-900">Register New Teacher</h3>
              <button onClick={() => setShowTeacherModal(false)} className="text-slate-400 hover:text-slate-700">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleRegisterTeacher} className="space-y-3.5 text-sm">
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Full Name *</label>
                <input
                  type="text"
                  required
                  value={tFullName}
                  onChange={(e) => setTFullName(e.target.value)}
                  placeholder="e.g. Jean Bosco Habimana"
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Username *</label>
                  <input
                    type="text"
                    required
                    value={tUsername}
                    onChange={(e) => setTUsername(e.target.value)}
                    placeholder="e.g. teacher_phy"
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Staff No</label>
                  <input
                    type="text"
                    value={tStaffNo}
                    onChange={(e) => setTStaffNo(e.target.value)}
                    placeholder="e.g. TTC-T-002"
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                  />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Email</label>
                  <input
                    type="email"
                    value={tEmail}
                    onChange={(e) => setTEmail(e.target.value)}
                    placeholder="teacher@ttcsave.rw"
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Phone</label>
                  <input
                    type="text"
                    value={tPhone}
                    onChange={(e) => setTPhone(e.target.value)}
                    placeholder="+250 78..."
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                  />
                </div>
              </div>
              <div className="border-t border-slate-200 pt-3">
                <div className="text-xs font-bold text-slate-700 uppercase mb-2">
                  Teacher Account Login Credentials
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Password for Teacher Login *</label>
                  <div className="flex gap-2">
                    <input
                      type={showTeacherPw ? 'text' : 'password'}
                      required
                      minLength={6}
                      value={tPassword}
                      onChange={(e) => setTPassword(e.target.value)}
                      placeholder="Enter password (min 6 chars)"
                      className="w-full px-3 py-2 border border-slate-300 rounded-lg font-mono text-xs"
                    />
                    <button
                      type="button"
                      onClick={() => setShowTeacherPw(!showTeacherPw)}
                      className="px-2.5 py-2 border border-slate-300 rounded-lg text-xs text-slate-600 hover:bg-slate-50"
                    >
                      {showTeacherPw ? 'Hide' : 'Show'}
                    </button>
                  </div>
                </div>
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowTeacherModal(false)}
                  className="px-4 py-2 rounded-lg border border-slate-300 text-slate-700 font-semibold text-xs"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-4 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-xs disabled:opacity-50"
                >
                  {submitting ? 'Saving...' : 'Register Teacher'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Assign Course Modal */}
      {showAssignModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6 border border-slate-200">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-base font-bold text-slate-900">Assign Course to Teacher</h3>
              <button onClick={() => setShowAssignModal(false)} className="text-slate-400 hover:text-slate-700">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleAssignCourse} className="space-y-3.5 text-sm">
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Teacher *</label>
                <select
                  required
                  value={aTeacherId}
                  onChange={(e) => setATeacherId(e.target.value)}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                >
                  {teachers.map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.full_name} ({t.staff_no || t.username})
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Class Section *</label>
                <select
                  required
                  value={aClassId}
                  onChange={(e) => setAClassId(Number(e.target.value))}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                >
                  {classes.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.display_name}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Course / Subject *</label>
                <select
                  required
                  value={aSubjectId}
                  onChange={(e) => setASubjectId(Number(e.target.value))}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                >
                  {subjects.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.code} {s.name ? `— ${s.name}` : ''}
                    </option>
                  ))}
                </select>
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowAssignModal(false)}
                  className="px-4 py-2 rounded-lg border border-slate-300 text-slate-700 font-semibold text-xs"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-4 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-xs disabled:opacity-50"
                >
                  {submitting ? 'Assigning...' : 'Assign Course'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Edit Teacher Modal */}
      {editingTeacher && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6 border border-slate-200">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-base font-bold text-slate-900">Edit Teacher</h3>
              <button onClick={() => setEditingTeacher(null)} className="text-slate-400 hover:text-slate-700">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleUpdateTeacher} className="space-y-3.5 text-sm">
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Full Name *</label>
                <input
                  type="text"
                  required
                  value={eFullName}
                  onChange={(e) => setEFullName(e.target.value)}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Staff No</label>
                  <input
                    type="text"
                    value={eStaffNo}
                    onChange={(e) => setEStaffNo(e.target.value)}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Status</label>
                  <select
                    value={eIsActive ? 'true' : 'false'}
                    onChange={(e) => setEIsActive(e.target.value === 'true')}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                  >
                    <option value="true">Active</option>
                    <option value="false">Inactive</option>
                  </select>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Email</label>
                  <input
                    type="email"
                    value={eEmail}
                    onChange={(e) => setEEmail(e.target.value)}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Phone</label>
                  <input
                    type="text"
                    value={ePhone}
                    onChange={(e) => setEPhone(e.target.value)}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                  />
                </div>
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setEditingTeacher(null)}
                  className="px-4 py-2 rounded-lg border border-slate-300 text-slate-700 font-semibold text-xs"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-4 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-xs disabled:opacity-50"
                >
                  {submitting ? 'Updating...' : 'Save Changes'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Edit Assignment Modal */}
      {editingAssignment && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6 border border-slate-200">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-base font-bold text-slate-900">Update Course Assignment</h3>
              <button onClick={() => setEditingAssignment(null)} className="text-slate-400 hover:text-slate-700">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleUpdateAssignment} className="space-y-3.5 text-sm">
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Teacher *</label>
                <select
                  required
                  value={eaTeacherId}
                  onChange={(e) => setEaTeacherId(e.target.value)}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                >
                  {teachers.map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.full_name} ({t.staff_no || t.username})
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Class Section *</label>
                <select
                  required
                  value={eaClassId}
                  onChange={(e) => setEaClassId(Number(e.target.value))}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                >
                  {classes.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.display_name}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Course / Subject *</label>
                <select
                  required
                  value={eaSubjectId}
                  onChange={(e) => setEaSubjectId(Number(e.target.value))}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                >
                  {subjects.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.code} {s.name ? `— ${s.name}` : ''}
                    </option>
                  ))}
                </select>
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setEditingAssignment(null)}
                  className="px-4 py-2 rounded-lg border border-slate-300 text-slate-700 font-semibold text-xs"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-4 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-xs disabled:opacity-50"
                >
                  {submitting ? 'Updating...' : 'Save Assignment'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
