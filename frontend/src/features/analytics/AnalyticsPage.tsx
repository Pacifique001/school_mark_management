import React, { useEffect, useState } from 'react';
import { PageHeader } from '@/components/common/PageHeader';
import { apiRequest } from '@/lib/api';
import { BarChart3, Users, TrendingUp, AlertTriangle, BookOpen, CheckCircle2 } from 'lucide-react';

interface ClassSummary {
  id: number;
  display_name: string;
  enrolled_count: number;
  assessments_count: number;
  marks_count: number;
  avg_pct: number | null;
  pass_count: number;
  below_half_count: number;
  pass_rate_pct: number | null;
}

interface SubjectPerformance {
  subject_id: number;
  subject_code: string;
  subject_name: string;
  teacher_name: string;
  assessments_count: number;
  marks_count: number;
  avg_pct: number | null;
  min_pct: number | null;
  max_pct: number | null;
  pass_count: number;
  below_half_count: number;
  pass_rate_pct: number | null;
}

interface ClassAnalyticsResponse {
  classes: ClassSummary[];
  selected_class: ClassSummary | null;
  subjects: SubjectPerformance[];
}

export const AnalyticsPage: React.FC = () => {
  const [data, setData] = useState<ClassAnalyticsResponse | null>(null);
  const [selectedClassId, setSelectedClassId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const loadAnalytics = async (cid?: number | null) => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const qs = cid ? `?class_id=${cid}` : '';
      const res = await apiRequest<ClassAnalyticsResponse>(`/analytics/class-performance${qs}`);
      setData(res);
      if (res.selected_class && cid !== res.selected_class.id) {
        setSelectedClassId(res.selected_class.id);
      }
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to load class performance analytics.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAnalytics();
  }, []);

  const handleClassChange = (cid: number) => {
    setSelectedClassId(cid);
    loadAnalytics(cid);
  };

  const selected = data?.selected_class;
  const classes = data?.classes || [];
  const subjects = data?.subjects || [];
  const assessedSubjects = subjects.filter((s) => s.marks_count > 0);

  return (
    <div>
      <PageHeader
        title="Class & Subject Performance Analytics"
        description="Analyze class averages, pass rates, and subject-by-subject performance across TTC SAVE."
      >
        <div className="flex items-center gap-2">
          <label className="text-xs font-semibold text-slate-500 uppercase">Class:</label>
          <select
            value={selectedClassId ?? ''}
            onChange={(e) => handleClassChange(Number(e.target.value))}
            className="text-xs font-semibold p-2 border border-slate-300 rounded-lg bg-white text-slate-800 min-w-[160px]"
          >
            {classes.map((c) => (
              <option key={c.id} value={c.id}>
                {c.display_name} {c.avg_pct !== null ? `(${c.avg_pct}%)` : '(No marks)'}
              </option>
            ))}
          </select>
        </div>
      </PageHeader>

      {errorMsg && (
        <div className="mb-4 p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-xs">
          {errorMsg}
        </div>
      )}

      {/* Selected Class KPI Summary */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-5 mb-8">
        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
          <div className="flex items-center justify-between text-slate-500 mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Selected Class</span>
            <Users className="w-4 h-4 text-emerald-600" />
          </div>
          <div className="text-2xl font-bold text-slate-900">{selected?.display_name || '—'}</div>
          <div className="text-xs text-slate-500 mt-1">{selected?.enrolled_count ?? 0} active students</div>
        </div>

        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
          <div className="flex items-center justify-between text-slate-500 mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Class Average</span>
            <TrendingUp className="w-4 h-4 text-emerald-600" />
          </div>
          <div className="text-2xl font-bold text-emerald-700">
            {selected?.avg_pct !== null && selected?.avg_pct !== undefined ? `${selected.avg_pct}%` : '—'}
          </div>
          <div className="text-xs text-slate-500 mt-1">{selected?.marks_count ?? 0} graded entries</div>
        </div>

        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
          <div className="flex items-center justify-between text-slate-500 mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Pass Rate (&ge; 50%)</span>
            <CheckCircle2 className="w-4 h-4 text-emerald-600" />
          </div>
          <div className="text-2xl font-bold text-slate-900">
            {selected?.pass_rate_pct !== null && selected?.pass_rate_pct !== undefined ? `${selected.pass_rate_pct}%` : '—'}
          </div>
          <div className="text-xs text-emerald-700 font-semibold mt-1">
            {selected?.pass_count ?? 0} passed / {selected?.below_half_count ?? 0} below half
          </div>
        </div>

        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
          <div className="flex items-center justify-between text-slate-500 mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Subjects Taught</span>
            <BookOpen className="w-4 h-4 text-blue-600" />
          </div>
          <div className="text-2xl font-bold text-slate-900">{subjects.length}</div>
          <div className="text-xs text-slate-500 mt-1">{assessedSubjects.length} with recorded marks</div>
        </div>
      </div>

      {/* Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
        {/* Subject Performance Bar Chart for Selected Class */}
        <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-xs">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="font-bold text-slate-900 text-base flex items-center gap-2">
                <BarChart3 className="w-5 h-5 text-emerald-700" />
                <span>Subject Performance — {selected?.display_name || 'Class'}</span>
              </h2>
              <p className="text-xs text-slate-500">Average score (%) per subject taught in this class</p>
            </div>
          </div>

          {loading ? (
            <div className="py-10 text-center text-xs text-slate-400">Loading subject charts...</div>
          ) : subjects.length === 0 ? (
            <div className="py-10 text-center text-xs text-slate-400">No subjects assigned to this class yet.</div>
          ) : (
            <div className="space-y-3 max-h-[420px] overflow-y-auto pr-1">
              {subjects.map((s) => {
                const pct = s.avg_pct ?? 0;
                const barColor =
                  s.avg_pct === null
                    ? 'bg-slate-200'
                    : pct >= 70
                    ? 'bg-emerald-600'
                    : pct >= 50
                    ? 'bg-amber-500'
                    : 'bg-rose-600';
                return (
                  <div key={s.subject_id} className="space-y-1">
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-semibold text-slate-800 truncate max-w-[65%]" title={s.subject_name}>
                        {s.subject_name}
                      </span>
                      <span className="font-bold text-slate-700">
                        {s.avg_pct !== null ? `${s.avg_pct}%` : 'No marks'}
                        {s.pass_rate_pct !== null && (
                          <span className="ml-2 text-[11px] font-normal text-slate-500">
                            (Pass: {s.pass_rate_pct}%)
                          </span>
                        )}
                      </span>
                    </div>
                    <div className="w-full h-3 rounded-full bg-slate-100 overflow-hidden">
                      <div
                        className={`h-full rounded-full transition-all duration-300 ${barColor}`}
                        style={{ width: `${Math.min(100, Math.max(pct, s.avg_pct !== null ? 4 : 0))}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* All Classes Comparison Chart */}
        <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-xs">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="font-bold text-slate-900 text-base flex items-center gap-2">
                <TrendingUp className="w-5 h-5 text-blue-600" />
                <span>All Classes Performance Comparison</span>
              </h2>
              <p className="text-xs text-slate-500">Click any class bar to inspect its subjects</p>
            </div>
          </div>

          {loading ? (
            <div className="py-10 text-center text-xs text-slate-400">Loading class comparison...</div>
          ) : (
            <div className="space-y-3 max-h-[420px] overflow-y-auto pr-1">
              {classes.map((c) => {
                const pct = c.avg_pct ?? 0;
                const isSel = c.id === selected?.id;
                const barColor =
                  c.avg_pct === null
                    ? 'bg-slate-200'
                    : pct >= 70
                    ? 'bg-emerald-600'
                    : pct >= 50
                    ? 'bg-amber-500'
                    : 'bg-rose-600';
                return (
                  <button
                    key={c.id}
                    type="button"
                    onClick={() => handleClassChange(c.id)}
                    className={`w-full text-left p-2 rounded-lg transition-colors ${
                      isSel ? 'bg-emerald-50 border border-emerald-200' : 'hover:bg-slate-50'
                    }`}
                  >
                    <div className="flex items-center justify-between text-xs mb-1">
                      <span className="font-bold text-slate-800">{c.display_name}</span>
                      <span className="font-semibold text-slate-700">
                        {c.avg_pct !== null ? `${c.avg_pct}%` : '—'}
                        {c.marks_count > 0 && (
                          <span className="ml-2 text-[11px] font-normal text-slate-500">
                            ({c.pass_count} &ge;50% / {c.below_half_count} &lt;50%)
                          </span>
                        )}
                      </span>
                    </div>
                    <div className="w-full h-2.5 rounded-full bg-slate-100 overflow-hidden">
                      <div
                        className={`h-full rounded-full transition-all duration-300 ${barColor}`}
                        style={{ width: `${Math.min(100, Math.max(pct, c.avg_pct !== null ? 4 : 0))}%` }}
                      />
                    </div>
                  </button>
                );
              })}
            </div>
          )}
        </div>
      </div>

      {/* Detailed Subject Breakdown Table */}
      <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-xs">
        <div className="flex items-center justify-between mb-4">
          <h2 className="font-bold text-slate-900 text-base">
            Subject-by-Subject Breakdown — {selected?.display_name || 'Class'}
          </h2>
          <span className="text-xs text-slate-500">{subjects.length} subjects</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase font-semibold">
                <th className="py-2.5 px-3">Subject</th>
                <th className="py-2.5 px-3">Teacher</th>
                <th className="py-2.5 px-3 text-center">Assessments</th>
                <th className="py-2.5 px-3 text-center">Graded Marks</th>
                <th className="py-2.5 px-3 text-center">Min %</th>
                <th className="py-2.5 px-3 text-center">Avg %</th>
                <th className="py-2.5 px-3 text-center">Max %</th>
                <th className="py-2.5 px-3 text-center">Pass (&ge;50%)</th>
                <th className="py-2.5 px-3 text-center">Below Half (&lt;50%)</th>
                <th className="py-2.5 px-3 text-center">Pass Rate</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {subjects.map((s) => (
                <tr key={s.subject_id} className="hover:bg-slate-50">
                  <td className="py-2.5 px-3 font-semibold text-slate-800">{s.subject_name}</td>
                  <td className="py-2.5 px-3 text-slate-600">{s.teacher_name}</td>
                  <td className="py-2.5 px-3 text-center text-slate-700">{s.assessments_count}</td>
                  <td className="py-2.5 px-3 text-center text-slate-700">{s.marks_count}</td>
                  <td className="py-2.5 px-3 text-center text-slate-600">
                    {s.min_pct !== null ? `${s.min_pct}%` : '—'}
                  </td>
                  <td className="py-2.5 px-3 text-center font-bold text-slate-900">
                    {s.avg_pct !== null ? `${s.avg_pct}%` : '—'}
                  </td>
                  <td className="py-2.5 px-3 text-center text-slate-600">
                    {s.max_pct !== null ? `${s.max_pct}%` : '—'}
                  </td>
                  <td className="py-2.5 px-3 text-center">
                    <span className="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 font-semibold">
                      {s.pass_count}
                    </span>
                  </td>
                  <td className="py-2.5 px-3 text-center">
                    {s.below_half_count > 0 ? (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-rose-100 text-rose-800 font-semibold">
                        <AlertTriangle className="w-3 h-3" />
                        {s.below_half_count}
                      </span>
                    ) : (
                      <span className="text-slate-400">0</span>
                    )}
                  </td>
                  <td className="py-2.5 px-3 text-center font-bold">
                    {s.pass_rate_pct !== null ? `${s.pass_rate_pct}%` : '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
