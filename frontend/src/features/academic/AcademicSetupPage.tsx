import React, { useState } from 'react';
import { PageHeader } from '@/components/common/PageHeader';
import { Calendar, Layers, BookOpen, GraduationCap } from 'lucide-react';

export const AcademicSetupPage: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'classes' | 'combinations' | 'subjects' | 'terms'>('classes');

  const classes = [
    { code: '1 MSE A', level: 'Year 1', combination: 'MSE', stream: 'A', students: 46 },
    { code: '1 MSE B', level: 'Year 1', combination: 'MSE', stream: 'B', students: 44 },
    { code: '1 ECDLPE A', level: 'Year 1', combination: 'ECDLPE', stream: 'A', students: 38 },
    { code: '1 SSLE A', level: 'Year 1', combination: 'SSLE', stream: 'A', students: 41 },
    { code: '2 SME A', level: 'Year 2', combination: 'SME', stream: 'A', students: 42 },
    { code: '2 SSE A', level: 'Year 2', combination: 'SSE', stream: 'A', students: 39 },
    { code: '2 LE A', level: 'Year 2', combination: 'LE', stream: 'A', students: 45 },
    { code: '2 ECLPE A', level: 'Year 2', combination: 'ECLPE', stream: 'A', students: 40 },
    { code: '3 SME A', level: 'Year 3', combination: 'SME', stream: 'A', students: 43 },
    { code: '3 SSE A', level: 'Year 3', combination: 'SSE', stream: 'A', students: 37 },
    { code: '3 LE A', level: 'Year 3', combination: 'LE', stream: 'A', students: 44 },
    { code: '3 LE B', level: 'Year 3', combination: 'LE', stream: 'B', students: 42 },
    { code: '3 ECLPE A', level: 'Year 3', combination: 'ECLPE', stream: 'A', students: 39 },
  ];

  const combinations = [
    { code: 'MSE', name: 'Mathematics - Science - Education', levels: 'Year 1' },
    { code: 'ECDLPE', name: 'Early Childhood Development & Lower Primary Education', levels: 'Year 1' },
    { code: 'SSLE', name: 'Social Studies & Languages Education', levels: 'Year 1' },
    { code: 'SME', name: 'Science & Mathematics Education', levels: 'Years 2–3' },
    { code: 'SSE', name: 'Social Studies Education', levels: 'Years 2–3' },
    { code: 'LE', name: 'Languages Education', levels: 'Years 2–3' },
    { code: 'ECLPE', name: 'Early Childhood & Lower Primary Education', levels: 'Years 2–3' },
  ];

  const subjects = [
    { code: 'MAT', name: 'Mathematics', category: 'CORE' },
    { code: 'PHY', name: 'Physics', category: 'CORE' },
    { code: 'CHE', name: 'Chemistry', category: 'CORE' },
    { code: 'BIO', name: 'Biology', category: 'CORE' },
    { code: 'ENG', name: 'English', category: 'CORE' },
    { code: 'KIN', name: 'Kinyarwanda', category: 'CORE' },
    { code: 'FRE', name: 'French', category: 'CORE' },
    { code: 'ICT', name: 'Information & Communication Tech', category: 'SUBSIDIARY' },
    { code: 'ENT', name: 'Entrepreneurship', category: 'SUBSIDIARY' },
    { code: 'GS', name: 'General Studies & Communication', category: 'SUBSIDIARY' },
    { code: 'FOE', name: 'Foundations of Education', category: 'CORE' },
    { code: 'ECE', name: 'Early Childhood Education', category: 'CORE' },
    { code: 'TMP', name: 'Teaching Methods & Practice', category: 'PRACTICE' },
    { code: 'SMT', name: 'Special Methodology Training', category: 'PRACTICE' },
    { code: 'SET', name: 'Science & Elementary Tech', category: 'CORE' },
  ];

  return (
    <div>
      <PageHeader
        title="Academic Structure"
        description="Configuration of Academic Years, Combinations, Class Streams, and Subjects."
      />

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
          <span>Subjects Catalogue</span>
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
          <span>Years & Terms</span>
        </button>
      </div>

      {/* Tab Content */}
      {activeTab === 'classes' && (
        <div className="bg-white rounded-xl shadow-xs border border-slate-200 overflow-hidden">
          <div className="p-4 border-b border-slate-200 bg-slate-50 flex items-center justify-between">
            <h3 className="font-bold text-slate-800 text-sm">Active Class Streams (13 Sections)</h3>
            <span className="text-xs text-slate-500">Academic Year 2026/2027</span>
          </div>
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-slate-500 uppercase text-xs border-b border-slate-200">
              <tr>
                <th className="py-3 px-4">Class</th>
                <th className="py-3 px-4">Level</th>
                <th className="py-3 px-4">Combination</th>
                <th className="py-3 px-4">Stream</th>
                <th className="py-3 px-4 text-center">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {classes.map((c) => (
                <tr key={c.code} className="hover:bg-slate-50">
                  <td className="py-3 px-4 font-semibold text-slate-900">{c.code}</td>
                  <td className="py-3 px-4 text-slate-600">{c.level}</td>
                  <td className="py-3 px-4 font-mono text-emerald-800 font-semibold">{c.combination}</td>
                  <td className="py-3 px-4 text-slate-600">{c.stream}</td>
                  <td className="py-3 px-4 text-center">
                    <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
                      Active
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {activeTab === 'combinations' && (
        <div className="bg-white rounded-xl shadow-xs border border-slate-200 overflow-hidden">
          <div className="p-4 border-b border-slate-200 bg-slate-50">
            <h3 className="font-bold text-slate-800 text-sm">Recognized Combinations (7 Programs)</h3>
          </div>
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-slate-500 uppercase text-xs border-b border-slate-200">
              <tr>
                <th className="py-3 px-4">Code</th>
                <th className="py-3 px-4">Program Name</th>
                <th className="py-3 px-4">Levels Offered</th>
                <th className="py-3 px-4 text-center">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {combinations.map((comb) => (
                <tr key={comb.code} className="hover:bg-slate-50">
                  <td className="py-3 px-4 font-mono font-bold text-emerald-800">{comb.code}</td>
                  <td className="py-3 px-4 font-medium text-slate-800">{comb.name}</td>
                  <td className="py-3 px-4 text-slate-600">{comb.levels}</td>
                  <td className="py-3 px-4 text-center">
                    <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
                      Active
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {activeTab === 'subjects' && (
        <div className="bg-white rounded-xl shadow-xs border border-slate-200 overflow-hidden">
          <div className="p-4 border-b border-slate-200 bg-slate-50">
            <h3 className="font-bold text-slate-800 text-sm">Standard Subject Catalogue</h3>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 p-4">
            {subjects.map((s) => (
              <div key={s.code} className="p-3 rounded-lg border border-slate-200 bg-slate-50/50 flex items-center justify-between">
                <div>
                  <div className="font-mono font-bold text-slate-900">{s.code}</div>
                  <div className="text-xs text-slate-500">{s.name}</div>
                </div>
                <span className="text-xs px-2 py-0.5 rounded-full font-semibold bg-slate-200 text-slate-700">
                  {s.category}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {activeTab === 'terms' && (
        <div className="bg-white rounded-xl shadow-xs border border-slate-200 p-6 space-y-4">
          <div className="p-4 rounded-lg bg-emerald-50 border border-emerald-200 flex items-center justify-between">
            <div>
              <div className="font-bold text-emerald-900">Academic Year 2026/2027 (Active)</div>
              <div className="text-xs text-emerald-700 mt-0.5">Term 1: Oct 2026 – Jan 2027</div>
            </div>
            <span className="px-2.5 py-1 rounded-full text-xs font-bold bg-emerald-700 text-white">Current</span>
          </div>

          <div className="border border-slate-200 rounded-lg p-4">
            <h4 className="font-semibold text-slate-800 text-sm mb-3">Assessment Periods in Term 1</h4>
            <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
              <div className="p-3 rounded-md border border-slate-200 bg-slate-50">
                <div className="text-xs font-bold text-emerald-700 uppercase">PR1</div>
                <div className="font-semibold text-slate-800 text-sm">Periodic Report 1</div>
                <div className="text-xs text-slate-400 mt-1">Continuous Assessment</div>
              </div>
              <div className="p-3 rounded-md border border-slate-200 bg-slate-50">
                <div className="text-xs font-bold text-emerald-700 uppercase">PR2</div>
                <div className="font-semibold text-slate-800 text-sm">Periodic Report 2</div>
                <div className="text-xs text-slate-400 mt-1">Continuous Assessment</div>
              </div>
              <div className="p-3 rounded-md border border-slate-200 bg-slate-50">
                <div className="text-xs font-bold text-emerald-700 uppercase">PR3</div>
                <div className="font-semibold text-slate-800 text-sm">Periodic Report 3</div>
                <div className="text-xs text-slate-400 mt-1">Continuous Assessment</div>
              </div>
              <div className="p-3 rounded-md border border-slate-200 bg-slate-50">
                <div className="text-xs font-bold text-indigo-700 uppercase">EXAM</div>
                <div className="font-semibold text-slate-800 text-sm">End-of-Term Exam</div>
                <div className="text-xs text-slate-400 mt-1">Summative Assessment</div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
