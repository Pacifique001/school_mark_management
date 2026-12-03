import React, { useState, useEffect, useCallback } from 'react';
import { PageHeader } from '@/components/common/PageHeader';
import { UnconfirmedBadge } from '@/components/common/UnconfirmedBadge';
import { apiRequest } from '@/lib/api';
import { useAuth } from '@/features/auth/AuthContext';
import {
  Calendar,
  Layers,
  BookOpen,
  GraduationCap,
  Plus,
  Pencil,
  Trash2,
  X,
  AlertCircle,
  CheckCircle2,
} from 'lucide-react';

interface AcademicYear {
  id: number;
  label: string;
  starts_on: string;
  ends_on: string;
  status: string;
}

interface Level {
  id: number;
  name: string;
}

interface Combination {
  id: number;
  code: string;
  name: string;
  is_active: boolean;
}

interface ClassSection {
  id: number;
  academic_year_id: number;
  level_id: number;
  combination_id: number;
  stream: string;
  display_name: string;
}

interface Subject {
  id: number;
  code: string;
  name: string | null;
  category: string | null;
  is_active: boolean;
}

interface Term {
  id: number;
  academic_year_id: number;
  number: number;
  name: string;
  starts_on: string | null;
  ends_on: string | null;
}

export const AcademicSetupPage: React.FC = () => {
  const { hasPermission } = useAuth();
  const canConfig = hasPermission('acad.config');

  const [activeTab, setActiveTab] = useState<'classes' | 'combinations' | 'subjects' | 'terms'>('classes');
  const [years, setYears] = useState<AcademicYear[]>([]);
  const [levels, setLevels] = useState<Level[]>([]);
  const [combinations, setCombinations] = useState<Combination[]>([]);
  const [classes, setClasses] = useState<ClassSection[]>([]);
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [terms, setTerms] = useState<Term[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  // Modals
  const [showComboModal, setShowComboModal] = useState(false);
  const [comboCode, setComboCode] = useState('');
  const [comboName, setComboName] = useState('');

  const [showSubjectModal, setShowSubjectModal] = useState(false);
  const [subjCode, setSubjCode] = useState('');
  const [subjName, setSubjName] = useState('');
  const [subjCategory, setSubjCategory] = useState('academic');

  const [showClassModal, setShowClassModal] = useState(false);
  const [clsYearId, setClsYearId] = useState<number>(0);
  const [clsLevelId, setClsLevelId] = useState<number>(1);
  const [clsComboId, setClsComboId] = useState<number>(0);
  const [clsStream, setClsStream] = useState('A');
  const [clsDisplayName, setClsDisplayName] = useState('');

  // Edit modals
  const [editingClass, setEditingClass] = useState<ClassSection | null>(null);
  const [editClassName, setEditClassName] = useState('');
  const [editClassStream, setEditClassStream] = useState('');

  const [editingCombo, setEditingCombo] = useState<Combination | null>(null);
  const [editComboCode, setEditComboCode] = useState('');
  const [editComboName, setEditComboName] = useState('');

  const [editingSubject, setEditingSubject] = useState<Subject | null>(null);
  const [editSubjCode, setEditSubjCode] = useState('');
  const [editSubjName, setEditSubjName] = useState('');
  const [editSubjCategory, setEditSubjCategory] = useState('academic');

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [yList, lList, coList, clList, sList, tList] = await Promise.all([
        apiRequest<AcademicYear[]>('/academic-years'),
        apiRequest<Level[]>('/levels'),
        apiRequest<Combination[]>('/combinations'),
        apiRequest<ClassSection[]>('/classes'),
        apiRequest<Subject[]>('/subjects'),
        apiRequest<Term[]>('/terms'),
      ]);
      setYears(yList);
      setLevels(lList);
      setCombinations(coList);
      setClasses(clList);
      setSubjects(sList);
      setTerms(tList);
      if (yList.length > 0 && !clsYearId) setClsYearId(yList[0].id);
      if (lList.length > 0 && !clsLevelId) setClsLevelId(lList[0].id);
      if (coList.length > 0 && !clsComboId) setClsComboId(coList[0].id);
    } catch (err: any) {
      setError(err.message || 'Failed to load academic structure');
    } finally {
      setLoading(false);
    }
  }, [clsYearId, clsLevelId, clsComboId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleCreateCombination = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    setSuccessMsg(null);
    try {
      await apiRequest('/combinations', {
        method: 'POST',
        body: JSON.stringify({
          code: comboCode.trim().toUpperCase(),
          name: comboName.trim(),
          is_active: true,
        }),
      });
      setSuccessMsg(`Combination '${comboCode.trim().toUpperCase()}' created.`);
      setShowComboModal(false);
      setComboCode('');
      setComboName('');
      setActiveTab('combinations');
      await loadData();
    } catch (err: any) {
      setError(err.message || 'Failed to create combination');
    } finally {
      setSubmitting(false);
    }
  };

  const handleCreateSubject = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    setSuccessMsg(null);
    try {
      await apiRequest('/subjects', {
        method: 'POST',
        body: JSON.stringify({
          code: subjCode.trim().toUpperCase(),
          name: subjName.trim() || null,
          category: subjCategory || null,
          is_active: true,
        }),
      });
      setSuccessMsg(`Course '${subjCode.trim().toUpperCase()}' registered.`);
      setShowSubjectModal(false);
      setSubjCode('');
      setSubjName('');
      setActiveTab('subjects');
      await loadData();
    } catch (err: any) {
      setError(err.message || 'Failed to register course');
    } finally {
      setSubmitting(false);
    }
  };

  const handleCreateClass = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    setSuccessMsg(null);
    const comboObj = combinations.find((c) => c.id === Number(clsComboId));
    const autoName = clsDisplayName.trim() || `${clsLevelId} ${comboObj?.code || ''} ${clsStream}`.trim();
    try {
      await apiRequest('/classes', {
        method: 'POST',
        body: JSON.stringify({
          academic_year_id: Number(clsYearId),
          level_id: Number(clsLevelId),
          combination_id: Number(clsComboId),
          stream: clsStream.trim().toUpperCase(),
          display_name: autoName,
        }),
      });
      setSuccessMsg(`Class section '${autoName}' created.`);
      setShowClassModal(false);
      setClsDisplayName('');
      setActiveTab('classes');
      await loadData();
    } catch (err: any) {
      setError(err.message || 'Failed to create class section');
    } finally {
      setSubmitting(false);
    }
  };

  const handleUpdateClass = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingClass) return;
    setSubmitting(true);
    setError(null);
    try {
      await apiRequest(`/classes/${editingClass.id}`, {
        method: 'PATCH',
        body: JSON.stringify({ display_name: editClassName.trim(), stream: editClassStream.trim().toUpperCase() }),
      });
      setSuccessMsg('Class updated.');
      setEditingClass(null);
      await loadData();
    } catch (err: any) {
      setError(err.message || 'Failed to update class');
    } finally {
      setSubmitting(false);
    }
  };

  const handleDeleteClass = async (cls: ClassSection) => {
    if (!window.confirm(`Delete class '${cls.display_name}'?`)) return;
    setError(null);
    try {
      await apiRequest(`/classes/${cls.id}`, { method: 'DELETE' });
      setSuccessMsg(`Class '${cls.display_name}' deleted.`);
      await loadData();
    } catch (err: any) {
      setError(err.message || 'Cannot delete class (may have enrollments or marks)');
    }
  };

  const handleUpdateCombo = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingCombo) return;
    setSubmitting(true);
    setError(null);
    try {
      await apiRequest(`/combinations/${editingCombo.id}`, {
        method: 'PATCH',
        body: JSON.stringify({ code: editComboCode.trim().toUpperCase(), name: editComboName.trim() }),
      });
      setSuccessMsg('Combination updated.');
      setEditingCombo(null);
      await loadData();
    } catch (err: any) {
      setError(err.message || 'Failed to update combination');
    } finally {
      setSubmitting(false);
    }
  };

  const handleDeleteCombo = async (c: Combination) => {
    if (!window.confirm(`Delete combination '${c.code}'?`)) return;
    setError(null);
    try {
      await apiRequest(`/combinations/${c.id}`, { method: 'DELETE' });
      setSuccessMsg(`Combination '${c.code}' deleted.`);
      await loadData();
    } catch (err: any) {
      setError(err.message || 'Cannot delete combination (in use by classes)');
    }
  };

  const handleUpdateSubject = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingSubject) return;
    setSubmitting(true);
    setError(null);
    try {
      await apiRequest(`/subjects/${editingSubject.id}`, {
        method: 'PATCH',
        body: JSON.stringify({
          code: editSubjCode.trim().toUpperCase(),
          name: editSubjName.trim() || null,
          category: editSubjCategory || null,
        }),
      });
      setSuccessMsg('Course updated.');
      setEditingSubject(null);
      await loadData();
    } catch (err: any) {
      setError(err.message || 'Failed to update course');
    } finally {
      setSubmitting(false);
    }
  };

  const handleDeleteSubject = async (s: Subject) => {
    if (!window.confirm(`Delete course '${s.code}'?`)) return;
    setError(null);
    try {
      await apiRequest(`/subjects/${s.id}`, { method: 'DELETE' });
      setSuccessMsg(`Course '${s.code}' deleted.`);
      await loadData();
    } catch (err: any) {
      setError(err.message || 'Cannot delete course (assigned to teachers or templates)');
    }
  };

  const comboMap = Object.fromEntries(combinations.map((c) => [c.id, c]));
  const levelMap = Object.fromEntries(levels.map((l) => [l.id, l.name]));

  return (
    <div>
      <PageHeader
        title="Academic Structure"
        description="Configuration of Academic Years, Combinations, Class Streams, and Courses/Subjects."
      >
        {canConfig && (
          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={() => setShowSubjectModal(true)}
              className="flex items-center gap-1.5 px-3 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-xs shadow-xs transition-colors"
            >
              <Plus className="w-4 h-4" />
              <span>New Course</span>
            </button>
            <button
              onClick={() => setShowComboModal(true)}
              className="flex items-center gap-1.5 px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-900 text-white font-semibold text-xs shadow-xs transition-colors"
            >
              <Plus className="w-4 h-4" />
              <span>New Combination</span>
            </button>
            <button
              onClick={() => setShowClassModal(true)}
              className="flex items-center gap-1.5 px-3 py-2 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-slate-700 font-semibold text-xs shadow-xs transition-colors"
            >
              <Plus className="w-4 h-4" />
              <span>New Class</span>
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
      <div className="flex border-b border-slate-200 mb-6 space-x-4">
        <button
          onClick={() => setActiveTab('classes')}
          className={`flex items-center gap-2 pb-3 px-1 text-sm font-semibold border-b-2 transition-colors ${
            activeTab === 'classes'
              ? 'border-emerald-600 text-emerald-800'
              : 'border-transparent text-slate-500 hover:text-slate-800'
          }`}
        >
          <GraduationCap className="w-4 h-4" />
          <span>Class Sections ({classes.length})</span>
        </button>

        <button
          onClick={() => setActiveTab('combinations')}
          className={`flex items-center gap-2 pb-3 px-1 text-sm font-semibold border-b-2 transition-colors ${
            activeTab === 'combinations'
              ? 'border-emerald-600 text-emerald-800'
              : 'border-transparent text-slate-500 hover:text-slate-800'
          }`}
        >
          <Layers className="w-4 h-4" />
          <span>Combinations ({combinations.length})</span>
        </button>

        <button
          onClick={() => setActiveTab('subjects')}
          className={`flex items-center gap-2 pb-3 px-1 text-sm font-semibold border-b-2 transition-colors ${
            activeTab === 'subjects'
              ? 'border-emerald-600 text-emerald-800'
              : 'border-transparent text-slate-500 hover:text-slate-800'
          }`}
        >
          <BookOpen className="w-4 h-4" />
          <span>Courses / Subjects ({subjects.length})</span>
        </button>

        <button
          onClick={() => setActiveTab('terms')}
          className={`flex items-center gap-2 pb-3 px-1 text-sm font-semibold border-b-2 transition-colors ${
            activeTab === 'terms'
              ? 'border-emerald-600 text-emerald-800'
              : 'border-transparent text-slate-500 hover:text-slate-800'
          }`}
        >
          <Calendar className="w-4 h-4" />
          <span>Terms & Periods ({terms.length})</span>
        </button>
      </div>

      {loading ? (
        <div className="bg-white p-8 rounded-xl border border-slate-200 text-center text-sm text-slate-500">
          Loading academic structure...
        </div>
      ) : (
        <>
          {activeTab === 'classes' && (
            <div className="bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="bg-slate-50 border-b border-slate-200 text-xs font-semibold text-slate-500 uppercase">
                    <th className="py-3 px-4">Class Name</th>
                    <th className="py-3 px-4">Level</th>
                    <th className="py-3 px-4">Combination</th>
                    <th className="py-3 px-4">Stream</th>
                    {canConfig && <th className="py-3 px-4 text-right">Actions</th>}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 text-sm">
                  {classes.map((cls) => (
                    <tr key={cls.id} className="hover:bg-slate-50/70 transition-colors">
                      <td className="py-3 px-4 font-semibold text-slate-800">{cls.display_name}</td>
                      <td className="py-3 px-4 text-slate-600">{levelMap[cls.level_id] || `Year ${cls.level_id}`}</td>
                      <td className="py-3 px-4 font-mono text-xs font-bold text-emerald-700">
                        {comboMap[cls.combination_id]?.code || cls.combination_id}
                      </td>
                      <td className="py-3 px-4 text-slate-600">{cls.stream || '—'}</td>
                      {canConfig && (
                        <td className="py-3 px-4 text-right whitespace-nowrap">
                          <button
                            onClick={() => {
                              setEditingClass(cls);
                              setEditClassName(cls.display_name);
                              setEditClassStream(cls.stream);
                            }}
                            title="Edit Class"
                            className="p-1.5 rounded-lg text-slate-500 hover:text-emerald-700 hover:bg-emerald-50 mr-1"
                          >
                            <Pencil className="w-4 h-4" />
                          </button>
                          <button
                            onClick={() => handleDeleteClass(cls)}
                            title="Delete Class"
                            className="p-1.5 rounded-lg text-slate-400 hover:text-red-600 hover:bg-red-50"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {activeTab === 'combinations' && (
            <div className="bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="bg-slate-50 border-b border-slate-200 text-xs font-semibold text-slate-500 uppercase">
                    <th className="py-3 px-4">Code</th>
                    <th className="py-3 px-4">Combination Full Name</th>
                    <th className="py-3 px-4">Status</th>
                    {canConfig && <th className="py-3 px-4 text-right">Actions</th>}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 text-sm">
                  {combinations.map((c) => (
                    <tr key={c.id} className="hover:bg-slate-50/70">
                      <td className="py-3 px-4 font-mono font-bold text-emerald-700">{c.code}</td>
                      <td className="py-3 px-4 font-medium text-slate-800">{c.name}</td>
                      <td className="py-3 px-4">
                        <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-800">
                          {c.is_active ? 'Active' : 'Inactive'}
                        </span>
                      </td>
                      {canConfig && (
                        <td className="py-3 px-4 text-right whitespace-nowrap">
                          <button
                            onClick={() => {
                              setEditingCombo(c);
                              setEditComboCode(c.code);
                              setEditComboName(c.name);
                            }}
                            title="Edit Combination"
                            className="p-1.5 rounded-lg text-slate-500 hover:text-emerald-700 hover:bg-emerald-50 mr-1"
                          >
                            <Pencil className="w-4 h-4" />
                          </button>
                          <button
                            onClick={() => handleDeleteCombo(c)}
                            title="Delete Combination"
                            className="p-1.5 rounded-lg text-slate-400 hover:text-red-600 hover:bg-red-50"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {activeTab === 'subjects' && (
            <div className="bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="bg-slate-50 border-b border-slate-200 text-xs font-semibold text-slate-500 uppercase">
                    <th className="py-3 px-4">Code</th>
                    <th className="py-3 px-4">Course / Subject Name</th>
                    <th className="py-3 px-4">Category</th>
                    {canConfig && <th className="py-3 px-4 text-right">Actions</th>}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 text-sm">
                  {subjects.map((s) => (
                    <tr key={s.id} className="hover:bg-slate-50/70">
                      <td className="py-3 px-4 font-mono font-bold text-slate-700">{s.code}</td>
                      <td className="py-3 px-4 font-medium text-slate-800">
                        {s.name ? (
                          s.name
                        ) : (
                          <span className="inline-flex items-center gap-2 text-slate-400 italic">
                            Pending full name
                            <UnconfirmedBadge title="Subject full name not yet confirmed by TTC SAVE" />
                          </span>
                        )}
                      </td>
                      <td className="py-3 px-4">
                        <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-slate-100 text-slate-700">
                          {s.category || 'UNCONFIRMED'}
                        </span>
                      </td>
                      {canConfig && (
                        <td className="py-3 px-4 text-right whitespace-nowrap">
                          <button
                            onClick={() => {
                              setEditingSubject(s);
                              setEditSubjCode(s.code);
                              setEditSubjName(s.name || '');
                              setEditSubjCategory(s.category || 'academic');
                            }}
                            title="Edit Course"
                            className="p-1.5 rounded-lg text-slate-500 hover:text-emerald-700 hover:bg-emerald-50 mr-1"
                          >
                            <Pencil className="w-4 h-4" />
                          </button>
                          <button
                            onClick={() => handleDeleteSubject(s)}
                            title="Delete Course"
                            className="p-1.5 rounded-lg text-slate-400 hover:text-red-600 hover:bg-red-50"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {activeTab === 'terms' && (
            <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-xs space-y-4">
              {terms.map((t) => (
                <div key={t.id} className="flex items-center justify-between p-4 border border-slate-200 rounded-lg">
                  <div>
                    <div className="font-bold text-slate-800 text-base">
                      {t.name} ({years.find((y) => y.id === t.academic_year_id)?.label || '2026/2027'})
                    </div>
                    <div className="text-xs text-slate-500 mt-0.5">
                      {t.starts_on || '—'} to {t.ends_on || '—'}
                    </div>
                  </div>
                  <span className="px-3 py-1 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-800">
                    Term {t.number}
                  </span>
                </div>
              ))}
            </div>
          )}
        </>
      )}

      {/* New Combination Modal */}
      {showComboModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6 border border-slate-200">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-base font-bold text-slate-900">Register New Combination</h3>
              <button onClick={() => setShowComboModal(false)} className="text-slate-400 hover:text-slate-700">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleCreateCombination} className="space-y-3.5 text-sm">
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Combination Code *</label>
                <input
                  type="text"
                  required
                  value={comboCode}
                  onChange={(e) => setComboCode(e.target.value)}
                  placeholder="e.g. SME"
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg uppercase"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Full Name *</label>
                <input
                  type="text"
                  required
                  value={comboName}
                  onChange={(e) => setComboName(e.target.value)}
                  placeholder="e.g. Science and Mathematics Education"
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowComboModal(false)}
                  className="px-4 py-2 rounded-lg border border-slate-300 text-slate-700 font-semibold text-xs"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-4 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-xs disabled:opacity-50"
                >
                  {submitting ? 'Saving...' : 'Create Combination'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* New Course/Subject Modal */}
      {showSubjectModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6 border border-slate-200">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-base font-bold text-slate-900">Register New Course / Subject</h3>
              <button onClick={() => setShowSubjectModal(false)} className="text-slate-400 hover:text-slate-700">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleCreateSubject} className="space-y-3.5 text-sm">
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Course Code *</label>
                <input
                  type="text"
                  required
                  value={subjCode}
                  onChange={(e) => setSubjCode(e.target.value)}
                  placeholder="e.g. PHY"
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg uppercase"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Course Full Name</label>
                <input
                  type="text"
                  value={subjName}
                  onChange={(e) => setSubjName(e.target.value)}
                  placeholder="e.g. Physics"
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Category</label>
                <select
                  value={subjCategory}
                  onChange={(e) => setSubjCategory(e.target.value)}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                >
                  <option value="academic">Academic</option>
                  <option value="teaching_practice">Teaching Practice</option>
                  <option value="cocurricular">Co-curricular</option>
                </select>
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowSubjectModal(false)}
                  className="px-4 py-2 rounded-lg border border-slate-300 text-slate-700 font-semibold text-xs"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-4 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-xs disabled:opacity-50"
                >
                  {submitting ? 'Saving...' : 'Register Course'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* New Class Modal */}
      {showClassModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6 border border-slate-200">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-base font-bold text-slate-900">Create New Class Section</h3>
              <button onClick={() => setShowClassModal(false)} className="text-slate-400 hover:text-slate-700">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleCreateClass} className="space-y-3.5 text-sm">
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Academic Year *</label>
                <select
                  required
                  value={clsYearId}
                  onChange={(e) => setClsYearId(Number(e.target.value))}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                >
                  {years.map((y) => (
                    <option key={y.id} value={y.id}>
                      {y.label}
                    </option>
                  ))}
                </select>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Level *</label>
                  <select
                    required
                    value={clsLevelId}
                    onChange={(e) => setClsLevelId(Number(e.target.value))}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                  >
                    {levels.map((l) => (
                      <option key={l.id} value={l.id}>
                        {l.name}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Combination *</label>
                  <select
                    required
                    value={clsComboId}
                    onChange={(e) => setClsComboId(Number(e.target.value))}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                  >
                    {combinations.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.code}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Stream</label>
                  <input
                    type="text"
                    value={clsStream}
                    onChange={(e) => setClsStream(e.target.value)}
                    placeholder="A, B, or blank"
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg uppercase"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Display Name</label>
                  <input
                    type="text"
                    value={clsDisplayName}
                    onChange={(e) => setClsDisplayName(e.target.value)}
                    placeholder="Auto (e.g. 1 MSE C)"
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                  />
                </div>
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowClassModal(false)}
                  className="px-4 py-2 rounded-lg border border-slate-300 text-slate-700 font-semibold text-xs"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-4 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-xs disabled:opacity-50"
                >
                  {submitting ? 'Creating...' : 'Create Class'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Edit Class Modal */}
      {editingClass && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6 border border-slate-200">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-base font-bold text-slate-900">Edit Class Section</h3>
              <button onClick={() => setEditingClass(null)} className="text-slate-400 hover:text-slate-700">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleUpdateClass} className="space-y-3.5 text-sm">
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Display Name *</label>
                <input
                  type="text"
                  required
                  value={editClassName}
                  onChange={(e) => setEditClassName(e.target.value)}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Stream</label>
                <input
                  type="text"
                  value={editClassStream}
                  onChange={(e) => setEditClassStream(e.target.value)}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg uppercase"
                />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setEditingClass(null)} className="px-4 py-2 rounded-lg border border-slate-300 text-slate-700 font-semibold text-xs">Cancel</button>
                <button type="submit" disabled={submitting} className="px-4 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-xs disabled:opacity-50">Save Changes</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Edit Combination Modal */}
      {editingCombo && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6 border border-slate-200">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-base font-bold text-slate-900">Edit Combination</h3>
              <button onClick={() => setEditingCombo(null)} className="text-slate-400 hover:text-slate-700">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleUpdateCombo} className="space-y-3.5 text-sm">
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Code *</label>
                <input type="text" required value={editComboCode} onChange={(e) => setEditComboCode(e.target.value)} className="w-full px-3 py-2 border border-slate-300 rounded-lg uppercase" />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Full Name *</label>
                <input type="text" required value={editComboName} onChange={(e) => setEditComboName(e.target.value)} className="w-full px-3 py-2 border border-slate-300 rounded-lg" />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setEditingCombo(null)} className="px-4 py-2 rounded-lg border border-slate-300 text-slate-700 font-semibold text-xs">Cancel</button>
                <button type="submit" disabled={submitting} className="px-4 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-xs disabled:opacity-50">Save Changes</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Edit Subject Modal */}
      {editingSubject && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6 border border-slate-200">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-base font-bold text-slate-900">Edit Course / Subject</h3>
              <button onClick={() => setEditingSubject(null)} className="text-slate-400 hover:text-slate-700">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleUpdateSubject} className="space-y-3.5 text-sm">
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Course Code *</label>
                <input type="text" required value={editSubjCode} onChange={(e) => setEditSubjCode(e.target.value)} className="w-full px-3 py-2 border border-slate-300 rounded-lg uppercase" />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Course Full Name</label>
                <input type="text" value={editSubjName} onChange={(e) => setEditSubjName(e.target.value)} className="w-full px-3 py-2 border border-slate-300 rounded-lg" />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Category</label>
                <select value={editSubjCategory} onChange={(e) => setEditSubjCategory(e.target.value)} className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white">
                  <option value="academic">Academic</option>
                  <option value="teaching_practice">Teaching Practice</option>
                  <option value="cocurricular">Co-curricular</option>
                </select>
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setEditingSubject(null)} className="px-4 py-2 rounded-lg border border-slate-300 text-slate-700 font-semibold text-xs">Cancel</button>
                <button type="submit" disabled={submitting} className="px-4 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-xs disabled:opacity-50">Save Changes</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
