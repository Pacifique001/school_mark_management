import React, { useState, useEffect, useCallback } from 'react';
import { PageHeader } from '@/components/common/PageHeader';
import { RosterImportModal } from './RosterImportModal';
import { apiRequest } from '@/lib/api';
import { useAuth } from '@/features/auth/AuthContext';
import {
  Users,
  UserPlus,
  Upload,
  Search,
  GraduationCap,
  Pencil,
  Trash2,
  Eye,
  X,
  AlertCircle,
  CheckCircle2,
  Award,
  Phone,
} from 'lucide-react';

interface ClassItem {
  id: number;
  display_name: string;
}

interface StudentRow {
  id: string;
  admission_no: string | null;
  full_name: string;
  gender: 'M' | 'F' | null;
  date_of_birth: string | null;
  phone: string | null;
  status: string;
  class_id: number | null;
  class_name: string | null;
  level_name: string | null;
  combination_code: string | null;
  guardian_name: string | null;
  guardian_phone: string | null;
}

interface StudentProfile extends StudentRow {
  guardians: { full_name: string; relationship: string | null; phone: string | null; address: string | null }[];
  enrollments: {
    enrollment_id: string;
    class_id: number;
    class_name: string;
    level_name: string;
    combination_code: string;
    academic_year: string;
    status: string;
    joined_on: string;
  }[];
  recent_marks: {
    subject_code: string;
    subject_name: string | null;
    assessment_title: string;
    score: number | null;
    max_mark: number;
    percentage: number | null;
  }[];
  average_percentage: number | null;
  latest_rank: number | null;
  class_size: number | null;
}

