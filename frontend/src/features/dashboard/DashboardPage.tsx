import React from 'react';
import { PageHeader } from '@/components/common/PageHeader';
import { useAuth } from '@/features/auth/AuthContext';
import {
  GraduationCap,
  Calendar,
  Clock,
  ArrowRight,
  ShieldCheck,
  Cpu,
} from 'lucide-react';
import { Link } from 'react-router-dom';

export const DashboardPage: React.FC = () => {
  const { user } = useAuth();

  return (
    <div>
      <PageHeader
        title={`Welcome, ${user?.full_name || 'Academic Staff'}`}
        description="TTC SAVE Academic Marks Management & Reporting System • Academic Year 2026/2027"
      />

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
            <span className="text-xs font-semibold uppercase tracking-wider">Class Sections</span>
            <GraduationCap className="w-4 h-4 text-emerald-600" />
          </div>
          <div className="text-2xl font-bold text-slate-900">13 Classes</div>
          <div className="text-xs text-slate-500 mt-1">Years 1–3 across 7 programs</div>
        </div>

        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
          <div className="flex items-center justify-between text-slate-500 mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Assessment Phase</span>
            <Clock className="w-4 h-4 text-blue-600" />
          </div>
          <div className="text-2xl font-bold text-slate-900">PR 1–3</div>
          <div className="text-xs text-slate-500 mt-1">Continuous Assessment Cycle</div>
        </div>

        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
          <div className="flex items-center justify-between text-slate-500 mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Calculations</span>
            <Cpu className="w-4 h-4 text-purple-600" />
          </div>
          <div className="text-2xl font-bold text-emerald-700">Deterministic</div>
          <div className="text-xs text-slate-500 mt-1">Pure Decimal Engine v0.1.0</div>
        </div>
      </div>

      {/* Action Panels */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-xs">
          <h2 className="font-bold text-slate-900 text-base mb-2">Academic Workflow Summary</h2>
          <p className="text-xs text-slate-500 mb-4">
            Continuous assessment marks pass through multi-stage quality gates before final report cards are generated.
          </p>
          <div className="space-y-3">
            <div className="p-3 rounded-lg border border-slate-200 bg-slate-50 flex items-center justify-between">
              <div>
                <div className="font-semibold text-sm text-slate-800">1. Continuous Assessment</div>
                <div className="text-xs text-slate-500">Periodic Reports 1, 2, 3 + Optional Extra Tests</div>
              </div>
              <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-800">
                In Progress
              </span>
            </div>
            <div className="p-3 rounded-lg border border-slate-200 bg-slate-50 flex items-center justify-between">
              <div>
                <div className="font-semibold text-sm text-slate-800">2. Teacher Selection</div>
                <div className="text-xs text-slate-500">Teacher selects marks to submit for final report</div>
              </div>
              <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-slate-200 text-slate-700">
                Pending
              </span>
            </div>
            <div className="p-3 rounded-lg border border-slate-200 bg-slate-50 flex items-center justify-between">
              <div>
                <div className="font-semibold text-sm text-slate-800">3. Verification & Approval</div>
                <div className="text-xs text-slate-500">DOS verification followed by Principal approval</div>
              </div>
              <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-slate-200 text-slate-700">
                Pending
              </span>
            </div>
          </div>
        </div>

        <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-xs">
          <h2 className="font-bold text-slate-900 text-base mb-2">Quick Navigation</h2>
          <p className="text-xs text-slate-500 mb-4">Access key modules according to your assigned permissions.</p>
          <div className="grid grid-cols-2 gap-3">
            <Link
              to="/academic"
              className="p-3.5 rounded-lg border border-slate-200 hover:border-emerald-300 hover:bg-emerald-50/40 transition-all flex items-center justify-between group"
            >
              <div>
                <div className="font-semibold text-sm text-slate-800 group-hover:text-emerald-800">
                  Academic Structure
                </div>
                <div className="text-xs text-slate-400">Classes & Programs</div>
              </div>
              <ArrowRight className="w-4 h-4 text-slate-400 group-hover:text-emerald-600" />
            </Link>

            <Link
              to="/templates"
              className="p-3.5 rounded-lg border border-slate-200 hover:border-emerald-300 hover:bg-emerald-50/40 transition-all flex items-center justify-between group"
            >
              <div>
                <div className="font-semibold text-sm text-slate-800 group-hover:text-emerald-800">
                  Assessment Templates
                </div>
                <div className="text-xs text-slate-400">11 Class Templates</div>
              </div>
              <ArrowRight className="w-4 h-4 text-slate-400 group-hover:text-emerald-600" />
            </Link>

            <Link
              to="/settings"
              className="p-3.5 rounded-lg border border-slate-200 hover:border-emerald-300 hover:bg-emerald-50/40 transition-all flex items-center justify-between group"
            >
              <div>
                <div className="font-semibold text-sm text-slate-800 group-hover:text-emerald-800">
                  System Settings
                </div>
                <div className="text-xs text-slate-400">Policies & Switches</div>
              </div>
              <ArrowRight className="w-4 h-4 text-slate-400 group-hover:text-emerald-600" />
            </Link>

            <div className="p-3.5 rounded-lg border border-slate-100 bg-slate-50/50 flex items-center justify-between">
              <div>
                <div className="font-semibold text-sm text-slate-500">Security Status</div>
                <div className="text-xs text-emerald-600 font-semibold flex items-center gap-1 mt-0.5">
                  <ShieldCheck className="w-3.5 h-3.5" />
                  Argon2id + RBAC
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
