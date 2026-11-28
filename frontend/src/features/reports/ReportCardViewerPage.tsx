import React from 'react';
import { PageHeader } from '@/components/common/PageHeader';
import { Printer } from 'lucide-react';

export const ReportCardViewerPage: React.FC = () => {
  const handlePrint = () => {
    window.print();
  };

  const studentReport = {
    schoolName: "TEACHER TRAINING COLLEGE SAVE (TTC SAVE)",
    schoolCode: "221311",
    district: "Gisagara District - Southern Province",
    academicYear: "2026/2027",
    term: "Term 1 (Oct - Jan)",
    studentName: "UWASE Alice",
    admissionNumber: "TTC/2026/001",
    className: "1 MSE A (Mathematics - Science - Education)",
    rollNumber: 1,
    rank: 1,
    totalStudents: 46,
    totalObtained: 444.9,
    totalPossible: 490,
    overallPercentage: 90.8,
    overallGrade: "A (Distinction)",
    conductRemark: "Exemplary conduct, polite, respectful, and demonstrates outstanding leadership among peers.",
    principalRemark: "Exceptional academic performance and deep dedication. Promoted with distinction.",
    issueDate: "28 November 2026",
    subjects: [
      { code: "MAT", name: "Mathematics", ca: "65.2 / 70", exam: "68.0 / 70", total: "95.1 / 100", pct: "95.1%", grade: "A", teacher: "M. Nshimiyimana" },
      { code: "PHY", name: "Physics", ca: "61.0 / 70", exam: "63.0 / 70", total: "88.6 / 100", pct: "88.6%", grade: "A", teacher: "P. Habineza" },
      { code: "CHE", name: "Chemistry", ca: "59.5 / 70", exam: "60.0 / 70", total: "85.4 / 100", pct: "85.4%", grade: "A", teacher: "E. Mukamana" },
      { code: "BIO", name: "Biology (Scale /30)", ca: "62.0 / 70", exam: "64.0 / 70", total: "90.0 / 100", pct: "90.0%", grade: "A", teacher: "J. Uwimana" },
      { code: "FOE", name: "Foundations of Education", ca: "45.0 / 50", exam: "46.0 / 50", total: "91.0 / 100", pct: "91.0%", grade: "A", teacher: "A. Kayitesi" },
      { code: "ENG", name: "English Language", ca: "17.5 / 20", exam: "18.0 / 20", total: "88.8 / 100", pct: "88.8%", grade: "A", teacher: "F. Bizimana" },
      { code: "KIN", name: "Kinyarwanda", ca: "18.0 / 20", exam: "19.0 / 20", total: "92.5 / 100", pct: "92.5%", grade: "A", teacher: "C. Mugabo" },
      { code: "FRE", name: "French Language", ca: "16.5 / 20", exam: "17.0 / 20", total: "83.8 / 100", pct: "83.8%", grade: "A", teacher: "D. Gasana" },
      { code: "ICT", name: "Information & Comm Tech", ca: "18.5 / 20", exam: "19.0 / 20", total: "93.8 / 100", pct: "93.8%", grade: "A", teacher: "E. Rutayisire" },
      { code: "ENT", name: "Entrepreneurship", ca: "9.0 / 10", exam: "9.5 / 10", total: "92.5 / 100", pct: "92.5%", grade: "A", teacher: "V. Hakizimana" },
      { code: "TMP Set", name: "Teaching Methods (Set)", ca: "18.0 / 20", exam: "18.5 / 20", total: "91.3 / 100", pct: "91.3%", grade: "A", teacher: "M. Nshimiyimana" },
    ],
  };

  return (
    <div>
      <div className="print:hidden">
        <PageHeader
          title="Official Academic Report Card"
          description="A4 Printable institutional report card generated from immutable published results."
        >
          <button
            onClick={handlePrint}
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-xs shadow-xs transition-colors"
          >
            <Printer className="w-4 h-4" />
            <span>Print Report Card (A4)</span>
          </button>
        </PageHeader>
      </div>

      {/* Official A4 Sheet Container */}
      <div className="bg-white max-w-[210mm] mx-auto p-8 border border-slate-300 shadow-xl rounded-lg print:shadow-none print:border-none print:p-0 print:max-w-none print:m-0 text-slate-900 font-sans">
        {/* Header Block */}
        <div className="text-center border-b-2 border-emerald-900 pb-4 mb-4">
          <div className="text-xs font-semibold uppercase tracking-widest text-slate-600">
            REPUBLIC OF RWANDA • MINISTRY OF EDUCATION
          </div>
          <div className="text-xl font-black text-emerald-950 tracking-tight mt-1">
            {studentReport.schoolName}
          </div>
          <div className="text-xs text-slate-600 mt-0.5">
            School Code: <span className="font-mono font-bold text-slate-900">{studentReport.schoolCode}</span> • {studentReport.district}
          </div>
          <div className="inline-block mt-2 px-3 py-0.5 rounded-full bg-emerald-50 border border-emerald-200 text-xs font-bold text-emerald-800 uppercase tracking-wider">
            Student Academic Report Card • {studentReport.term} • {studentReport.academicYear}
          </div>
        </div>

        {/* Student Profile Grid */}
        <div className="grid grid-cols-2 gap-4 bg-slate-50 p-3 rounded-lg border border-slate-200 text-xs mb-4">
          <div>
            <div><span className="text-slate-500 font-semibold">Student Name:</span> <span className="font-bold text-slate-900 text-sm">{studentReport.studentName}</span></div>
            <div className="mt-1"><span className="text-slate-500 font-semibold">Admission Number:</span> <span className="font-mono font-bold text-emerald-900">{studentReport.admissionNumber}</span></div>
          </div>
          <div className="text-right">
            <div><span className="text-slate-500 font-semibold">Class Section:</span> <span className="font-bold text-slate-900">{studentReport.className}</span></div>
            <div className="mt-1"><span className="text-slate-500 font-semibold">Roll Number:</span> <span className="font-mono font-bold">{studentReport.rollNumber}</span> • <span className="text-slate-500">Position:</span> <span className="font-bold text-emerald-800 text-sm">{studentReport.rank}st / {studentReport.totalStudents}</span></div>
          </div>
        </div>

        {/* Subject Results Table */}
        <table className="w-full text-left text-xs border-collapse border border-slate-300 mb-4">
          <thead className="bg-slate-100 text-slate-700 font-bold uppercase text-[10px] border-b border-slate-300">
            <tr>
              <th className="py-2 px-2.5 border-r border-slate-300 w-12 text-center">Code</th>
              <th className="py-2 px-2.5 border-r border-slate-300">Subject Name</th>
              <th className="py-2 px-2 border-r border-slate-300 text-right w-24">CA Mark</th>
              <th className="py-2 px-2 border-r border-slate-300 text-right w-24">Exam Mark</th>
              <th className="py-2 px-2 border-r border-slate-300 text-right w-24 font-black text-emerald-950">Total (/100)</th>
              <th className="py-2 px-2 border-r border-slate-300 text-right w-14 font-black">%</th>
              <th className="py-2 px-2 border-r border-slate-300 text-center w-12">Grade</th>
              <th className="py-2 px-2">Teacher</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {studentReport.subjects.map((s) => (
              <tr key={s.code} className="hover:bg-slate-50">
                <td className="py-1.5 px-2.5 border-r border-slate-300 text-center font-mono font-bold text-slate-700">{s.code}</td>
                <td className="py-1.5 px-2.5 border-r border-slate-300 font-medium text-slate-900">{s.name}</td>
                <td className="py-1.5 px-2 border-r border-slate-300 text-right font-mono text-slate-600">{s.ca}</td>
                <td className="py-1.5 px-2 border-r border-slate-300 text-right font-mono text-slate-600">{s.exam}</td>
                <td className="py-1.5 px-2 border-r border-slate-300 text-right font-mono font-bold text-emerald-900">{s.total}</td>
                <td className="py-1.5 px-2 border-r border-slate-300 text-right font-mono font-bold text-slate-900">{s.pct}</td>
                <td className="py-1.5 px-2 border-r border-slate-300 text-center font-bold text-emerald-800">{s.grade}</td>
                <td className="py-1.5 px-2 text-slate-500 text-[11px] truncate">{s.teacher}</td>
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr className="bg-slate-100 font-bold border-t-2 border-slate-300">
              <td colSpan={4} className="py-2 px-2.5 text-right uppercase text-slate-700">Term Total & Average</td>
              <td className="py-2 px-2 text-right font-mono text-emerald-950 text-sm font-black">
                {studentReport.totalObtained} / {studentReport.totalPossible}
              </td>
              <td className="py-2 px-2 text-right font-mono text-emerald-950 text-sm font-black">
                {studentReport.overallPercentage}%
              </td>
              <td className="py-2 px-2 text-center text-sm font-black text-emerald-900">
                A
              </td>
              <td className="py-2 px-2 text-slate-500 font-semibold">
                Rank: {studentReport.rank}st / {studentReport.totalStudents}
              </td>
            </tr>
          </tfoot>
        </table>

        {/* Remarks & Signatures Grid */}
        <div className="grid grid-cols-2 gap-4 text-xs mt-4">
          <div className="border border-slate-300 rounded p-3 bg-slate-50/50">
            <div className="font-bold text-slate-800 uppercase text-[10px] mb-1">
              Disciplinary & Conduct Assessment:
            </div>
            <p className="text-slate-700 italic">"{studentReport.conductRemark}"</p>
            <div className="mt-4 pt-4 border-t border-slate-200 flex justify-between items-end text-[11px]">
              <div>
                <span className="text-slate-500">Dean of Discipline:</span>
                <div className="font-semibold text-slate-800 mt-1">Fr. Jean Baptiste N.</div>
              </div>
              <div className="text-slate-400 font-mono">Signature: [Verified]</div>
            </div>
          </div>

          <div className="border border-slate-300 rounded p-3 bg-slate-50/50">
            <div className="font-bold text-slate-800 uppercase text-[10px] mb-1">
              College Principal Remarks & Decision:
            </div>
            <p className="text-slate-700 italic">"{studentReport.principalRemark}"</p>
            <div className="mt-4 pt-4 border-t border-slate-200 flex justify-between items-end text-[11px]">
              <div>
                <span className="text-slate-500">College Principal:</span>
                <div className="font-semibold text-slate-800 mt-1">Fr. Innocent R.</div>
              </div>
              <div className="text-center">
                <div className="w-12 h-12 rounded-full border-2 border-emerald-800 flex items-center justify-center text-[8px] font-black uppercase text-emerald-800 rotate-[-12deg]">
                  Official Stamp
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Footer date */}
        <div className="mt-4 text-center text-[10px] text-slate-400 border-t border-slate-200 pt-2">
          Issued at Save, Rwanda on {studentReport.issueDate} • Verification Code: <span className="font-mono font-bold">TTC-SAVE-2026-T1-001</span>
        </div>
      </div>
    </div>
  );
};
