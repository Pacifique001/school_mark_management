import React from 'react';
import { PageHeader } from '@/components/common/PageHeader';
import { Printer } from 'lucide-react';

interface TermMark {
  ts: string | number;
  ex: string | number;
  tot: string | number;
  gr: string;
}

interface SubjectAnnualRow {
  name: string;
  section: 'core' | 'optional';
  maxTs: number;
  maxEx: number;
  maxTot: number;
  maxGr: number;
  term1: TermMark;
  term2: TermMark;
  term3: TermMark;
  annualTot: number;
  annualMax: number;
  annualPct: number;
  annualGr: string;
  secondSitting?: string;
}

export const ReportCardViewerPage: React.FC = () => {
  const handlePrint = () => {
    window.print();
  };

  const report = {
    academicYear: '2026-2027',
    studentName: 'UWASE Alice',
    registrationNumber: 'TTC/2026/001',
    className: 'Y2 ECLPE',
    conduct: {
      t1: 40,
      t2: 38,
      t3: 40,
      tot: 118,
      max: 120,
      pct: '98.33%',
    },
    subjects: [
      {
        name: 'TMP',
        section: 'core',
        maxTs: 70, maxEx: 70, maxTot: 140, maxGr: 6,
        term1: { ts: 62.5, ex: 61.0, tot: 123.5, gr: 'A' },
        term2: { ts: 60.0, ex: 63.0, tot: 123.0, gr: 'A' },
        term3: { ts: 64.0, ex: 62.5, tot: 126.5, gr: 'A' },
        annualTot: 373.0, annualMax: 420, annualPct: 88.8, annualGr: 'A',
      },
      {
        name: 'FOUNDATIONS OF EDUCATION (FOE)',
        section: 'core',
        maxTs: 60, maxEx: 60, maxTot: 120, maxGr: 6,
        term1: { ts: 52.0, ex: 51.0, tot: 103.0, gr: 'A' },
        term2: { ts: 50.5, ex: 49.0, tot: 99.5, gr: 'A' },
        term3: { ts: 53.0, ex: 52.0, tot: 105.0, gr: 'A' },
        annualTot: 307.5, annualMax: 360, annualPct: 85.4, annualGr: 'A',
      },
      {
        name: 'ENGLISH',
        section: 'core',
        maxTs: 50, maxEx: 50, maxTot: 100, maxGr: 6,
        term1: { ts: 43.0, ex: 42.0, tot: 85.0, gr: 'A' },
        term2: { ts: 41.0, ex: 40.5, tot: 81.5, gr: 'A' },
        term3: { ts: 44.0, ex: 43.0, tot: 87.0, gr: 'A' },
        annualTot: 253.5, annualMax: 300, annualPct: 84.5, annualGr: 'A',
      },
      {
        name: 'KINYARWANDA',
        section: 'core',
        maxTs: 50, maxEx: 50, maxTot: 100, maxGr: 6,
        term1: { ts: 44.5, ex: 43.0, tot: 87.5, gr: 'A' },
        term2: { ts: 45.0, ex: 44.0, tot: 89.0, gr: 'A' },
        term3: { ts: 46.0, ex: 45.0, tot: 91.0, gr: 'A' },
        annualTot: 267.5, annualMax: 300, annualPct: 89.2, annualGr: 'A',
      },
      {
        name: 'CREP',
        section: 'core',
        maxTs: 40, maxEx: 40, maxTot: 80, maxGr: 6,
        term1: { ts: 34.0, ex: 32.0, tot: 66.0, gr: 'A' },
        term2: { ts: 35.0, ex: 34.0, tot: 69.0, gr: 'A' },
        term3: { ts: 36.0, ex: 35.0, tot: 71.0, gr: 'A' },
        annualTot: 206.0, annualMax: 240, annualPct: 85.8, annualGr: 'A',
      },
      {
        name: 'INTEGRATED SCIENCE',
        section: 'core',
        maxTs: 40, maxEx: 40, maxTot: 80, maxGr: 6,
        term1: { ts: 33.0, ex: 31.5, tot: 64.5, gr: 'A' },
        term2: { ts: 34.0, ex: 33.0, tot: 67.0, gr: 'A' },
        term3: { ts: 35.0, ex: 34.0, tot: 69.0, gr: 'A' },
        annualTot: 200.5, annualMax: 240, annualPct: 83.5, annualGr: 'A',
      },
      {
        name: 'SOCIAL STUDIES',
        section: 'core',
        maxTs: 40, maxEx: 40, maxTot: 80, maxGr: 6,
        term1: { ts: 35.0, ex: 33.0, tot: 68.0, gr: 'A' },
        term2: { ts: 34.0, ex: 34.0, tot: 68.0, gr: 'A' },
        term3: { ts: 36.0, ex: 35.0, tot: 71.0, gr: 'A' },
        annualTot: 207.0, annualMax: 240, annualPct: 86.3, annualGr: 'A',
      },
      {
        name: 'MATHEMATICS',
        section: 'core',
        maxTs: 30, maxEx: 30, maxTot: 60, maxGr: 6,
        term1: { ts: 26.0, ex: 25.0, tot: 51.0, gr: 'A' },
        term2: { ts: 25.5, ex: 26.0, tot: 51.5, gr: 'A' },
        term3: { ts: 27.0, ex: 26.5, tot: 53.5, gr: 'A' },
        annualTot: 156.0, annualMax: 180, annualPct: 86.7, annualGr: 'A',
      },
      {
        name: 'SCHOOL PRACTICE (TP)',
        section: 'core',
        maxTs: 20, maxEx: 20, maxTot: 40, maxGr: 6,
        term1: { ts: 18.0, ex: 17.5, tot: 35.5, gr: 'A' },
        term2: { ts: 18.5, ex: 18.0, tot: 36.5, gr: 'A' },
        term3: { ts: 19.0, ex: 18.5, tot: 37.5, gr: 'A' },
        annualTot: 109.5, annualMax: 120, annualPct: 91.3, annualGr: 'A',
      },
      {
        name: 'ENTREPRENEURSHIP',
        section: 'core',
        maxTs: 20, maxEx: 20, maxTot: 40, maxGr: 6,
        term1: { ts: 17.0, ex: 16.0, tot: 33.0, gr: 'A' },
        term2: { ts: 16.5, ex: 17.0, tot: 33.5, gr: 'A' },
        term3: { ts: 17.5, ex: 17.0, tot: 34.5, gr: 'A' },
        annualTot: 101.0, annualMax: 120, annualPct: 84.2, annualGr: 'A',
      },
      {
        name: 'FRENCH',
        section: 'optional',
        maxTs: 40, maxEx: 40, maxTot: 80, maxGr: 6,
        term1: { ts: 31.0, ex: 30.0, tot: 61.0, gr: 'B' },
        term2: { ts: 32.0, ex: 31.0, tot: 63.0, gr: 'B' },
        term3: { ts: 33.0, ex: 32.0, tot: 65.0, gr: 'A' },
        annualTot: 189.0, annualMax: 240, annualPct: 78.8, annualGr: 'B',
      },
      {
        name: 'ICT',
        section: 'optional',
        maxTs: 20, maxEx: 20, maxTot: 40, maxGr: 6,
        term1: { ts: 17.5, ex: 18.0, tot: 35.5, gr: 'A' },
        term2: { ts: 18.0, ex: 17.5, tot: 35.5, gr: 'A' },
        term3: { ts: 18.5, ex: 18.0, tot: 36.5, gr: 'A' },
        annualTot: 107.5, annualMax: 120, annualPct: 89.6, annualGr: 'A',
      },
      {
        name: 'SNIE',
        section: 'optional',
        maxTs: 20, maxEx: 20, maxTot: 40, maxGr: 6,
        term1: { ts: 16.0, ex: 17.0, tot: 33.0, gr: 'A' },
        term2: { ts: 16.5, ex: 16.5, tot: 33.0, gr: 'A' },
        term3: { ts: 17.0, ex: 17.5, tot: 34.5, gr: 'A' },
        annualTot: 100.5, annualMax: 120, annualPct: 83.8, annualGr: 'A',
      },
      {
        name: 'ENGLISH LANGUAGE COMMUNICATION SKILLS',
        section: 'optional',
        maxTs: 10, maxEx: 10, maxTot: 20, maxGr: 6,
        term1: { ts: 8.5, ex: 8.5, tot: 17.0, gr: 'A' },
        term2: { ts: 8.0, ex: 8.5, tot: 16.5, gr: 'A' },
        term3: { ts: 8.5, ex: 9.0, tot: 17.5, gr: 'A' },
        annualTot: 51.0, annualMax: 60, annualPct: 85.0, annualGr: 'A',
      },
      {
        name: 'KISWAHILI',
        section: 'optional',
        maxTs: 10, maxEx: 10, maxTot: 20, maxGr: 6,
        term1: { ts: 7.5, ex: 8.0, tot: 15.5, gr: 'B' },
        term2: { ts: 8.0, ex: 7.5, tot: 15.5, gr: 'B' },
        term3: { ts: 8.0, ex: 8.5, tot: 16.5, gr: 'A' },
        annualTot: 47.5, annualMax: 60, annualPct: 79.2, annualGr: 'B',
      },
      {
        name: 'PHYSICAL EDUCATION',
        section: 'optional',
        maxTs: 10, maxEx: 10, maxTot: 20, maxGr: 6,
        term1: { ts: 8.5, ex: 9.0, tot: 17.5, gr: 'A' },
        term2: { ts: 8.5, ex: 8.5, tot: 17.0, gr: 'A' },
        term3: { ts: 9.0, ex: 9.0, tot: 18.0, gr: 'A' },
        annualTot: 52.5, annualMax: 60, annualPct: 87.5, annualGr: 'A',
      },
      {
        name: 'RELIGION',
        section: 'optional',
        maxTs: 10, maxEx: 10, maxTot: 20, maxGr: 6,
        term1: { ts: 8.5, ex: 8.5, tot: 17.0, gr: 'A' },
        term2: { ts: 8.5, ex: 8.5, tot: 17.0, gr: 'A' },
        term3: { ts: 9.0, ex: 8.5, tot: 17.5, gr: 'A' },
        annualTot: 51.5, annualMax: 60, annualPct: 85.8, annualGr: 'A',
      },
    ] as SubjectAnnualRow[],
    totals: {
      maxTs: 540, maxEx: 540, maxTot: 1080, maxGr: 102,
      t1Ts: 462.5, t1Ex: 451.0, t1Tot: 913.5, t1Gr: 100, t1Pct: '84.58%', t1Pos: '1 out of 47',
      t2Ts: 463.5, t2Ex: 457.5, t2Tot: 921.0, t2Gr: 100, t2Pct: '85.28%', t2Pos: '1 out of 46',
      t3Ts: 480.0, t3Ex: 470.0, t3Tot: 950.0, t3Gr: 102, t3Pct: '87.96%', t3Pos: '1 out of 44',
      annTot: 2784.5, annMax: 3240, annPct: '85.94%', annGr: 101, annPos: '1 out of 44',
    },
    firstDecision: 'Promoted',
    finalDecision: 'Promoted',
    dateStr: 'Date: June 28, 2027',
    headmaster: 'Br Gaston NZASABIMFURA',
  };

  const coreSubjects = report.subjects.filter((s) => s.section === 'core');
  const optionalSubjects = report.subjects.filter((s) => s.section === 'optional');

  const renderRows = (rows: SubjectAnnualRow[]) =>
    rows.map((s) => (
      <tr key={s.name} className="hover:bg-slate-50/70">
        <td className="border border-slate-700 px-1.5 py-0.5 font-semibold text-left">{s.name}</td>
        <td className="border border-slate-700 px-1 py-0.5 text-center">{s.maxTs}</td>
        <td className="border border-slate-700 px-1 py-0.5 text-center">{s.maxEx}</td>
        <td className="border border-slate-700 px-1 py-0.5 text-center font-semibold">{s.maxTot}</td>
        <td className="border border-slate-700 px-1 py-0.5 text-center">{s.maxGr}</td>

        <td className="border border-slate-700 px-1 py-0.5 text-center">{s.term1.ts}</td>
        <td className="border border-slate-700 px-1 py-0.5 text-center">{s.term1.ex}</td>
        <td className="border border-slate-700 px-1 py-0.5 text-center font-semibold">{s.term1.tot}</td>
        <td className="border border-slate-700 px-1 py-0.5 text-center font-bold">{s.term1.gr}</td>

        <td className="border border-slate-700 px-1 py-0.5 text-center">{s.term2.ts}</td>
        <td className="border border-slate-700 px-1 py-0.5 text-center">{s.term2.ex}</td>
        <td className="border border-slate-700 px-1 py-0.5 text-center font-semibold">{s.term2.tot}</td>
        <td className="border border-slate-700 px-1 py-0.5 text-center font-bold">{s.term2.gr}</td>

        <td className="border border-slate-700 px-1 py-0.5 text-center">{s.term3.ts}</td>
        <td className="border border-slate-700 px-1 py-0.5 text-center">{s.term3.ex}</td>
        <td className="border border-slate-700 px-1 py-0.5 text-center font-semibold">{s.term3.tot}</td>
        <td className="border border-slate-700 px-1 py-0.5 text-center font-bold">{s.term3.gr}</td>

        <td className="border border-slate-700 px-1 py-0.5 text-center font-semibold">{s.annualTot}</td>
        <td className="border border-slate-700 px-1 py-0.5 text-center">{s.annualMax}</td>
        <td className="border border-slate-700 px-1 py-0.5 text-center font-semibold">{s.annualPct}</td>
        <td className="border border-slate-700 px-1 py-0.5 text-center font-bold">{s.annualGr}</td>
        <td className="border border-slate-700 px-1 py-0.5 text-center">{s.secondSitting || ''}</td>
      </tr>
    ));

  return (
    <div>
      <div className="print:hidden">
        <PageHeader
          title="Official Student Annual Report"
          description="Official TTC SAVE A4 Student Annual Report matching MINEDUC & College format."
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

      {/* Official A4 Report Card Sheet */}
      <div className="bg-white max-w-[210mm] mx-auto p-6 border border-slate-300 shadow-xl print:shadow-none print:border-none print:p-0 print:max-w-none print:m-0 text-slate-900 font-serif text-[10px]">
        {/* Header with Crests */}
        <div className="flex items-center justify-between pb-2 mb-2">
          <div className="w-16 h-16 rounded-full border-2 border-slate-700 flex flex-col items-center justify-center text-[8px] font-bold text-center leading-tight">
            <span>REPUBLIC</span>
            <span>OF</span>
            <span>RWANDA</span>
          </div>
          <div className="text-center">
            <div className="text-xs font-bold tracking-wide">REPUBLIC OF RWANDA</div>
            <div className="text-xs font-bold tracking-wide">MINISTRY OF EDUCATION</div>
            <div className="text-sm font-bold mt-1">Teacher Training College Save</div>
          </div>
          <div className="w-16 h-16 rounded-full border-2 border-slate-800 flex flex-col items-center justify-center text-[7px] font-bold text-center leading-tight">
            <span>T.T.C SAVE</span>
            <span>LOVE</span>
            <span>EDUCATION</span>
            <span>MARIST</span>
          </div>
        </div>

        <div className="text-center font-bold text-xs tracking-wider border-y border-slate-800 py-1 mb-2 uppercase">
          STUDENT ANNUAL REPORT
        </div>

        {/* Student Metadata */}
        <div className="grid grid-cols-2 gap-4 text-[10px] mb-2">
          <div className="space-y-0.5">
            <div className="flex">
              <span className="w-32">Student Names:</span>
              <span className="font-bold uppercase">{report.studentName}</span>
            </div>
            <div className="flex">
              <span className="w-32">Registration Number:</span>
              <span className="font-bold">{report.registrationNumber}</span>
            </div>
          </div>
          <div className="space-y-0.5">
            <div className="flex">
              <span className="w-28">Academic Year:</span>
              <span className="font-bold">{report.academicYear}</span>
            </div>
            <div className="flex">
              <span className="w-28">Class:</span>
              <span className="font-bold">{report.className}</span>
            </div>
          </div>
        </div>

        {/* Main Multi-Term Marks Table */}
        <table className="w-full border-collapse border border-slate-800 text-[9px] mb-2">
          <thead>
            <tr className="bg-slate-50 font-bold text-center">
              <th rowSpan={2} className="border border-slate-800 px-1.5 py-1 text-left w-[140px]">Subject</th>
              <th colSpan={4} className="border border-slate-800 py-0.5">Maxima</th>
              <th colSpan={4} className="border border-slate-800 py-0.5">1st Term</th>
              <th colSpan={4} className="border border-slate-800 py-0.5">2nd Term</th>
              <th colSpan={4} className="border border-slate-800 py-0.5">3rd Term</th>
              <th colSpan={4} className="border border-slate-800 py-0.5">Annual Total</th>
              <th rowSpan={2} className="border border-slate-800 px-1 py-0.5 w-10 leading-tight">2nd Sitting %</th>
            </tr>
            <tr className="bg-slate-50 font-bold text-center text-[8px]">
              <th className="border border-slate-800 px-0.5">TS</th>
              <th className="border border-slate-800 px-0.5">EX</th>
              <th className="border border-slate-800 px-0.5">TOT</th>
              <th className="border border-slate-800 px-0.5">GR</th>

              <th className="border border-slate-800 px-0.5">TS</th>
              <th className="border border-slate-800 px-0.5">EX</th>
              <th className="border border-slate-800 px-0.5">TOT</th>
              <th className="border border-slate-800 px-0.5">GR</th>

              <th className="border border-slate-800 px-0.5">TS</th>
              <th className="border border-slate-800 px-0.5">EX</th>
              <th className="border border-slate-800 px-0.5">TOT</th>
              <th className="border border-slate-800 px-0.5">GR</th>

              <th className="border border-slate-800 px-0.5">TS</th>
              <th className="border border-slate-800 px-0.5">EX</th>
              <th className="border border-slate-800 px-0.5">TOT</th>
              <th className="border border-slate-800 px-0.5">GR</th>

              <th className="border border-slate-800 px-0.5">TOT</th>
              <th className="border border-slate-800 px-0.5">MAX</th>
              <th className="border border-slate-800 px-0.5">%</th>
              <th className="border border-slate-800 px-0.5">GR</th>
            </tr>
          </thead>
          <tbody>
            {/* Conduct Row */}
            <tr>
              <td className="border border-slate-700 px-1.5 py-0.5 font-semibold">Conduct</td>
              <td colSpan={4} className="border border-slate-700 px-1 py-0.5 text-center">40 / Term</td>
              <td colSpan={4} className="border border-slate-700 px-1 py-0.5 text-center">{report.conduct.t1}</td>
              <td colSpan={4} className="border border-slate-700 px-1 py-0.5 text-center">{report.conduct.t2}</td>
              <td colSpan={4} className="border border-slate-700 px-1 py-0.5 text-center">{report.conduct.t3}</td>
              <td className="border border-slate-700 px-1 py-0.5 text-center font-semibold">{report.conduct.tot}</td>
              <td className="border border-slate-700 px-1 py-0.5 text-center">{report.conduct.max}</td>
              <td className="border border-slate-700 px-1 py-0.5 text-center font-semibold">{report.conduct.pct}</td>
              <td className="border border-slate-700 px-1 py-0.5 text-center"></td>
              <td className="border border-slate-700 px-1 py-0.5 text-center"></td>
            </tr>

            {/* Core Subjects */}
            <tr>
              <td colSpan={22} className="border border-slate-800 px-1.5 py-0.5 font-bold bg-slate-100">
                Core subjects
              </td>
            </tr>
            {renderRows(coreSubjects)}

            {/* Optional Subjects */}
            <tr>
              <td colSpan={22} className="border border-slate-800 px-1.5 py-0.5 font-bold bg-slate-100">
                Optional
              </td>
            </tr>
            {renderRows(optionalSubjects)}

            {/* Summary Rows */}
            <tr className="font-bold bg-slate-50">
              <td className="border border-slate-800 px-1.5 py-0.5">Total</td>
              <td className="border border-slate-800 px-1 py-0.5 text-center">{report.totals.maxTs}</td>
              <td className="border border-slate-800 px-1 py-0.5 text-center">{report.totals.maxEx}</td>
              <td className="border border-slate-800 px-1 py-0.5 text-center">{report.totals.maxTot}</td>
              <td className="border border-slate-800 px-1 py-0.5 text-center">{report.totals.maxGr}</td>

              <td className="border border-slate-800 px-1 py-0.5 text-center">{report.totals.t1Ts}</td>
              <td className="border border-slate-800 px-1 py-0.5 text-center">{report.totals.t1Ex}</td>
              <td className="border border-slate-800 px-1 py-0.5 text-center">{report.totals.t1Tot}</td>
              <td className="border border-slate-800 px-1 py-0.5 text-center">{report.totals.t1Gr}</td>

              <td className="border border-slate-800 px-1 py-0.5 text-center">{report.totals.t2Ts}</td>
              <td className="border border-slate-800 px-1 py-0.5 text-center">{report.totals.t2Ex}</td>
              <td className="border border-slate-800 px-1 py-0.5 text-center">{report.totals.t2Tot}</td>
              <td className="border border-slate-800 px-1 py-0.5 text-center">{report.totals.t2Gr}</td>

              <td className="border border-slate-800 px-1 py-0.5 text-center">{report.totals.t3Ts}</td>
              <td className="border border-slate-800 px-1 py-0.5 text-center">{report.totals.t3Ex}</td>
              <td className="border border-slate-800 px-1 py-0.5 text-center">{report.totals.t3Tot}</td>
              <td className="border border-slate-800 px-1 py-0.5 text-center">{report.totals.t3Gr}</td>

              <td className="border border-slate-800 px-1 py-0.5 text-center">{report.totals.annTot}</td>
              <td className="border border-slate-800 px-1 py-0.5 text-center">{report.totals.annMax}</td>
              <td className="border border-slate-800 px-1 py-0.5 text-center">{report.totals.annPct}</td>
              <td className="border border-slate-800 px-1 py-0.5 text-center">{report.totals.annGr}</td>
              <td className="border border-slate-800 px-1 py-0.5"></td>
            </tr>

            <tr className="font-bold">
              <td className="border border-slate-800 px-1.5 py-0.5">Percentage</td>
              <td colSpan={4} className="border border-slate-800"></td>
              <td colSpan={4} className="border border-slate-800 text-center">{report.totals.t1Pct}</td>
              <td colSpan={4} className="border border-slate-800 text-center">{report.totals.t2Pct}</td>
              <td colSpan={4} className="border border-slate-800 text-center">{report.totals.t3Pct}</td>
              <td colSpan={4} className="border border-slate-800 text-center">{report.totals.annPct}</td>
              <td className="border border-slate-800"></td>
            </tr>

            <tr className="font-bold">
              <td className="border border-slate-800 px-1.5 py-0.5">Position</td>
              <td colSpan={4} className="border border-slate-800"></td>
              <td colSpan={4} className="border border-slate-800 text-center">{report.totals.t1Pos}</td>
              <td colSpan={4} className="border border-slate-800 text-center">{report.totals.t2Pos}</td>
              <td colSpan={4} className="border border-slate-800 text-center">{report.totals.t3Pos}</td>
              <td colSpan={4} className="border border-slate-800 text-center">{report.totals.annPos}</td>
              <td className="border border-slate-800"></td>
            </tr>

            <tr>
              <td className="border border-slate-800 px-1.5 py-1.5 font-semibold">Class Teacher's Remarks and Signature</td>
              <td colSpan={4} className="border border-slate-800"></td>
              <td colSpan={4} className="border border-slate-800"></td>
              <td colSpan={4} className="border border-slate-800"></td>
              <td colSpan={4} className="border border-slate-800"></td>
              <td colSpan={5} className="border border-slate-800"></td>
            </tr>

            <tr>
              <td className="border border-slate-800 px-1.5 py-1.5 font-semibold">Parent's Signature</td>
              <td colSpan={4} className="border border-slate-800"></td>
              <td colSpan={4} className="border border-slate-800"></td>
              <td colSpan={4} className="border border-slate-800"></td>
              <td colSpan={4} className="border border-slate-800"></td>
              <td colSpan={5} className="border border-slate-800"></td>
            </tr>
          </tbody>
        </table>

        {/* Grading Scale (Official 7-band TTC Scale) */}
        <table className="w-full border-collapse border border-slate-800 text-[9px] mb-3">
          <tbody>
            <tr>
              <td rowSpan={2} className="border border-slate-800 px-2 py-1 font-bold w-24">Grading Scale</td>
              <td className="border border-slate-800 px-1.5 py-0.5 text-center">80-100</td>
              <td className="border border-slate-800 px-1.5 py-0.5 text-center">75-79</td>
              <td className="border border-slate-800 px-1.5 py-0.5 text-center">70-74</td>
              <td className="border border-slate-800 px-1.5 py-0.5 text-center">65-69</td>
              <td className="border border-slate-800 px-1.5 py-0.5 text-center">60-64</td>
              <td className="border border-slate-800 px-1.5 py-0.5 text-center">50-59</td>
              <td className="border border-slate-800 px-1.5 py-0.5 text-center">0-49</td>
            </tr>
            <tr className="font-bold text-center">
              <td className="border border-slate-800 px-1.5 py-0.5">A</td>
              <td className="border border-slate-800 px-1.5 py-0.5">B</td>
              <td className="border border-slate-800 px-1.5 py-0.5">C</td>
              <td className="border border-slate-800 px-1.5 py-0.5">D</td>
              <td className="border border-slate-800 px-1.5 py-0.5">E</td>
              <td className="border border-slate-800 px-1.5 py-0.5">S</td>
              <td className="border border-slate-800 px-1.5 py-0.5">F</td>
            </tr>
          </tbody>
        </table>

        {/* Decisions & Headmaster Block */}
        <div className="border border-slate-800 p-3 grid grid-cols-3 gap-4 text-[9px] mb-2">
          <div>
            <div className="font-bold uppercase mb-1">FIRST DECISION</div>
            {['Promoted', '2nd sitting', 'Repeated', 'Discontinued', 'Promoted elsewhere', 'Repeated elsewhere'].map((opt) => (
              <div key={opt} className="flex items-center gap-1.5 leading-tight">
                <span>{report.firstDecision === opt ? '☑' : '☐'}</span>
                <span>{opt}</span>
              </div>
            ))}
          </div>

          <div>
            <div className="font-bold uppercase mb-1">FINAL DECISION</div>
            {['Promoted', 'Promoted after re-assessment', '2nd sitting', 'Advised to repeat', 'Discontinued'].map((opt) => (
              <div key={opt} className="flex items-center gap-1.5 leading-tight">
                <span>{report.finalDecision === opt ? '☑' : '☐'}</span>
                <span>{opt}</span>
              </div>
            ))}
          </div>

          <div className="flex flex-col justify-between text-center">
            <div className="text-left">{report.dateStr}</div>
            <div>
              <div className="font-bold mb-8">Headmaster</div>
              <div className="font-bold">{report.headmaster}</div>
            </div>
          </div>
        </div>

        <div className="text-[8px] text-slate-500">
          TTC SAVE — School Code: 221311 • Official Academic Management System
        </div>
      </div>
    </div>
  );
};