export const StudentListPage: React.FC = () => {
  const { hasPermission } = useAuth();
  const canManage = hasPermission('students.manage');

  const [classes, setClasses] = useState<ClassItem[]>([]);
  const [selectedClassId, setSelectedClassId] = useState<number | 'ALL'>('ALL');
  const [genderFilter, setGenderFilter] = useState<'ALL' | 'M' | 'F'>('ALL');
  const [statusFilter, setStatusFilter] = useState<string>('ALL');
  const [students, setStudents] = useState<StudentRow[]>([]);
  const [searchTerm, setSearchTerm] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const [isImportModalOpen, setIsImportModalOpen] = useState(false);

  // Add / Edit Student Modal
  const [showStudentModal, setShowStudentModal] = useState(false);
  const [editingStudent, setEditingStudent] = useState<StudentRow | null>(null);
  const [sAdm, setSAdm] = useState('');
  const [sName, setSName] = useState('');
  const [sGender, setSGender] = useState<'M' | 'F'>('F');
  const [sDob, setSDob] = useState('');
  const [sPhone, setSPhone] = useState('');
  const [sStatus, setSStatus] = useState('ACTIVE');
  const [sClassId, setSClassId] = useState<string>('');
  const [sGName, setSGName] = useState('');
  const [sGRel, setSGRel] = useState('Parent');
  const [sGPhone, setSGPhone] = useState('');

  // Profile Modal
  const [profileStudent, setProfileStudent] = useState<StudentProfile | null>(null);
  const [loadingProfile, setLoadingProfile] = useState(false);

  const loadClasses = useCallback(async () => {
    try {
      const cls = await apiRequest<ClassItem[]>('/classes');
      setClasses(cls);
    } catch {
      // handled in main load
    }
  }, []);

  const loadStudents = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const qs = new URLSearchParams({ page_size: '200' });
      if (selectedClassId !== 'ALL') qs.set('class_id', String(selectedClassId));
      if (searchTerm.trim()) qs.set('search', searchTerm.trim());
      const res = await apiRequest<{ items: StudentRow[]; total: number }>(`/students?${qs.toString()}`);
      setStudents(res.items);
    } catch (err: any) {
      setError(err.message || 'Failed to load students');
    } finally {
      setLoading(false);
    }
  }, [selectedClassId, searchTerm]);

  useEffect(() => {
    loadClasses();
  }, [loadClasses]);

  useEffect(() => {
    loadStudents();
  }, [loadStudents]);

  const openAddModal = () => {
    setEditingStudent(null);
    setSAdm('');
    setSName('');
    setSGender('F');
    setSDob('');
    setSPhone('');
    setSStatus('ACTIVE');
    setSClassId(selectedClassId !== 'ALL' ? String(selectedClassId) : (classes[0] ? String(classes[0].id) : ''));
    setSGName('');
    setSGRel('Parent');
    setSGPhone('');
    setShowStudentModal(true);
  };

  const openEditModal = (st: StudentRow) => {
    setEditingStudent(st);
    setSAdm(st.admission_no || '');
    setSName(st.full_name);
    setSGender(st.gender || 'F');
    setSDob(st.date_of_birth || '');
    setSPhone(st.phone || '');
    setSStatus(st.status || 'ACTIVE');
    setSClassId(st.class_id ? String(st.class_id) : '');
    setSGName(st.guardian_name || '');
    setSGRel('Parent');
    setSGPhone(st.guardian_phone || '');
    setShowStudentModal(true);
  };

  const handleSaveStudent = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    setSuccessMsg(null);
    try {
      const payload: any = {
        admission_no: sAdm.trim(),
        full_name: sName.trim(),
        gender: sGender,
        date_of_birth: sDob || null,
        phone: sPhone.trim() || null,
        status: sStatus,
        class_id: sClassId ? Number(sClassId) : null,
        guardian_name: sGName.trim() || null,
        guardian_relationship: sGRel.trim() || 'Parent',
        guardian_phone: sGPhone.trim() || null,
      };
      if (editingStudent) {
        await apiRequest(`/students/${editingStudent.id}`, {
          method: 'PATCH',
          body: JSON.stringify(payload),
        });
        setSuccessMsg(`Student '${sName.trim()}' updated.`);
      } else {
        await apiRequest('/students', {
          method: 'POST',
          body: JSON.stringify(payload),
        });
        setSuccessMsg(`Student '${sName.trim()}' registered.`);
      }
      setShowStudentModal(false);
      await loadStudents();
    } catch (err: any) {
      setError(err.message || 'Failed to save student');
    } finally {
      setSubmitting(false);
    }
  };

  const handleDeleteStudent = async (st: StudentRow) => {
    if (!window.confirm(`Delete student '${st.full_name}' (${st.admission_no})?`)) return;
    setError(null);
    setSuccessMsg(null);
    try {
      await apiRequest(`/students/${st.id}`, { method: 'DELETE' });
      setSuccessMsg(`Student '${st.full_name}' deleted.`);
      await loadStudents();
    } catch (err: any) {
      setError(err.message || 'Cannot delete student (may have existing marks)');
    }
  };

  const handleViewProfile = async (st: StudentRow) => {
    setLoadingProfile(true);
    setError(null);
    try {
      const prof = await apiRequest<StudentProfile>(`/students/${st.id}/profile`);
      setProfileStudent(prof);
    } catch (err: any) {
      setError(err.message || 'Failed to load student profile');
    } finally {
      setLoadingProfile(false);
    }
  };

  const visibleStudents = students.filter((s) => {
    if (genderFilter !== 'ALL' && s.gender !== genderFilter) return false;
    if (statusFilter !== 'ALL' && s.status !== statusFilter) return false;
    return true;
  });

  const maleCount = visibleStudents.filter((s) => s.gender === 'M').length;
  const femaleCount = visibleStudents.filter((s) => s.gender === 'F').length;
  const selectedClassName =
    selectedClassId === 'ALL'
      ? 'All Classes'
      : classes.find((c) => c.id === selectedClassId)?.display_name || '';

  return (
    <div>
      <PageHeader
        title="Students & Class Rosters"
        description="Register students, import Excel/CSV rosters, manage enrollments, and view student profiles & performance."
      >
        {canManage && (
          <>
            <button
              onClick={() => setIsImportModalOpen(true)}
              className="flex items-center gap-2 px-3.5 py-2 rounded-lg bg-white border border-slate-300 hover:bg-slate-50 text-slate-700 font-semibold text-xs shadow-xs transition-colors"
            >
              <Upload className="w-4 h-4 text-slate-500" />
              <span>Import Excel / CSV</span>
            </button>
            <button
              onClick={openAddModal}
              className="flex items-center gap-2 px-3.5 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-xs shadow-xs transition-colors"
            >
              <UserPlus className="w-4 h-4" />
              <span>Register Student</span>
            </button>
          </>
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

      {/* Class Selector Bar */}
      <div className="bg-white p-4 rounded-xl shadow-xs border border-slate-200 mb-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg bg-emerald-50 border border-emerald-200 flex items-center justify-center text-emerald-800">
            <GraduationCap className="w-5 h-5" />
          </div>
          <div>
            <div className="text-xs font-semibold text-slate-500 uppercase">Filter by Class Stream</div>
            <select
              value={selectedClassId}
              onChange={(e) => setSelectedClassId(e.target.value === 'ALL' ? 'ALL' : Number(e.target.value))}
              className="mt-0.5 font-bold text-slate-900 text-base bg-transparent border-0 focus:ring-0 p-0 cursor-pointer"
            >
              <option value="ALL">All Classes</option>
              {classes.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.display_name}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="flex items-center gap-4 text-xs font-semibold">
          <div className="px-3 py-1.5 rounded-lg bg-slate-100 text-slate-700 flex items-center gap-1.5">
            <Users className="w-4 h-4 text-slate-500" />
            <span>Total: {visibleStudents.length}</span>
          </div>
          <div className="px-3 py-1.5 rounded-lg bg-blue-50 text-blue-800 border border-blue-200">
            Male: {maleCount}
          </div>
          <div className="px-3 py-1.5 rounded-lg bg-pink-50 text-pink-800 border border-pink-200">
            Female: {femaleCount}
          </div>
        </div>
      </div>

      {/* Search & Filters Bar */}
      <div className="flex flex-wrap items-center gap-3 mb-4">
        <div className="relative flex-1 min-w-[220px] max-w-md">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            placeholder="Search by admission number or student name..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full pl-9 pr-3 py-2 text-sm border border-slate-300 rounded-lg bg-white focus:ring-2 focus:ring-emerald-500"
          />
        </div>
        <select
          value={genderFilter}
          onChange={(e) => setGenderFilter(e.target.value as 'ALL' | 'M' | 'F')}
          className="px-3 py-2 text-xs font-semibold border border-slate-300 rounded-lg bg-white text-slate-700"
        >
          <option value="ALL">All Genders</option>
          <option value="F">Female (F)</option>
          <option value="M">Male (M)</option>
        </select>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="px-3 py-2 text-xs font-semibold border border-slate-300 rounded-lg bg-white text-slate-700"
        >
          <option value="ALL">All Statuses</option>
          <option value="ACTIVE">ACTIVE</option>
          <option value="TRANSFERRED">TRANSFERRED</option>
          <option value="SUSPENDED">SUSPENDED</option>
          <option value="GRADUATED">GRADUATED</option>
          <option value="WITHDRAWN">WITHDRAWN</option>
        </select>
        {(selectedClassId !== 'ALL' || genderFilter !== 'ALL' || statusFilter !== 'ALL' || searchTerm) && (
          <button
            type="button"
            onClick={() => {
              setSelectedClassId('ALL');
              setGenderFilter('ALL');
              setStatusFilter('ALL');
              setSearchTerm('');
            }}
            className="px-3 py-2 text-xs font-semibold text-slate-600 hover:text-slate-900 border border-slate-300 rounded-lg bg-white"
          >
            Reset Filters
          </button>
        )}
      </div>

      {/* Roster Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="bg-slate-50 border-b border-slate-200 text-xs font-semibold text-slate-500 uppercase">
              <th className="py-3 px-4">Admission No</th>
              <th className="py-3 px-4">Student Name</th>
              <th className="py-3 px-4">Class / Level</th>
              <th className="py-3 px-4 text-center">Gender</th>
              <th className="py-3 px-4">Parent / Guardian</th>
              <th className="py-3 px-4">Status</th>
              <th className="py-3 px-4 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 text-sm">
            {loading ? (
              <tr>
                <td colSpan={7} className="py-12 text-center text-slate-400">
                  Loading students...
                </td>
              </tr>
            ) : visibleStudents.length === 0 ? (
              <tr>
                <td colSpan={7} className="py-12 text-center text-slate-400">
                  No students match the selected filters.
                </td>
              </tr>
            ) : (
              visibleStudents.map((st) => (
                <tr key={st.id} className="hover:bg-slate-50/70 transition-colors">
                  <td className="py-3 px-4 font-mono text-xs font-semibold text-emerald-700">
                    {st.admission_no || '—'}
                  </td>
                  <td className="py-3 px-4 font-semibold text-slate-800">{st.full_name}</td>
                  <td className="py-3 px-4 text-slate-600">
                    {st.class_name ? (
                      <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-700 text-xs font-semibold">
                        {st.class_name}
                      </span>
                    ) : (
                      'Unassigned'
                    )}
                  </td>
                  <td className="py-3 px-4 text-center">
                    <span
                      className={`px-2 py-0.5 rounded-full text-xs font-semibold ${
                        st.gender === 'F' ? 'bg-pink-100 text-pink-800' : 'bg-blue-100 text-blue-800'
                      }`}
                    >
                      {st.gender || '—'}
                    </span>
                  </td>
                  <td className="py-3 px-4 text-xs text-slate-600">
                    {st.guardian_name || '—'} {st.guardian_phone ? `(${st.guardian_phone})` : ''}
                  </td>
                  <td className="py-3 px-4">
                    <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-800">
                      {st.status}
                    </span>
                  </td>
                  <td className="py-3 px-4 text-right whitespace-nowrap">
                    <button
                      onClick={() => handleViewProfile(st)}
                      title="View Student Profile"
                      className="inline-flex items-center gap-1 px-2 py-1 rounded-lg text-emerald-700 hover:bg-emerald-50 font-semibold text-xs mr-1"
                    >
                      <Eye className="w-3.5 h-3.5" />
                      <span>Profile</span>
                    </button>
                    {canManage && (
                      <>
                        <button
                          onClick={() => openEditModal(st)}
                          title="Edit Student"
                          className="p-1.5 rounded-lg text-slate-500 hover:text-emerald-700 hover:bg-emerald-50 mr-1"
                        >
                          <Pencil className="w-4 h-4" />
                        </button>
                        <button
                          onClick={() => handleDeleteStudent(st)}
                          title="Delete Student"
                          className="p-1.5 rounded-lg text-slate-400 hover:text-red-600 hover:bg-red-50"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </>
                    )}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      <RosterImportModal
        isOpen={isImportModalOpen}
        onClose={() => setIsImportModalOpen(false)}
        classId={selectedClassId === 'ALL' ? null : selectedClassId}
        classSectionName={selectedClassName}
        onImportSuccess={loadStudents}
      />

      {/* Register / Edit Student Modal */}
      {showStudentModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-lg w-full p-6 border border-slate-200 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-base font-bold text-slate-900">
                {editingStudent ? 'Edit Student Record' : 'Register New Student'}
              </h3>
              <button onClick={() => setShowStudentModal(false)} className="text-slate-400 hover:text-slate-700">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleSaveStudent} className="space-y-3.5 text-sm">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Admission No / Student ID *</label>
                  <input
                    type="text"
                    required
                    value={sAdm}
                    onChange={(e) => setSAdm(e.target.value)}
                    placeholder="e.g. TTC/2026/001"
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg font-mono text-xs"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Gender *</label>
                  <select
                    value={sGender}
                    onChange={(e) => setSGender(e.target.value as 'M' | 'F')}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                  >
                    <option value="F">Female (F)</option>
                    <option value="M">Male (M)</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Full Name *</label>
                <input
                  type="text"
                  required
                  value={sName}
                  onChange={(e) => setSName(e.target.value)}
                  placeholder="e.g. UWASE Alice"
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Class Section</label>
                  <select
                    value={sClassId}
                    onChange={(e) => setSClassId(e.target.value)}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                  >
                    <option value="">-- Unassigned --</option>
                    {classes.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.display_name}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Date of Birth</label>
                  <input
                    type="date"
                    value={sDob}
                    onChange={(e) => setSDob(e.target.value)}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Student Phone</label>
                  <input
                    type="text"
                    value={sPhone}
                    onChange={(e) => setSPhone(e.target.value)}
                    placeholder="+250 78..."
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Status</label>
                  <select
                    value={sStatus}
                    onChange={(e) => setSStatus(e.target.value)}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                  >
                    <option value="ACTIVE">ACTIVE</option>
                    <option value="TRANSFERRED">TRANSFERRED</option>
                    <option value="SUSPENDED">SUSPENDED</option>
                    <option value="GRADUATED">GRADUATED</option>
                    <option value="WITHDRAWN">WITHDRAWN</option>
                  </select>
                </div>
              </div>

              <div className="border-t border-slate-200 pt-3">
                <div className="text-xs font-bold text-slate-700 uppercase mb-2">Parent / Guardian Details</div>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-semibold text-slate-600 mb-1">Guardian Name</label>
                    <input
                      type="text"
                      value={sGName}
                      onChange={(e) => setSGName(e.target.value)}
                      placeholder="Parent / Guardian full name"
                      className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-600 mb-1">Guardian Phone</label>
                    <input
                      type="text"
                      value={sGPhone}
                      onChange={(e) => setSGPhone(e.target.value)}
                      placeholder="+250 78..."
                      className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                    />
                  </div>
                </div>
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowStudentModal(false)}
                  className="px-4 py-2 rounded-lg border border-slate-300 text-slate-700 font-semibold text-xs"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-4 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-xs disabled:opacity-50"
                >
                  {submitting ? 'Saving...' : editingStudent ? 'Save Changes' : 'Register Student'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Student Profile Modal */}
      {(profileStudent || loadingProfile) && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-2xl max-w-2xl w-full p-6 border border-slate-200 max-h-[90vh] overflow-y-auto">
            {loadingProfile || !profileStudent ? (
              <div className="py-12 text-center text-sm text-slate-500">Loading student profile...</div>
            ) : (
              <>
                <div className="flex items-start justify-between border-b border-slate-200 pb-4 mb-4">
                  <div>
                    <div className="text-xs font-mono font-bold text-emerald-700">
                      ID: {profileStudent.admission_no || profileStudent.id}
                    </div>
                    <h3 className="text-xl font-bold text-slate-900 mt-0.5">{profileStudent.full_name}</h3>
                    <div className="text-xs text-slate-500 mt-1">
                      Class: <strong className="text-slate-800">{profileStudent.class_name || 'Unassigned'}</strong>
                      {profileStudent.level_name && ` • ${profileStudent.level_name}`}
                      {profileStudent.combination_code && ` (${profileStudent.combination_code})`}
                    </div>
                  </div>
                  <button
                    onClick={() => setProfileStudent(null)}
                    className="p-1 rounded-lg text-slate-400 hover:text-slate-700"
                  >
                    <X className="w-5 h-5" />
                  </button>
                </div>

                {/* KPI Summary */}
                <div className="grid grid-cols-3 gap-3 mb-5">
                  <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                    <div className="text-[11px] font-semibold text-slate-500 uppercase">Status & Gender</div>
                    <div className="text-sm font-bold text-slate-800 mt-0.5">
                      {profileStudent.status} • {profileStudent.gender || '—'}
                    </div>
                  </div>
                  <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200">
                    <div className="text-[11px] font-semibold text-emerald-700 uppercase">Class Average</div>
                    <div className="text-sm font-bold text-emerald-900 mt-0.5">
                      {profileStudent.average_percentage !== null ? `${profileStudent.average_percentage}%` : 'No marks yet'}
                    </div>
                  </div>
                  <div className="p-3 rounded-lg bg-blue-50 border border-blue-200">
                    <div className="text-[11px] font-semibold text-blue-700 uppercase">Latest Position</div>
                    <div className="text-sm font-bold text-blue-900 mt-0.5">
                      {profileStudent.latest_rank
                        ? `#${profileStudent.latest_rank} / ${profileStudent.class_size || '?'}`
                        : 'Not ranked yet'}
                    </div>
                  </div>
                </div>

                {/* Parent / Guardian Info */}
                <div className="mb-5">
                  <h4 className="text-xs font-bold uppercase text-slate-600 mb-2 flex items-center gap-1.5">
                    <Phone className="w-3.5 h-3.5 text-emerald-700" />
                    <span>Parent / Guardian Information</span>
                  </h4>
                  {profileStudent.guardians.length === 0 ? (
                    <div className="text-xs text-slate-400 italic p-3 bg-slate-50 rounded-lg border border-slate-200">
                      No parent/guardian record linked yet.
                    </div>
                  ) : (
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                      {profileStudent.guardians.map((g, idx) => (
                        <div key={idx} className="p-3 bg-slate-50 rounded-lg border border-slate-200 text-xs">
                          <div className="font-bold text-slate-800">{g.full_name}</div>
                          <div className="text-slate-500">{g.relationship || 'Parent'}</div>
                          <div className="font-mono text-slate-700 mt-1">{g.phone || 'No phone'}</div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {/* Enrollment History */}
                <div className="mb-5">
                  <h4 className="text-xs font-bold uppercase text-slate-600 mb-2">Enrollment History (Levels & Years)</h4>
                  {profileStudent.enrollments.length === 0 ? (
                    <div className="text-xs text-slate-400 italic">No enrollments recorded.</div>
                  ) : (
                    <div className="border border-slate-200 rounded-lg overflow-hidden">
                      <table className="w-full text-left text-xs">
                        <thead className="bg-slate-50 border-b border-slate-200 text-slate-500">
                          <tr>
                            <th className="py-2 px-3">Academic Year</th>
                            <th className="py-2 px-3">Level</th>
                            <th className="py-2 px-3">Class</th>
                            <th className="py-2 px-3">Status</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                          {profileStudent.enrollments.map((enr) => (
                            <tr key={enr.enrollment_id}>
                              <td className="py-2 px-3 font-medium">{enr.academic_year}</td>
                              <td className="py-2 px-3">{enr.level_name}</td>
                              <td className="py-2 px-3 font-semibold">{enr.class_name}</td>
                              <td className="py-2 px-3">{enr.status}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>

                {/* Class Performance */}
                <div>
                  <h4 className="text-xs font-bold uppercase text-slate-600 mb-2 flex items-center gap-1.5">
                    <Award className="w-3.5 h-3.5 text-emerald-700" />
                    <span>Class Performance & Marks</span>
                  </h4>
                  {profileStudent.recent_marks.length === 0 ? (
                    <div className="text-xs text-slate-400 italic p-3 bg-slate-50 rounded-lg border border-slate-200">
                      No assessment marks recorded for this student yet.
                    </div>
                  ) : (
                    <div className="border border-slate-200 rounded-lg overflow-hidden max-h-48 overflow-y-auto">
                      <table className="w-full text-left text-xs">
                        <thead className="bg-slate-50 border-b border-slate-200 text-slate-500">
                          <tr>
                            <th className="py-2 px-3">Subject</th>
                            <th className="py-2 px-3">Assessment</th>
                            <th className="py-2 px-3 text-right">Score</th>
                            <th className="py-2 px-3 text-right">%</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                          {profileStudent.recent_marks.map((m, idx) => (
                            <tr key={idx}>
                              <td className="py-2 px-3 font-bold text-emerald-800">{m.subject_code}</td>
                              <td className="py-2 px-3 text-slate-700">{m.assessment_title}</td>
                              <td className="py-2 px-3 text-right font-mono">
                                {m.score !== null ? `${m.score} / ${m.max_mark}` : '—'}
                              </td>
                              <td className="py-2 px-3 text-right font-bold">
                                {m.percentage !== null ? `${m.percentage}%` : '—'}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
