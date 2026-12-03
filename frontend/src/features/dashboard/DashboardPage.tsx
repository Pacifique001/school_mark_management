import React, { useState, useEffect } from 'react';
import { PageHeader } from '@/components/common/PageHeader';
import { UnconfirmedBadge } from '@/components/common/UnconfirmedBadge';
import { useAuth } from '@/features/auth/AuthContext';
import { apiRequest } from '@/lib/api';
import {
  Calendar,
  Clock,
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
} from 'lucide-react';
import { Link } from 'react-router-dom';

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

export const DashboardPage: React.FC = () => {
  const { user, hasPermission, hasRole } = useAuth();
  const [activeTab, setActiveTab] = useState<'OVERVIEW' | 'WORKFLOW' | 'LEADERBOARD'>('OVERVIEW');
  const [myAssignments, setMyAssignments] = useState<MyAssignment[]>([]);
  const [selectedClassForStudents, setSelectedClassForStudents] = useState<{ className: string; subjectCode: string } | null>(null);
  const [classStudents, setClassStudents] = useState<ClassStudentItem[]>([]);
  const [loadingStudents, setLoadingStudents] = useState(false);

  useEffect(() => {
    if (hasRole('TEACHER')) {
      apiRequest<MyAssignment[]>('/assignments/my')
        .then(setMyAssignments)
        .catch(() => setMyAssignments([]));
    }
  }, [hasRole]);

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

  return (
    <div>
      <PageHeader
        title={`Welcome, ${user?.full_name || 'Academic Staff'}`}
        description="TTC SAVE Academic Marks Management & Reporting System • Academic Year 2026/2027"
      >
        <div className="flex items-center gap-2 bg-slate-100 p-1 rounded-lg border border-slate-200">
          <button
            onClick={() => setActiveTab('OVERVIEW')}
            className={`px-3 py-1.5 rounded-md text-xs font-semibold transition-colors ${
              activeTab === 'OVERVIEW' ? 'bg-white text-emerald-800 shadow-xs' : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Overview
          </button>
          <button
            onClick={() => setActiveTab('WORKFLOW')}
            className={`px-3 py-1.5 rounded-md text-xs font-semibold transition-colors ${
              activeTab === 'WORKFLOW' ? 'bg-white text-emerald-800 shadow-xs' : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Workflow Status
          </button>
          <button
            onClick={() => setActiveTab('LEADERBOARD')}
            className={`px-3 py-1.5 rounded-md text-xs font-semibold transition-colors ${
              activeTab === 'LEADERBOARD' ? 'bg-white text-emerald-800 shadow-xs' : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Top Performers
          </button>
        </div>
      </PageHeader>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-5 mb-8">
        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
          <div className="flex items-center justify-between text-slate-500 mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Academic Year</span>
            <Calendar className="w-4 h-4 text-emerald-600" />
          </div>
          <div className="text-2xl font-bold text-slate-900">2026/2027</div>
          <div className="text-xs text-emerald-700 font-semibold mt-1">Term 1 Active (Oct–Jan)</div>
        </div>

        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
          <div className="flex items-center justify-between text-slate-500 mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Active Students</span>
            <Users className="w-4 h-4 text-emerald-600" />
          </div>
          <div className="text-2xl font-bold text-slate-900">520 Students</div>
          <div className="text-xs text-slate-500 mt-1">13 Classes across 7 Options</div>
        </div>

        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
          <div className="flex items-center justify-between text-slate-500 mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Assessment Phase</span>
            <Clock className="w-4 h-4 text-blue-600" />
          </div>
          <div className="text-2xl font-bold text-slate-900">PR 1–3</div>
          <div className="text-xs text-slate-500 mt-1">Continuous Assessment & Selections</div>
        </div>

        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
          <div className="flex items-center justify-between text-slate-500 mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Engine Accuracy</span>
            <Cpu className="w-4 h-4 text-purple-600" />
          </div>
          <div className="text-2xl font-bold text-emerald-700">Deterministic</div>
          <div className="text-xs text-slate-500 mt-1">100% Pure Decimal Arithmetic</div>
        </div>
      </div>

      {activeTab === 'OVERVIEW' && (
        <>
          {hasRole('TEACHER') && (
            <div className="bg-white p-6 rounded-xl border border-emerald-200 shadow-xs mb-6">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h2 className="font-bold text-slate-900 text-base flex items-center gap-2">
                    <BookOpen className="w-4 h-4 text-emerald-700" />
                    <span>My Assigned Courses & Classes ({myAssignments.length})</span>
                  </h2>
                  <p className="text-xs text-slate-500 mt-0.5">
                    Select any course below to view the students in that class or enter/edit period marks.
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
                        <div className="text-xs font-mono font-bold text-emerald-700">{a.subject_code}</div>
                        <div className="font-bold text-sm text-slate-900">{a.class_name}</div>
                        {a.subject_name && <div className="text-xs text-slate-500">{a.subject_name}</div>}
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
          )}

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

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Dean / Principal Submission Progress */}
          <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-xs">
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-bold text-slate-900 text-base">Class Submission Progress</h2>
              <span className="text-xs font-medium text-slate-500">Term 1 (Oct–Nov)</span>
            </div>
            <div className="space-y-4">
              {[
                { name: '1 MSE A (Mathematics - Science)', pct: 85.7, sub: 18, total: 21 },
                { name: '1 MSE B (Mathematics - Science)', pct: 90.5, sub: 19, total: 21 },
                { name: '2 SME A (Science - Math - Econ)', pct: 75.0, sub: 15, total: 20 },
                { name: '3 SME A (Science - Math - Econ)', pct: 70.0, sub: 14, total: 20 },
              ].map((c) => (
                <div key={c.name} className="space-y-1.5">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-semibold text-slate-800">{c.name}</span>
                    <span className="text-slate-500">
                      {c.sub}/{c.total} subjects ({c.pct}%)
                    </span>
                  </div>
                  <div className="w-full bg-slate-100 h-2 rounded-full overflow-hidden">
                    <div
                      className="bg-emerald-600 h-full rounded-full transition-all"
                      style={{ width: `${c.pct}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Quick Navigation */}
          <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-xs">
            <h2 className="font-bold text-slate-900 text-base mb-2">Quick Navigation</h2>
            <p className="text-xs text-slate-500 mb-4">Access key modules according to your role permissions.</p>
            <div className="grid grid-cols-2 gap-3">
              {(hasPermission('teachers.assign') || hasPermission('users.manage')) && (
                <Link
                  to="/teachers"
                  className="p-3.5 rounded-lg border border-emerald-200 bg-emerald-50/30 hover:border-emerald-400 hover:bg-emerald-50/70 transition-all flex items-center justify-between group"
                >
                  <div>
                    <div className="font-semibold text-sm text-emerald-900 group-hover:text-emerald-950">
                      Teachers & Courses
                    </div>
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
                    <div className="font-semibold text-sm text-emerald-900 group-hover:text-emerald-950">
                      Courses & Combinations
                    </div>
                    <div className="text-xs text-emerald-700/80">Classes & Subjects</div>
                  </div>
                  <ArrowRight className="w-4 h-4 text-emerald-600" />
                </Link>
              )}

              <Link
                to="/marks"
                className="p-3.5 rounded-lg border border-slate-200 hover:border-emerald-300 hover:bg-emerald-50/40 transition-all flex items-center justify-between group"
              >
                <div>
                  <div className="font-semibold text-sm text-slate-800 group-hover:text-emerald-800">
                    Marks Entry Grid
                  </div>
                  <div className="text-xs text-slate-400">Continuous Assessment</div>
                </div>
                <ArrowRight className="w-4 h-4 text-slate-400 group-hover:text-emerald-600" />
              </Link>

              <Link
                to="/selections"
                className="p-3.5 rounded-lg border border-slate-200 hover:border-emerald-300 hover:bg-emerald-50/40 transition-all flex items-center justify-between group"
              >
                <div>
                  <div className="font-semibold text-sm text-slate-800 group-hover:text-emerald-800">
                    Mark Selections
                  </div>
                  <div className="text-xs text-slate-400">Teacher Aggregations</div>
                </div>
                <ArrowRight className="w-4 h-4 text-slate-400 group-hover:text-emerald-600" />
              </Link>

              <Link
                to="/results"
                className="p-3.5 rounded-lg border border-slate-200 hover:border-emerald-300 hover:bg-emerald-50/40 transition-all flex items-center justify-between group"
              >
                <div>
                  <div className="font-semibold text-sm text-slate-800 group-hover:text-emerald-800">
                    Term Results
                  </div>
                  <div className="text-xs text-slate-400">Rankings & Aggregation</div>
                </div>
                <ArrowRight className="w-4 h-4 text-slate-400 group-hover:text-emerald-600" />
              </Link>

              <Link
                to="/reports"
                className="p-3.5 rounded-lg border border-slate-200 hover:border-emerald-300 hover:bg-emerald-50/40 transition-all flex items-center justify-between group"
              >
                <div>
                  <div className="font-semibold text-sm text-slate-800 group-hover:text-emerald-800">
                    Report Cards
                  </div>
                  <div className="text-xs text-slate-400">Printable A4 MINEDUC</div>
                </div>
                <ArrowRight className="w-4 h-4 text-slate-400 group-hover:text-emerald-600" />
              </Link>
            </div>
          </div>
        </div>
        </>
      )}

      {activeTab === 'WORKFLOW' && (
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

      {activeTab === 'LEADERBOARD' && (
        <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-xs">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="font-bold text-slate-900 text-base">Top Performing Students — Year 1 MSE A</h2>
              <p className="text-xs text-slate-500">Based on verified continuous assessment & term calculations</p>
            </div>
            <UnconfirmedBadge title="Term 1 weights 50/50 pending confirmation" />
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="bg-slate-50 border-y border-slate-200 text-slate-600 font-semibold">
                  <th className="py-2.5 px-3 w-12 text-center">Rank</th>
                  <th className="py-2.5 px-3">Admission No</th>
                  <th className="py-2.5 px-3">Student Name</th>
                  <th className="py-2.5 px-3">Class</th>
                  <th className="py-2.5 px-3 text-right">Total Score</th>
                  <th className="py-2.5 px-3 text-right">%</th>
                  <th className="py-2.5 px-3 text-center">Grade</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {[
                  { rank: 1, adm: 'TTC/2026/001', name: 'UWASE Alice', cls: '1 MSE A', total: '444.9/490', pct: 90.8, grade: 'A' },
                  { rank: 2, adm: 'TTC/2026/004', name: 'INGABIRE Marie Claire', cls: '1 MSE A', total: '428.5/490', pct: 87.4, grade: 'A' },
                  { rank: 3, adm: 'TTC/2026/008', name: 'MUTUYIMANA Chantal', cls: '1 MSE A', total: '412.0/490', pct: 84.1, grade: 'A' },
                  { rank: 4, adm: 'TTC/2026/002', name: 'MUGISHA Jean de Dieu', cls: '1 MSE A', total: '395.2/490', pct: 80.7, grade: 'A' },
                  { rank: 5, adm: 'TTC/2026/007', name: 'MUKESHIMANA Diane', cls: '1 MSE A', total: '382.4/490', pct: 78.0, grade: 'B' },
                ].map((s) => (
                  <tr key={s.adm} className="hover:bg-slate-50/60">
                    <td className="py-2 px-3 text-center font-bold text-emerald-800">#{s.rank}</td>
                    <td className="py-2 px-3 font-mono text-slate-600">{s.adm}</td>
                    <td className="py-2 px-3 font-semibold text-slate-800">{s.name}</td>
                    <td className="py-2 px-3 text-slate-600">{s.cls}</td>
                    <td className="py-2 px-3 text-right font-mono text-slate-700">{s.total}</td>
                    <td className="py-2 px-3 text-right font-bold text-emerald-700">{s.pct}%</td>
                    <td className="py-2 px-3 text-center">
                      <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-100 text-emerald-800">
                        {s.grade}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
