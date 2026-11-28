import React, { useState } from 'react';
import { PageHeader } from '@/components/common/PageHeader';
import { useAuth } from '@/features/auth/AuthContext';
import {
  Send,
  CheckCircle2,
  Calculator,
  Sliders,
} from 'lucide-react';

interface AvailableAssessment {
  id: string;
  name: string;
  period: string;
  origin: 'TEMPLATE' | 'TEACHER_ADDED';
  maxMark: number;
  state: 'VERIFIED' | 'SUBMITTED' | 'DRAFT';
}

interface SimulatedStudent {
  roll: number;
  admissionNo: string;
  name: string;
  pr1: number;
  pr2: number;
  pr3: number;
  cat1: number;
  computedScore: number;
  percentage: number;
}

export const SelectionPage: React.FC = () => {
  const { hasRole } = useAuth();

  const [selectedClass, setSelectedClass] = useState('1 MSE A');
  const [selectedSubject, setSelectedSubject] = useState('MAT');
  const [method, setMethod] = useState<'AVERAGE' | 'BEST_N' | 'SINGLE' | 'WEIGHTED' | 'SUM'>('AVERAGE');
  const [bestN, setBestN] = useState<number>(2);
  const [contributesMax] = useState<number>(70);

  const [selectedAssessmentIds, setSelectedAssessmentIds] = useState<string[]>([
    'a1', 'a2', 'a3'
  ]);

  const [weights, setWeights] = useState<Record<string, number>>({
    a1: 30,
    a2: 35,
    a3: 35,
  });

  const [selectionState, setSelectionState] = useState<'DRAFT' | 'SUBMITTED' | 'VERIFIED'>('DRAFT');

  const availableAssessments: AvailableAssessment[] = [
    { id: 'a1', name: 'Periodic Report 1', period: 'PR1', origin: 'TEMPLATE', maxMark: 70, state: 'VERIFIED' },
    { id: 'a2', name: 'Periodic Report 2', period: 'PR2', origin: 'TEMPLATE', maxMark: 70, state: 'VERIFIED' },
    { id: 'a3', name: 'Periodic Report 3', period: 'PR3', origin: 'TEMPLATE', maxMark: 70, state: 'VERIFIED' },
    { id: 'a4', name: 'Algebra Quiz (Extra Test)', period: 'PR2', origin: 'TEACHER_ADDED', maxMark: 70, state: 'VERIFIED' },
  ];

  const students: SimulatedStudent[] = [
    { roll: 1, admissionNo: 'TTC/2026/001', name: 'UWASE Alice', pr1: 65, pr2: 62.5, pr3: 68, cat1: 64, computedScore: 65.2, percentage: 93.1 },
    { roll: 2, admissionNo: 'TTC/2026/002', name: 'MUGISHA Jean de Dieu', pr1: 54, pr2: 58, pr3: 60, cat1: 52, computedScore: 57.3, percentage: 81.9 },
    { roll: 3, admissionNo: 'TTC/2026/003', name: 'HABIMANA Eric', pr1: 48, pr2: 49.5, pr3: 52, cat1: 55, computedScore: 49.8, percentage: 71.1 },
    { roll: 4, admissionNo: 'TTC/2026/004', name: 'INGABIRE Marie Claire', pr1: 62, pr2: 67, pr3: 66, cat1: 63, computedScore: 65.0, percentage: 92.9 },
    { roll: 5, admissionNo: 'TTC/2026/005', name: 'KWIZERA Patrick', pr1: 40, pr2: 42, pr3: 45, cat1: 41, computedScore: 42.3, percentage: 60.4 },
  ];

  const toggleAssessment = (id: string) => {
    if (selectedAssessmentIds.includes(id)) {
      setSelectedAssessmentIds(selectedAssessmentIds.filter((item) => item !== id));
    } else {
      setSelectedAssessmentIds([...selectedAssessmentIds, id]);
    }
  };

  const handleWeightChange = (id: string, val: number) => {
    setWeights((prev) => ({ ...prev, [id]: val }));
  };

  const totalWeights = selectedAssessmentIds.reduce((sum, id) => sum + (weights[id] || 0), 0);
  const isWeightValid = method !== 'WEIGHTED' || totalWeights === 100;

  return (
    <div>
      <PageHeader
        title="Teacher Mark Selection & Continuous Assessment"
        description="Choose which periodic marks and extra tests contribute to the term Continuous Assessment (CA) report."
      />

      {/* Class & Subject Selector */}
      <div className="bg-white p-4 rounded-xl shadow-xs border border-slate-200 mb-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="flex items-center gap-4 flex-wrap">
          <div>
            <label className="block text-xs font-semibold text-slate-500 uppercase mb-1">Class Section</label>
            <select
              value={selectedClass}
              onChange={(e) => setSelectedClass(e.target.value)}
              className="text-sm font-semibold p-2 border border-slate-300 rounded-lg text-slate-800 bg-white"
            >
              <option value="1 MSE A">1 MSE A (Mathematics - Science)</option>
              <option value="1 MSE B">1 MSE B</option>
              <option value="2 SME A">2 SME A</option>
              <option value="3 SME A">3 SME A</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-500 uppercase mb-1">Subject</label>
            <select
              value={selectedSubject}
              onChange={(e) => setSelectedSubject(e.target.value)}
              className="text-sm font-semibold p-2 border border-slate-300 rounded-lg text-slate-800 bg-white"
            >
              <option value="MAT">MAT — Mathematics (Max /70)</option>
              <option value="PHY">PHY — Physics (Max /70)</option>
              <option value="CHE">CHE — Chemistry (Max /70)</option>
              <option value="BIO">BIO — Biology (Max /70)</option>
            </select>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <div className="text-right">
            <div className="text-xs text-slate-500 uppercase font-semibold">CA Target Max</div>
            <div className="font-mono font-bold text-emerald-800 text-lg">/{contributesMax}</div>
          </div>
          <div className="h-8 w-px bg-slate-200" />
          <div>
            <span
              className={`px-3 py-1 rounded-full text-xs font-semibold border ${
                selectionState === 'VERIFIED'
                  ? 'bg-emerald-50 text-emerald-800 border-emerald-300'
                  : selectionState === 'SUBMITTED'
                  ? 'bg-amber-50 text-amber-800 border-amber-300'
                  : 'bg-blue-50 text-blue-800 border-blue-300'
              }`}
            >
              {selectionState === 'VERIFIED' ? 'DOS Verified' : selectionState === 'SUBMITTED' ? 'Submitted (Awaiting DOS)' : 'Draft Selection'}
            </span>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
        {/* Method & Items Configurator */}
        <div className="lg:col-span-1 space-y-5">
          <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
            <div className="flex items-center gap-2 font-bold text-slate-900 text-sm mb-4">
              <Sliders className="w-4 h-4 text-emerald-700" />
              <span>Selection Rule & Method</span>
            </div>

            <div className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                  Aggregation Method
                </label>
                <select
                  value={method}
                  onChange={(e: any) => setMethod(e.target.value)}
                  className="w-full text-xs p-2 border border-slate-300 rounded-lg text-slate-800 bg-white font-medium"
                >
                  <option value="AVERAGE">AVERAGE — Mean of selected assessments</option>
                  <option value="BEST_N">BEST_N — Take highest N scores</option>
                  <option value="SINGLE">SINGLE — Take one definitive assessment</option>
                  <option value="WEIGHTED">WEIGHTED — Custom percentage weights</option>
                  <option value="SUM">SUM — Total score divided by total max</option>
                </select>
              </div>

              {method === 'BEST_N' && (
                <div>
                  <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                    Best N Count
                  </label>
                  <input
                    type="number"
                    min={1}
                    max={selectedAssessmentIds.length}
                    value={bestN}
                    onChange={(e) => setBestN(parseInt(e.target.value) || 1)}
                    className="w-full text-xs p-2 border border-slate-300 rounded-lg text-slate-800"
                  />
                  <div className="text-[11px] text-slate-500 mt-1">
                    System takes the top {bestN} percentage scores for each student.
                  </div>
                </div>
              )}

              {method === 'WEIGHTED' && (
                <div className={`p-3 rounded-lg border text-xs ${isWeightValid ? 'bg-slate-50 border-slate-200' : 'bg-red-50 border-red-200 text-red-700'}`}>
                  <div className="flex items-center justify-between font-semibold">
                    <span>Sum of Weights:</span>
                    <span className="font-mono font-bold text-sm">{totalWeights}% / 100%</span>
                  </div>
                  {!isWeightValid && (
                    <div className="text-[11px] text-red-600 mt-1">
                      Weights must sum exactly to 100% before submission.
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>

          {/* Assessment Pool Selector */}
          <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
            <div className="text-xs font-semibold uppercase text-slate-500 mb-3">
              Included Assessments ({selectedAssessmentIds.length})
            </div>
            <div className="space-y-2">
              {availableAssessments.map((a) => {
                const isSelected = selectedAssessmentIds.includes(a.id);
                return (
                  <div
                    key={a.id}
                    className={`p-3 rounded-lg border transition-all ${
                      isSelected
                        ? 'border-emerald-500 bg-emerald-50/50'
                        : 'border-slate-200 bg-white opacity-70'
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <input
                          type="checkbox"
                          checked={isSelected}
                          onChange={() => toggleAssessment(a.id)}
                          className="h-4 w-4 rounded-sm border-slate-300 text-emerald-600 focus:ring-emerald-500"
                        />
                        <div>
                          <div className="font-semibold text-xs text-slate-800">{a.name}</div>
                          <div className="text-[11px] text-slate-500">{a.period} • Max /{a.maxMark}</div>
                        </div>
                      </div>
                      <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-100 text-emerald-800">
                        {a.state}
                      </span>
                    </div>

                    {method === 'WEIGHTED' && isSelected && (
                      <div className="mt-2.5 pt-2 border-t border-emerald-200 flex items-center justify-between text-xs">
                        <span className="text-slate-600 font-medium">Weight:</span>
                        <div className="flex items-center gap-1">
                          <input
                            type="number"
                            min={0}
                            max={100}
                            value={weights[a.id] || 0}
                            onChange={(e) => handleWeightChange(a.id, parseInt(e.target.value) || 0)}
                            className="w-16 p-1 text-right text-xs font-mono font-bold border border-slate-300 rounded bg-white"
                          />
                          <span className="font-bold text-slate-500">%</span>
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        </div>

        {/* Live Calculation Simulation Preview */}
        <div className="lg:col-span-2">
          <div className="bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden">
            <div className="p-4 border-b border-slate-200 bg-slate-50 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Calculator className="w-4 h-4 text-emerald-700" />
                <h3 className="font-bold text-slate-800 text-sm">
                  Deterministic Calculation Engine Simulation
                </h3>
              </div>
              <span className="text-xs font-semibold text-emerald-800 bg-emerald-50 px-2 py-0.5 rounded border border-emerald-200">
                Formula: {method}
              </span>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm border-collapse">
                <thead className="bg-slate-50 text-slate-500 uppercase text-xs border-b border-slate-200 font-semibold">
                  <tr>
                    <th className="py-3 px-3 text-center w-12">Roll</th>
                    <th className="py-3 px-3">Admission No</th>
                    <th className="py-3 px-3">Student Name</th>
                    <th className="py-3 px-3 text-right">PR1</th>
                    <th className="py-3 px-3 text-right">PR2</th>
                    <th className="py-3 px-3 text-right">PR3</th>
                    <th className="py-3 px-3 text-right bg-emerald-50/50 text-emerald-900 font-bold">
                      CA Score (/{contributesMax})
                    </th>
                    <th className="py-3 px-3 text-right font-bold">CA %</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 font-mono text-xs text-slate-800">
                  {students.map((s) => (
                    <tr key={s.admissionNo} className="hover:bg-slate-50/70">
                      <td className="py-2.5 px-3 text-center font-bold text-slate-600">{s.roll}</td>
                      <td className="py-2.5 px-3 font-semibold text-emerald-800">{s.admissionNo}</td>
                      <td className="py-2.5 px-3 font-sans font-medium text-slate-900">{s.name}</td>
                      <td className="py-2.5 px-3 text-right text-slate-600">{s.pr1}</td>
                      <td className="py-2.5 px-3 text-right text-slate-600">{s.pr2}</td>
                      <td className="py-2.5 px-3 text-right text-slate-600">{s.pr3}</td>
                      <td className="py-2.5 px-3 text-right font-bold text-emerald-800 bg-emerald-50/40 text-sm">
                        {s.computedScore.toFixed(1)}
                      </td>
                      <td className="py-2.5 px-3 text-right font-bold text-slate-900">
                        {s.percentage.toFixed(1)}%
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Actions Bar */}
            <div className="p-4 border-t border-slate-200 bg-slate-50 flex items-center justify-between">
              <div className="text-xs text-slate-500">
                Rule 12: Per-student overrides are <span className="font-semibold text-slate-700">disabled by default</span>.
              </div>
              <div className="flex items-center gap-3">
                {selectionState === 'DRAFT' && (
                  <button
                    onClick={() => setSelectionState('SUBMITTED')}
                    disabled={!isWeightValid || selectedAssessmentIds.length === 0}
                    className="flex items-center gap-2 px-4 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-xs shadow-xs transition-colors disabled:opacity-50"
                  >
                    <Send className="w-3.5 h-3.5" />
                    <span>Submit Selection to DOS</span>
                  </button>
                )}
                {selectionState === 'SUBMITTED' && (hasRole('DEAN_STUDIES') || hasRole('ADMIN')) && (
                  <button
                    onClick={() => setSelectionState('VERIFIED')}
                    className="flex items-center gap-2 px-4 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-xs shadow-xs transition-colors"
                  >
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    <span>Verify Selection</span>
                  </button>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
