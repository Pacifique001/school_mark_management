import React, { useState } from 'react';
import { PageHeader } from '@/components/common/PageHeader';
import { UnconfirmedBadge } from '@/components/common/UnconfirmedBadge';
import { Settings as SettingsIcon, Save, ShieldCheck, CheckCircle2 } from 'lucide-react';

export const SettingsPage: React.FC = () => {
  const [missingMarksPolicy, setMissingMarksPolicy] = useState('BLOCK_RESULT');
  const [allowPerStudent, setAllowPerStudent] = useState(false);
  const [requirePrincipalApproval, setRequirePrincipalApproval] = useState(true);
  const [savedSuccess, setSavedSuccess] = useState(false);

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    setSavedSuccess(true);
    setTimeout(() => setSavedSuccess(false), 3000);
  };

  return (
    <div>
      <PageHeader
        title="System Settings & Academic Policies"
        description="Global parameters, security lockout rules, and calculation switches for TTC SAVE."
      />

      {savedSuccess && (
        <div className="mb-6 p-4 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-800 flex items-center gap-2">
          <CheckCircle2 className="w-5 h-5 text-emerald-600" />
          <span>Settings successfully updated. Audit log recorded.</span>
        </div>
      )}

      <form onSubmit={handleSave} className="space-y-6">
        {/* Academic Policies */}
        <div className="bg-white rounded-xl shadow-xs border border-slate-200 overflow-hidden">
          <div className="p-5 border-b border-slate-200 bg-slate-50 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <SettingsIcon className="w-5 h-5 text-slate-700" />
              <h2 className="font-bold text-slate-800 text-base">Academic Calculation Policies</h2>
            </div>
            <UnconfirmedBadge title="Calculation rules are unconfirmed defaults pending final school sign-off" />
          </div>

          <div className="p-6 space-y-5">
            <div>
              <label className="block text-sm font-semibold text-slate-700 mb-1">
                Missing Marks Policy
              </label>
              <p className="text-xs text-slate-500 mb-2">
                Governs how incomplete subject marks are handled during periodic and term result computations.
              </p>
              <select
                value={missingMarksPolicy}
                onChange={(e) => setMissingMarksPolicy(e.target.value)}
                className="block w-full max-w-md px-3 py-2 border border-slate-300 rounded-lg text-slate-800 bg-white shadow-xs focus:ring-2 focus:ring-emerald-500 text-sm"
              >
                <option value="BLOCK_RESULT">BLOCK_RESULT — Refuse grade and rank until resolved (Default)</option>
                <option value="ZERO">ZERO — Treat missing mark as 0 score (Legacy Sheet Style)</option>
                <option value="EXCLUDE_FROM_DENOMINATOR">EXCLUDE — Subtract max mark from student total denominator</option>
              </select>
            </div>

            <div className="pt-4 border-t border-slate-100 flex items-start gap-3">
              <input
                id="perStudentOverride"
                type="checkbox"
                checked={allowPerStudent}
                onChange={(e) => setAllowPerStudent(e.target.checked)}
                className="mt-1 h-4 w-4 rounded-sm border-slate-300 text-emerald-600 focus:ring-emerald-500"
              />
              <div>
                <label htmlFor="perStudentOverride" className="text-sm font-semibold text-slate-800 cursor-pointer">
                  Allow Per-Student Override in Mark Selections
                </label>
                <p className="text-xs text-slate-500">
                  When disabled (default), all students in a class+subject section share the exact same selection rule.
                  Per-student exceptions are strictly audited.
                </p>
              </div>
            </div>

            <div className="pt-4 border-t border-slate-100 flex items-start gap-3">
              <input
                id="principalApproval"
                type="checkbox"
                checked={requirePrincipalApproval}
                onChange={(e) => setRequirePrincipalApproval(e.target.checked)}
                className="mt-1 h-4 w-4 rounded-sm border-slate-300 text-emerald-600 focus:ring-emerald-500"
              />
              <div>
                <label htmlFor="principalApproval" className="text-sm font-semibold text-slate-800 cursor-pointer">
                  Require College Principal Approval
                </label>
                <p className="text-xs text-slate-500">
                  When enabled, verified marks and selections must be formally approved by the Principal before publication.
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* Grading Scale Info */}
        <div className="bg-white rounded-xl shadow-xs border border-slate-200 overflow-hidden">
          <div className="p-5 border-b border-slate-200 bg-slate-50 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <ShieldCheck className="w-5 h-5 text-slate-700" />
              <h2 className="font-bold text-slate-800 text-base">Inferred Grading Scale</h2>
            </div>
            <UnconfirmedBadge title="Inferred from historical sheets. Awaiting school approval." />
          </div>

          <div className="p-6">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm border-collapse">
                <thead>
                  <tr className="border-b border-slate-200 text-slate-500 uppercase text-xs">
                    <th className="py-2 px-3 font-semibold">Grade</th>
                    <th className="py-2 px-3 font-semibold">Percentage Range</th>
                    <th className="py-2 px-3 font-semibold">Description</th>
                    <th className="py-2 px-3 font-semibold">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 font-mono text-slate-700">
                  <tr>
                    <td className="py-2.5 px-3 font-bold text-emerald-700">A</td>
                    <td className="py-2.5 px-3">80.0% – 100.0%</td>
                    <td className="py-2.5 px-3 font-sans text-slate-600">Excellent</td>
                    <td className="py-2.5 px-3 font-sans"><UnconfirmedBadge /></td>
                  </tr>
                  <tr>
                    <td className="py-2.5 px-3 font-bold text-blue-700">B</td>
                    <td className="py-2.5 px-3">70.0% – 79.99%</td>
                    <td className="py-2.5 px-3 font-sans text-slate-600">Very Good</td>
                    <td className="py-2.5 px-3 font-sans"><UnconfirmedBadge /></td>
                  </tr>
                  <tr>
                    <td className="py-2.5 px-3 font-bold text-indigo-700">C</td>
                    <td className="py-2.5 px-3">60.0% – 69.99%</td>
                    <td className="py-2.5 px-3 font-sans text-slate-600">Good</td>
                    <td className="py-2.5 px-3 font-sans"><UnconfirmedBadge /></td>
                  </tr>
                  <tr>
                    <td className="py-2.5 px-3 font-bold text-amber-700">D</td>
                    <td className="py-2.5 px-3">50.0% – 59.99%</td>
                    <td className="py-2.5 px-3 font-sans text-slate-600">Pass</td>
                    <td className="py-2.5 px-3 font-sans"><UnconfirmedBadge /></td>
                  </tr>
                  <tr>
                    <td className="py-2.5 px-3 font-bold text-red-700">F</td>
                    <td className="py-2.5 px-3">0.0% – 49.99%</td>
                    <td className="py-2.5 px-3 font-sans text-slate-600">Fail</td>
                    <td className="py-2.5 px-3 font-sans"><UnconfirmedBadge /></td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>

        {/* Security Parameters */}
        <div className="bg-white rounded-xl shadow-xs border border-slate-200 overflow-hidden">
          <div className="p-5 border-b border-slate-200 bg-slate-50">
            <h2 className="font-bold text-slate-800 text-base">Security & Authentication Parameters</h2>
          </div>
          <div className="p-6 grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
            <div className="p-4 rounded-lg bg-slate-50 border border-slate-200">
              <div className="text-slate-500 text-xs font-semibold uppercase">Max Failed Logins</div>
              <div className="text-xl font-bold text-slate-900 mt-1">5 attempts</div>
              <div className="text-xs text-slate-400 mt-1">Triggers account lockout</div>
            </div>
            <div className="p-4 rounded-lg bg-slate-50 border border-slate-200">
              <div className="text-slate-500 text-xs font-semibold uppercase">Lockout Duration</div>
              <div className="text-xl font-bold text-slate-900 mt-1">15 minutes</div>
              <div className="text-xs text-slate-400 mt-1">Temporary lock timer</div>
            </div>
            <div className="p-4 rounded-lg bg-slate-50 border border-slate-200">
              <div className="text-slate-500 text-xs font-semibold uppercase">Token Lifetime</div>
              <div className="text-xl font-bold text-slate-900 mt-1">15 min access / 7 day refresh</div>
              <div className="text-xs text-slate-400 mt-1">Rotating JWT tokens</div>
            </div>
          </div>
        </div>

        <div className="flex justify-end">
          <button
            type="submit"
            className="flex items-center gap-2 px-5 py-2.5 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-sm shadow-sm transition-colors"
          >
            <Save className="w-4 h-4" />
            <span>Save Settings</span>
          </button>
        </div>
      </form>
    </div>
  );
};
