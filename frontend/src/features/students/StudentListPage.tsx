import React, { useState } from 'react';
import { PageHeader } from '@/components/common/PageHeader';
import { RosterImportModal } from './RosterImportModal';
import {
  Users,
  UserPlus,
  Upload,
  Search,
  Filter,
  CheckCircle2,
  GraduationCap,
} from 'lucide-react';

interface StudentRow {
  roll: number;
  admissionNo: string;
  name: string;
  gender: 'M' | 'F';
  status: 'ACTIVE' | 'TRANSFERRED' | 'WITHDRAWN';
}

export const StudentListPage: React.FC = () => {
  const [selectedClass, setSelectedClass] = useState('1 MSE A');
  const [searchTerm, setSearchTerm] = useState('');
  const [isImportModalOpen, setIsImportModalOpen] = useState(false);

  // Sample enrolled students for 1 MSE A
  const [students, setStudents] = useState<StudentRow[]>([
    { roll: 1, admissionNo: 'TTC/2026/001', name: 'UWASE Alice', gender: 'F', status: 'ACTIVE' },
    { roll: 2, admissionNo: 'TTC/2026/002', name: 'MUGISHA Jean de Dieu', gender: 'M', status: 'ACTIVE' },
    { roll: 3, admissionNo: 'TTC/2026/003', name: 'HABIMANA Eric', gender: 'M', status: 'ACTIVE' },
    { roll: 4, admissionNo: 'TTC/2026/004', name: 'INGABIRE Marie Claire', gender: 'F', status: 'ACTIVE' },
    { roll: 5, admissionNo: 'TTC/2026/005', name: 'KWIZERA Patrick', gender: 'M', status: 'ACTIVE' },
    { roll: 6, admissionNo: 'TTC/2026/006', name: 'MANZI Kevin', gender: 'M', status: 'ACTIVE' },
    { roll: 7, admissionNo: 'TTC/2026/007', name: 'MUKESHIMANA Diane', gender: 'F', status: 'ACTIVE' },
    { roll: 8, admissionNo: 'TTC/2026/008', name: 'MUTUYIMANA Chantal', gender: 'F', status: 'ACTIVE' },
    { roll: 9, admissionNo: 'TTC/2026/009', name: 'NDAYISHIMIYE Claude', gender: 'M', status: 'ACTIVE' },
    { roll: 10, admissionNo: 'TTC/2026/010', name: 'NIYOMUGABO Olivier', gender: 'M', status: 'ACTIVE' },
  ]);

  const classOptions = [
    '1 MSE A', '1 MSE B', '1 ECDLPE A', '1 SSLE A',
    '2 SME A', '2 SSE A', '2 LE A', '2 ECLPE A',
    '3 SME A', '3 SSE A', '3 LE A', '3 LE B', '3 ECLPE A',
  ];

  const filteredStudents = students.filter(
    (s) =>
      s.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      s.admissionNo.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const maleCount = students.filter((s) => s.gender === 'M').length;
  const femaleCount = students.filter((s) => s.gender === 'F').length;

  return (
    <div>
      <PageHeader
        title="Students & Class Rosters"
        description="Enrollment rosters, admission identifiers, and student profiles across all 13 class sections."
      >
        <button
          onClick={() => setIsImportModalOpen(true)}
          className="flex items-center gap-2 px-3.5 py-2 rounded-lg bg-white border border-slate-300 hover:bg-slate-50 text-slate-700 font-semibold text-xs shadow-xs transition-colors"
        >
          <Upload className="w-4 h-4 text-slate-500" />
          <span>Import Class Roster</span>
        </button>
        <button
          className="flex items-center gap-2 px-3.5 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-xs shadow-xs transition-colors"
        >
          <UserPlus className="w-4 h-4" />
          <span>Add Student</span>
        </button>
      </PageHeader>

      {/* Class Selector Bar */}
      <div className="bg-white p-4 rounded-xl shadow-xs border border-slate-200 mb-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg bg-emerald-50 border border-emerald-200 flex items-center justify-center text-emerald-800">
            <GraduationCap className="w-5 h-5" />
          </div>
          <div>
            <div className="text-xs font-semibold text-slate-500 uppercase">Selected Class Stream</div>
            <select
              value={selectedClass}
              onChange={(e) => setSelectedClass(e.target.value)}
              className="mt-0.5 font-bold text-slate-900 text-base bg-transparent border-0 focus:ring-0 p-0 cursor-pointer"
            >
              {classOptions.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* Stats Pill */}
        <div className="flex items-center gap-4 text-xs font-semibold">
          <div className="px-3 py-1.5 rounded-lg bg-slate-100 text-slate-700 flex items-center gap-1.5">
            <Users className="w-3.5 h-3.5 text-slate-500" />
            <span>Total Enrolled: {students.length}</span>
          </div>
          <div className="px-3 py-1.5 rounded-lg bg-blue-50 text-blue-700">
            Male: {maleCount}
          </div>
          <div className="px-3 py-1.5 rounded-lg bg-pink-50 text-pink-700">
            Female: {femaleCount}
          </div>
        </div>
      </div>

      {/* Filter and Search Bar */}
      <div className="bg-white rounded-xl shadow-xs border border-slate-200 overflow-hidden">
        <div className="p-4 border-b border-slate-200 flex items-center justify-between gap-4">
          <div className="relative flex-1 max-w-md">
            <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              placeholder="Search by student name or admission number..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full pl-9 pr-3 py-1.5 text-xs border border-slate-300 rounded-lg text-slate-900 focus:outline-hidden focus:ring-2 focus:ring-emerald-500"
            />
          </div>
          <div className="flex items-center gap-2">
            <button className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 text-xs font-semibold text-slate-600 hover:bg-slate-50">
              <Filter className="w-3.5 h-3.5" />
              <span>Status: Active</span>
            </button>
          </div>
        </div>

        {/* Students Table */}
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-slate-500 uppercase text-xs border-b border-slate-200 font-semibold">
              <tr>
                <th className="py-3 px-4 w-16 text-center">Roll</th>
                <th className="py-3 px-4">Admission No</th>
                <th className="py-3 px-4">Full Student Name</th>
                <th className="py-3 px-4 text-center">Gender</th>
                <th className="py-3 px-4 text-center">Enrollment Status</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filteredStudents.map((s) => (
                <tr key={s.admissionNo} className="hover:bg-slate-50/80 transition-colors">
                  <td className="py-3 px-4 text-center font-mono font-bold text-slate-600">{s.roll}</td>
                  <td className="py-3 px-4 font-mono font-semibold text-emerald-800">{s.admissionNo}</td>
                  <td className="py-3 px-4 font-medium text-slate-900">{s.name}</td>
                  <td className="py-3 px-4 text-center">
                    <span
                      className={`px-2 py-0.5 rounded-full text-xs font-bold ${
                        s.gender === 'F' ? 'bg-pink-50 text-pink-700 border border-pink-200' : 'bg-blue-50 text-blue-700 border border-blue-200'
                      }`}
                    >
                      {s.gender}
                    </span>
                  </td>
                  <td className="py-3 px-4 text-center">
                    <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
                      <CheckCircle2 className="w-3 h-3" />
                      {s.status}
                    </span>
                  </td>
                  <td className="py-3 px-4 text-right">
                    <button className="text-xs font-semibold text-emerald-700 hover:text-emerald-900 hover:underline">
                      View Profile
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Roster Import Modal */}
      <RosterImportModal
        isOpen={isImportModalOpen}
        onClose={() => setIsImportModalOpen(false)}
        classSectionName={selectedClass}
        onImportSuccess={() => {
          // Keep active roster updated
          setStudents((prev) => [...prev]);
        }}
      />
    </div>
  );
};
