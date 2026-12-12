import React, { useEffect, useRef, useState } from 'react';
import { PageHeader } from '@/components/common/PageHeader';
import { apiRequest } from '@/lib/api';
import { Printer, Download, Loader2, AlertCircle } from 'lucide-react';
import { toPng } from 'html-to-image';
import { jsPDF } from 'jspdf';

interface ClassOption {
  id: number;
  display_name: string;
}

interface ClassStudentOption {
  enrollment_id: string;
  student_id: string;
  full_name: string;
  admission_no: string | null;
}

interface TermMarkCell {
  ts: number | null;
  ex: number | null;
  tot: number | null;
  gr: string;
}

interface ProgressiveSubjectRow {
  subject_id: number;
  code: string;
  name: string;
  section: string;
  max_ts: number;
  max_ex: number;
  max_tot: number;
  max_gr: number;
  term1: TermMarkCell;
  term2: TermMarkCell;
  term3: TermMarkCell;
  annual_tot: number | null;
  annual_max: number;
  annual_pct: number | null;
  annual_gr: string;
  second_sitting?: string;
}

interface ProgressiveTotals {
  max_ts: number;
  max_ex: number;
  max_tot: number;
  max_gr: number;
  t1_ts: number | null;
  t1_ex: number | null;
  t1_tot: number | null;
  t1_gr: number | null;
  t1_pct: string;
  t1_pos: string;
  t2_ts: number | null;
  t2_ex: number | null;
  t2_tot: number | null;
  t2_gr: number | null;
  t2_pct: string;
  t2_pos: string;
  t3_ts: number | null;
  t3_ex: number | null;
  t3_tot: number | null;
  t3_gr: number | null;
  t3_pct: string;
  t3_pos: string;
  ann_tot: number | null;
  ann_max: number;
  ann_pct: string;
  ann_gr: number | null;
  ann_pos: string;
}

interface ProgressiveReportResponse {
  academic_year: string;
  class_id: number;
  class_name: string;
  student_id: string;
  enrollment_id: string;
  student_name: string;
  registration_number: string;
  subjects: ProgressiveSubjectRow[];
  totals: ProgressiveTotals;
  first_decision: string;
  final_decision: string;
  date_str: string;
  headmaster: string;
}

const fmt = (v: number | null | undefined): string => {
  if (v === null || v === undefined) return '-';
  return Number.isInteger(v) ? String(v) : v.toFixed(1);
};

type ReportTermOption = 'ALL' | '1' | '2' | '3';

export const ReportCardViewerPage: React.FC = () => {
  const [classes, setClasses] = useState<ClassOption[]>([]);
  const [selectedClassId, setSelectedClassId] = useState<number>(0);
  const [students, setStudents] = useState<ClassStudentOption[]>([]);
  const [selectedEnrollmentId, setSelectedEnrollmentId] = useState<string>('');
  const [selectedTerm, setSelectedTerm] = useState<ReportTermOption>('1');
  const [report, setReport] = useState<ProgressiveReportResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [downloading, setDownloading] = useState<boolean>(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const reportSheetRef = useRef<HTMLDivElement>(null);

  const handlePrint = () => {
    window.print();
  };

  const handleDownload = async () => {
    if (!report || !reportSheetRef.current) return;
    setDownloading(true);
    setErrorMsg(null);
    try {
      const el = reportSheetRef.current;
      const captureWidth = Math.max(el.scrollWidth, el.offsetWidth);
      const captureHeight = Math.max(el.scrollHeight, el.offsetHeight);
      const imgData = await toPng(el, {
        pixelRatio: 2,
        backgroundColor: '#ffffff',
        cacheBust: true,
        width: captureWidth,
        height: captureHeight,
        style: {
          margin: '0',
          boxShadow: 'none',
          width: `${captureWidth}px`,
          height: `${captureHeight}px`,
        },
      });
      const img = new Image();
      img.src = imgData;
      await new Promise<void>((resolve, reject) => {
        img.onload = () => resolve();
        img.onerror = () => reject(new Error('Failed to load rendered report image'));
      });
      const isLandscape = selectedTerm === 'ALL';
      const pdf = new jsPDF({
        orientation: isLandscape ? 'landscape' : 'portrait',
        unit: 'mm',
        format: 'a4',
      });
      const pageWidth = pdf.internal.pageSize.getWidth();
      const pageHeight = pdf.internal.pageSize.getHeight();
      const margin = 8;
      const maxW = pageWidth - margin * 2;
      const maxH = pageHeight - margin * 2;
      const ratio = Math.min(maxW / img.width, maxH / img.height);
      const imgW = img.width * ratio;
      const imgH = img.height * ratio;
      const x = (pageWidth - imgW) / 2;
      pdf.addImage(imgData, 'PNG', x, margin, imgW, imgH);

      const safeName = report.student_name.replace(/[^a-zA-Z0-9_-]+/g, '_');
      const safeCls = report.class_name.replace(/[^a-zA-Z0-9_-]+/g, '_');
      const termTag = selectedTerm === 'ALL' ? 'Annual' : `Term${selectedTerm}`;
      pdf.save(`${safeName}_${safeCls}_${termTag}_Report.pdf`);
    } catch (err: any) {
      setErrorMsg(err?.message || 'Could not generate PDF directly. Please use Print / Save PDF.');
    } finally {
      setDownloading(false);
    }
  };

  useEffect(() => {
    const loadClasses = async () => {
      try {
        const list = await apiRequest<ClassOption[]>('/reports/classes');
        setClasses(list);
        if (list.length > 0) {
          setSelectedClassId(list[0].id);
        } else {
          setLoading(false);
        }
      } catch (err: any) {
        setErrorMsg(err.message || 'Failed to load classes');
        setLoading(false);
      }
    };
    loadClasses();
  }, []);

  useEffect(() => {
    if (!selectedClassId) return;
    const loadStudents = async () => {
      setLoading(true);
      setErrorMsg(null);
      try {
        const list = await apiRequest<ClassStudentOption[]>(`/reports/classes/${selectedClassId}/students`);
        setStudents(list);
        if (list.length > 0) {
          setSelectedEnrollmentId(list[0].enrollment_id);
        } else {
          setSelectedEnrollmentId('');
          setReport(null);
          setLoading(false);
        }
      } catch (err: any) {
        setErrorMsg(err.message || 'Failed to load students for class');
        setStudents([]);
        setReport(null);
        setLoading(false);
      }
    };
    loadStudents();
  }, [selectedClassId]);

  useEffect(() => {
    if (!selectedClassId || !selectedEnrollmentId) return;
    const loadReport = async () => {
      setLoading(true);
      setErrorMsg(null);
      try {
        const data = await apiRequest<ProgressiveReportResponse>(
          `/reports/progressive?class_id=${selectedClassId}&enrollment_id=${selectedEnrollmentId}`
        );
        setReport(data);
      } catch (err: any) {
        setErrorMsg(err.message || 'Failed to generate report card');
        setReport(null);
      } finally {
        setLoading(false);
      }
    };
    loadReport();
  }, [selectedClassId, selectedEnrollmentId]);

  const groupedSections: { label: string; rows: ProgressiveSubjectRow[] }[] = [];
  if (report) {
    const byKey = new Map<string, ProgressiveSubjectRow[]>();
    for (const s of report.subjects) {
      const key = s.section || 'core';
      if (!byKey.has(key)) byKey.set(key, []);
      byKey.get(key)!.push(s);
    }
    for (const [key, rows] of byKey.entries()) {
      const label =
        key === 'core'
          ? 'CORE SUBJECTS'
          : key === 'optional'
          ? 'OPTIONAL'
          : key.toUpperCase();
      groupedSections.push({ label, rows });
    }
  }
  const isAllTerms = selectedTerm === 'ALL';
  const totalCols = isAllTerms ? 22 : 8;

  const termLabel =
    selectedTerm === '1'
      ? 'TERM1'
      : selectedTerm === '2'
      ? 'TERM2'
      : selectedTerm === '3'
      ? 'TERM3'
      : 'All 3 Terms';

  const getTermCell = (s: ProgressiveSubjectRow): TermMarkCell =>
    selectedTerm === '1' ? s.term1 : selectedTerm === '2' ? s.term2 : s.term3;

  const renderRows = (rows: ProgressiveSubjectRow[]) =>
    rows.map((s) => {
      const singleCell = getTermCell(s);
      return (
        <tr key={s.subject_id} className="hover:bg-slate-50/70">
          <td className="border border-slate-800 px-1.5 py-0.5 font-semibold text-left uppercase">
            {s.name}
          </td>
          <td className="border border-slate-800 px-1 py-0.5 text-center">{s.max_ts}</td>
          <td className="border border-slate-800 px-1 py-0.5 text-center">{s.max_ex}</td>
          <td className="border border-slate-800 px-1 py-0.5 text-center font-semibold">{s.max_tot}</td>

          {isAllTerms ? (
            <>
              <td className="border border-slate-800 px-1 py-0.5 text-center">{s.max_gr}</td>

              <td className="border border-slate-800 px-1 py-0.5 text-center">{fmt(s.term1.ts)}</td>
              <td className="border border-slate-800 px-1 py-0.5 text-center">{fmt(s.term1.ex)}</td>
              <td className="border border-slate-800 px-1 py-0.5 text-center font-semibold">{fmt(s.term1.tot)}</td>
              <td className="border border-slate-800 px-1 py-0.5 text-center font-bold">{s.term1.gr}</td>

              <td className="border border-slate-800 px-1 py-0.5 text-center">{fmt(s.term2.ts)}</td>
              <td className="border border-slate-800 px-1 py-0.5 text-center">{fmt(s.term2.ex)}</td>
              <td className="border border-slate-800 px-1 py-0.5 text-center font-semibold">{fmt(s.term2.tot)}</td>
              <td className="border border-slate-800 px-1 py-0.5 text-center font-bold">{s.term2.gr}</td>

              <td className="border border-slate-800 px-1 py-0.5 text-center">{fmt(s.term3.ts)}</td>
              <td className="border border-slate-800 px-1 py-0.5 text-center">{fmt(s.term3.ex)}</td>
              <td className="border border-slate-800 px-1 py-0.5 text-center font-semibold">{fmt(s.term3.tot)}</td>
              <td className="border border-slate-800 px-1 py-0.5 text-center font-bold">{s.term3.gr}</td>

              <td className="border border-slate-800 px-1 py-0.5 text-center font-semibold">{fmt(s.annual_tot)}</td>
              <td className="border border-slate-800 px-1 py-0.5 text-center">{s.annual_max}</td>
              <td className="border border-slate-800 px-1 py-0.5 text-center font-semibold">
                {s.annual_pct !== null ? `${s.annual_pct.toFixed(1)}` : '-'}
              </td>
              <td className="border border-slate-800 px-1 py-0.5 text-center font-bold">{s.annual_gr}</td>
              <td className="border border-slate-800 px-1 py-0.5 text-center">{s.second_sitting || ''}</td>
            </>
          ) : (
            <>
              <td className="border border-slate-800 px-1 py-0.5 text-center">{fmt(singleCell.ts)}</td>
              <td className="border border-slate-800 px-1 py-0.5 text-center">{fmt(singleCell.ex)}</td>
              <td className="border border-slate-800 px-1 py-0.5 text-center font-semibold">{fmt(singleCell.tot)}</td>
              <td className="border border-slate-800 px-1 py-0.5 text-center font-bold">{singleCell.gr}</td>
            </>
          )}
        </tr>
      );
    });

  return (
    <div>
      <div className="print:hidden">
        <PageHeader
          title="Official Student Progressive & Annual Report"
          description="Dynamically generated from live Periodic Reports (M.T) + Final End-Term Exam (EX) marks across Terms 1, 2, and 3."
        >
          <div className="flex items-center gap-2">
            <button
              onClick={handleDownload}
              disabled={!report || downloading}
              className="flex items-center gap-2 px-4 py-2 rounded-lg bg-slate-900 hover:bg-slate-800 disabled:opacity-50 text-white font-semibold text-xs shadow-xs transition-colors"
            >
              <Download className="w-4 h-4" />
              <span>{downloading ? 'Generating PDF...' : 'Download PDF'}</span>
            </button>
            <button
              onClick={handlePrint}
              disabled={!report}
              className="flex items-center gap-2 px-4 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-800 disabled:opacity-50 text-white font-semibold text-xs shadow-xs transition-colors"
            >
              <Printer className="w-4 h-4" />
              <span>Print / Save PDF (A4)</span>
            </button>
          </div>
        </PageHeader>

        {/* Class, Student & Report Term Selectors */}
        <div className="bg-white p-4 rounded-xl shadow-xs border border-slate-200 mb-6 grid grid-cols-1 md:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-500 uppercase mb-1">Class</label>
            <select
              value={selectedClassId}
              onChange={(e) => setSelectedClassId(Number(e.target.value))}
              className="w-full text-sm font-semibold p-2 border border-slate-300 rounded-lg text-slate-800 bg-white"
            >
              {classes.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.display_name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-500 uppercase mb-1">
              Student ({students.length} enrolled)
            </label>
            <select
              value={selectedEnrollmentId}
              onChange={(e) => setSelectedEnrollmentId(e.target.value)}
              className="w-full text-sm font-semibold p-2 border border-slate-300 rounded-lg text-slate-800 bg-white"
              disabled={students.length === 0}
            >
              {students.length === 0 ? (
                <option value="">No students enrolled in this class</option>
              ) : (
                students.map((st) => (
                  <option key={st.enrollment_id} value={st.enrollment_id}>
                    {st.full_name} {st.admission_no ? `(${st.admission_no})` : ''}
                  </option>
                ))
              )}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-500 uppercase mb-1">Report Term</label>
            <select
              value={selectedTerm}
              onChange={(e) => setSelectedTerm(e.target.value as ReportTermOption)}
              className="w-full text-sm font-semibold p-2 border border-slate-300 rounded-lg text-slate-800 bg-white"
            >
              <option value="ALL">All 3 Terms (Progressive &amp; Annual)</option>
              <option value="1">1st Term Report</option>
              <option value="2">2nd Term Report</option>
              <option value="3">3rd Term Report</option>
            </select>
          </div>
        </div>
      </div>

      {errorMsg && (
        <div className="mb-4 p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm flex items-center gap-2 print:hidden">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {loading ? (
        <div className="bg-white max-w-[210mm] mx-auto p-12 border border-slate-200 rounded-xl flex items-center justify-center gap-2 text-slate-500">
          <Loader2 className="w-5 h-5 animate-spin text-emerald-700" />
          <span className="text-sm font-medium">Calculating live Term & Annual Report from marks...</span>
        </div>
      ) : classes.length === 0 ? (
        <div className="bg-white max-w-[210mm] mx-auto p-12 border border-slate-200 rounded-xl text-center text-slate-600 text-sm">
          No classes assigned for report viewing. Only DOS can view all classes, and Class Teachers can view reports for their assigned class.
        </div>
      ) : !report ? (
        <div className="bg-white max-w-[210mm] mx-auto p-12 border border-slate-200 rounded-xl text-center text-slate-500 text-sm">
          Select a class and enrolled student to view their live Report Card.
        </div>
      ) : (
        /* Official A4 Report Card Sheet */
        <div ref={reportSheetRef} className="bg-white max-w-[210mm] mx-auto p-6 border border-slate-300 shadow-xl print:shadow-none print:border-none print:p-0 print:max-w-none print:m-0 text-slate-900 font-serif text-[10px]">
          {/* Header with Official TTC Save & Rwanda Logos */}
          <div className="flex items-center justify-between pb-2 mb-1">
            <div className="flex items-center gap-4">
              <img
                src="/logos/ttc-save-logo.png"
                alt="TTC Save Marist Brothers Crest"
                className="w-16 h-16 object-contain"
              />
              <div>
                <div className="text-sm font-bold tracking-wide uppercase">
                  TEACHER TRAINING COLLEGE SAVE
                </div>
                <div className="text-[10px] font-semibold text-slate-800">TEL: 0793166703</div>
                <div className="text-[10px] font-semibold text-slate-800">Email:ttcsave48@gmail.com</div>
              </div>
            </div>
            <img
              src="/logos/rwanda-coat-of-arms.jpg"
              alt="Republic of Rwanda Coat of Arms"
              className="w-14 h-14 object-contain"
            />
          </div>

          <div className="text-center font-bold text-xs tracking-wider border-y-2 border-slate-900 py-1 mb-2 uppercase">
            {isAllTerms ? 'STUDENT PROGRESSIVE & ANNUAL REPORT' : 'PROGRESSIVE REPORT'}
          </div>

          {/* Student Metadata */}
          {isAllTerms ? (
            <div className="grid grid-cols-2 gap-4 text-[10px] mb-2">
              <div className="space-y-0.5">
                <div className="flex">
                  <span className="w-32">Student Names:</span>
                  <span className="font-bold uppercase">{report.student_name}</span>
                </div>
                <div className="flex">
                  <span className="w-32">Registration Number:</span>
                  <span className="font-bold">{report.registration_number}</span>
                </div>
              </div>
              <div className="space-y-0.5">
                <div className="flex">
                  <span className="w-28">Academic Year:</span>
                  <span className="font-bold">{report.academic_year}</span>
                </div>
                <div className="flex">
                  <span className="w-28">Class:</span>
                  <span className="font-bold">{report.class_name}</span>
                </div>
              </div>
            </div>
          ) : (
            <div className="text-[10px] space-y-0.5 mb-2">
              <div className="grid grid-cols-3">
                <span className="font-semibold">STUDENTS:</span>
                <span className="col-span-2 font-bold uppercase">{report.student_name}</span>
              </div>
              <div className="grid grid-cols-3">
                <span className="font-semibold">REGISTRATION NUMBER:</span>
                <span className="col-span-2 font-bold">{report.registration_number}</span>
              </div>
              <div className="grid grid-cols-3">
                <span className="font-semibold">CLASS:</span>
                <span className="col-span-2 font-bold">{report.class_name}</span>
              </div>
              <div className="grid grid-cols-3">
                <span className="font-semibold">ACADEMIC YEAR:</span>
                <span className="col-span-2 font-bold">{report.academic_year}</span>
              </div>
            </div>
          )}

          {/* Main Marks Table */}
          <table className="w-full border-collapse border-2 border-slate-900 text-[9px] mb-2">
            <thead>
              <tr className="bg-slate-50 font-bold text-center">
                <th rowSpan={2} className="border border-slate-800 px-1.5 py-1 text-left w-[170px] uppercase">
                  SUBJECTS
                </th>
                <th colSpan={isAllTerms ? 4 : 3} className="border border-slate-800 py-0.5 uppercase">
                  MAXIMA
                </th>
                {isAllTerms ? (
                  <>
                    <th colSpan={4} className="border border-slate-800 py-0.5">1st Term</th>
                    <th colSpan={4} className="border border-slate-800 py-0.5">2nd Term</th>
                    <th colSpan={4} className="border border-slate-800 py-0.5">3rd Term</th>
                    <th colSpan={4} className="border border-slate-800 py-0.5">Annual Total</th>
                    <th rowSpan={2} className="border border-slate-800 px-1 py-0.5 w-10 leading-tight">2nd Sitting %</th>
                  </>
                ) : (
                  <th colSpan={4} className="border border-slate-800 py-0.5 uppercase">{termLabel}</th>
                )}
              </tr>
              <tr className="bg-slate-50 font-bold text-center text-[8px]">
                <th className="border border-slate-800 px-0.5">M.T</th>
                <th className="border border-slate-800 px-0.5">EX</th>
                <th className="border border-slate-800 px-0.5">TOT</th>

                {isAllTerms ? (
                  <>
                    <th className="border border-slate-800 px-0.5">GR</th>

                    <th className="border border-slate-800 px-0.5">M.T</th>
                    <th className="border border-slate-800 px-0.5">EX</th>
                    <th className="border border-slate-800 px-0.5">TOT</th>
                    <th className="border border-slate-800 px-0.5">GR</th>

                    <th className="border border-slate-800 px-0.5">M.T</th>
                    <th className="border border-slate-800 px-0.5">EX</th>
                    <th className="border border-slate-800 px-0.5">TOT</th>
                    <th className="border border-slate-800 px-0.5">GR</th>

                    <th className="border border-slate-800 px-0.5">M.T</th>
                    <th className="border border-slate-800 px-0.5">EX</th>
                    <th className="border border-slate-800 px-0.5">TOT</th>
                    <th className="border border-slate-800 px-0.5">GR</th>

                    <th className="border border-slate-800 px-0.5">TOT</th>
                    <th className="border border-slate-800 px-0.5">MAX</th>
                    <th className="border border-slate-800 px-0.5">%</th>
                    <th className="border border-slate-800 px-0.5">GR</th>
                  </>
                ) : (
                  <>
                    <th className="border border-slate-800 px-0.5">M.T</th>
                    <th className="border border-slate-800 px-0.5">EX</th>
                    <th className="border border-slate-800 px-0.5">TOT</th>
                    <th className="border border-slate-800 px-0.5">GRADE</th>
                  </>
                )}
              </tr>
            </thead>
            <tbody>
              {/* Conduct Row (matches Progressive Report photo) */}
              {!isAllTerms && (
                <tr className="font-semibold">
                  <td className="border border-slate-800 px-1.5 py-0.5 text-center uppercase">CONDUCT</td>
                  <td colSpan={3} className="border border-slate-800 px-1 py-0.5 text-center">40</td>
                  <td colSpan={4} className="border border-slate-800 px-1 py-0.5 text-center">-</td>
                </tr>
              )}

              {/* Subject Categories */}
              {groupedSections.length > 0 ? (
                groupedSections.map((grp) => (
                  <React.Fragment key={grp.label}>
                    <tr>
                      <td colSpan={totalCols} className="border border-slate-800 px-1.5 py-0.5 font-bold bg-slate-300/70 uppercase">
                        {grp.label}
                      </td>
                    </tr>
                    {renderRows(grp.rows)}
                  </React.Fragment>
                ))
              ) : (
                <tr>
                  <td colSpan={totalCols} className="border border-slate-800 px-2 py-2 text-center text-slate-500">
                    No subject marks recorded yet for this class.
                  </td>
                </tr>
              )}

              {/* Summary Rows */}
              <tr className="font-bold bg-slate-50">
                <td className="border border-slate-800 px-1.5 py-0.5 uppercase">TOTAL:</td>
                <td className="border border-slate-800 px-1 py-0.5 text-center">{report.totals.max_ts}</td>
                <td className="border border-slate-800 px-1 py-0.5 text-center">{report.totals.max_ex}</td>
                <td className="border border-slate-800 px-1 py-0.5 text-center">{report.totals.max_tot}</td>

                {isAllTerms ? (
                  <>
                    <td className="border border-slate-800 px-1 py-0.5 text-center">{report.totals.max_gr}</td>

                    <td className="border border-slate-800 px-1 py-0.5 text-center">{fmt(report.totals.t1_ts)}</td>
                    <td className="border border-slate-800 px-1 py-0.5 text-center">{fmt(report.totals.t1_ex)}</td>
                    <td className="border border-slate-800 px-1 py-0.5 text-center">{fmt(report.totals.t1_tot)}</td>
                    <td className="border border-slate-800 px-1 py-0.5 text-center">{report.totals.t1_gr ?? '-'}</td>

                    <td className="border border-slate-800 px-1 py-0.5 text-center">{fmt(report.totals.t2_ts)}</td>
                    <td className="border border-slate-800 px-1 py-0.5 text-center">{fmt(report.totals.t2_ex)}</td>
                    <td className="border border-slate-800 px-1 py-0.5 text-center">{fmt(report.totals.t2_tot)}</td>
                    <td className="border border-slate-800 px-1 py-0.5 text-center">{report.totals.t2_gr ?? '-'}</td>

                    <td className="border border-slate-800 px-1 py-0.5 text-center">{fmt(report.totals.t3_ts)}</td>
                    <td className="border border-slate-800 px-1 py-0.5 text-center">{fmt(report.totals.t3_ex)}</td>
                    <td className="border border-slate-800 px-1 py-0.5 text-center">{fmt(report.totals.t3_tot)}</td>
                    <td className="border border-slate-800 px-1 py-0.5 text-center">{report.totals.t3_gr ?? '-'}</td>

                    <td className="border border-slate-800 px-1 py-0.5 text-center">{fmt(report.totals.ann_tot)}</td>
                    <td className="border border-slate-800 px-1 py-0.5 text-center">{report.totals.ann_max}</td>
                    <td className="border border-slate-800 px-1 py-0.5 text-center">{report.totals.ann_pct}</td>
                    <td className="border border-slate-800 px-1 py-0.5 text-center">{report.totals.ann_gr ?? '-'}</td>
                    <td className="border border-slate-800 px-1 py-0.5"></td>
                  </>
                ) : (
                  <>
                    <td className="border border-slate-800 px-1 py-0.5 text-center">
                      {fmt(selectedTerm === '1' ? report.totals.t1_ts : selectedTerm === '2' ? report.totals.t2_ts : report.totals.t3_ts)}
                    </td>
                    <td className="border border-slate-800 px-1 py-0.5 text-center">
                      {fmt(selectedTerm === '1' ? report.totals.t1_ex : selectedTerm === '2' ? report.totals.t2_ex : report.totals.t3_ex)}
                    </td>
                    <td className="border border-slate-800 px-1 py-0.5 text-center">
                      {fmt(selectedTerm === '1' ? report.totals.t1_tot : selectedTerm === '2' ? report.totals.t2_tot : report.totals.t3_tot)}
                    </td>
                    <td className="border border-slate-800 px-1 py-0.5 text-center">
                      {(selectedTerm === '1' ? report.totals.t1_gr : selectedTerm === '2' ? report.totals.t2_gr : report.totals.t3_gr) ?? '-'}
                    </td>
                  </>
                )}
              </tr>

              <tr className="font-bold">
                <td className="border border-slate-800 px-1.5 py-0.5 uppercase">PERCENTAGE</td>
                {isAllTerms ? (
                  <>
                    <td colSpan={4} className="border border-slate-800"></td>
                    <td colSpan={4} className="border border-slate-800 text-center">{report.totals.t1_pct}</td>
                    <td colSpan={4} className="border border-slate-800 text-center">{report.totals.t2_pct}</td>
                    <td colSpan={4} className="border border-slate-800 text-center">{report.totals.t3_pct}</td>
                    <td colSpan={4} className="border border-slate-800 text-center">{report.totals.ann_pct}</td>
                    <td className="border border-slate-800"></td>
                  </>
                ) : (
                  <>
                    <td className="border border-slate-800"></td>
                    <td className="border border-slate-800"></td>
                    <td className="border border-slate-800"></td>
                    <td colSpan={4} className="border border-slate-800 text-center">
                      {selectedTerm === '1' ? report.totals.t1_pct : selectedTerm === '2' ? report.totals.t2_pct : report.totals.t3_pct}
                    </td>
                  </>
                )}
              </tr>

              <tr className="font-bold">
                <td className="border border-slate-800 px-1.5 py-0.5 uppercase">POSITION</td>
                {isAllTerms ? (
                  <>
                    <td colSpan={4} className="border border-slate-800"></td>
                    <td colSpan={4} className="border border-slate-800 text-center">{report.totals.t1_pos}</td>
                    <td colSpan={4} className="border border-slate-800 text-center">{report.totals.t2_pos}</td>
                    <td colSpan={4} className="border border-slate-800 text-center">{report.totals.t3_pos}</td>
                    <td colSpan={4} className="border border-slate-800 text-center">{report.totals.ann_pos}</td>
                    <td className="border border-slate-800"></td>
                  </>
                ) : (
                  <>
                    <td className="border border-slate-800"></td>
                    <td className="border border-slate-800"></td>
                    <td className="border border-slate-800"></td>
                    <td colSpan={4} className="border border-slate-800 text-center">
                      {selectedTerm === '1' ? report.totals.t1_pos : selectedTerm === '2' ? report.totals.t2_pos : report.totals.t3_pos}
                    </td>
                  </>
                )}
              </tr>
            </tbody>
          </table>

          {/* Grading Scale (Official 7-band TTC Scale with Descriptor & Value) */}
          <table className="w-full border-collapse border-2 border-slate-900 text-[9px] mb-2">
            <tbody>
              <tr>
                <td rowSpan={4} className="border border-slate-800 px-2 py-1 font-bold text-center w-28 uppercase">
                  GRADING SCALE
                </td>
                <td className="border border-slate-800 px-1.5 py-0.5 font-semibold">Percentage</td>
                <td className="border border-slate-800 px-1.5 py-0.5 text-center">80-100</td>
                <td className="border border-slate-800 px-1.5 py-0.5 text-center">75-79</td>
                <td className="border border-slate-800 px-1.5 py-0.5 text-center">70-74</td>
                <td className="border border-slate-800 px-1.5 py-0.5 text-center">65-69</td>
                <td className="border border-slate-800 px-1.5 py-0.5 text-center">60-64</td>
                <td className="border border-slate-800 px-1.5 py-0.5 text-center">50-59</td>
                <td className="border border-slate-800 px-1.5 py-0.5 text-center">0-49</td>
              </tr>
              <tr className="font-bold">
                <td className="border border-slate-800 px-1.5 py-0.5 font-semibold">Grade</td>
                <td className="border border-slate-800 px-1.5 py-0.5 text-center">A</td>
                <td className="border border-slate-800 px-1.5 py-0.5 text-center">B</td>
                <td className="border border-slate-800 px-1.5 py-0.5 text-center">C</td>
                <td className="border border-slate-800 px-1.5 py-0.5 text-center">D</td>
                <td className="border border-slate-800 px-1.5 py-0.5 text-center">E</td>
                <td className="border border-slate-800 px-1.5 py-0.5 text-center">S</td>
                <td className="border border-slate-800 px-1.5 py-0.5 text-center">F</td>
              </tr>
              <tr>
                <td className="border border-slate-800 px-1.5 py-0.5 font-semibold">Descriptor</td>
                <td className="border border-slate-800 px-1.5 py-0.5 text-center">Excellent</td>
                <td className="border border-slate-800 px-1.5 py-0.5 text-center">Very good</td>
                <td className="border border-slate-800 px-1.5 py-0.5 text-center">Good</td>
                <td className="border border-slate-800 px-1.5 py-0.5 text-center">Satisfactory</td>
                <td className="border border-slate-800 px-1.5 py-0.5 text-center">Adequate</td>
                <td className="border border-slate-800 px-1.5 py-0.5 text-center">Minimum pass</td>
                <td className="border border-slate-800 px-1.5 py-0.5 text-center">Fail</td>
              </tr>
              <tr>
                <td className="border border-slate-800 px-1.5 py-0.5 font-semibold">Value</td>
                <td className="border border-slate-800 px-1.5 py-0.5 text-center">6</td>
                <td className="border border-slate-800 px-1.5 py-0.5 text-center">5</td>
                <td className="border border-slate-800 px-1.5 py-0.5 text-center">4</td>
                <td className="border border-slate-800 px-1.5 py-0.5 text-center">3</td>
                <td className="border border-slate-800 px-1.5 py-0.5 text-center">2</td>
                <td className="border border-slate-800 px-1.5 py-0.5 text-center">1</td>
                <td className="border border-slate-800 px-1.5 py-0.5 text-center">0</td>
              </tr>
            </tbody>
          </table>

          {/* Bottom Remarks & Signatures Box (matches Progressive Report photo) */}
          {!isAllTerms ? (
            <table className="w-full border-collapse border-2 border-slate-900 text-[10px] mb-2">
              <tbody>
                <tr>
                  <td className="border border-slate-800 px-2 py-2 font-semibold">
                    Class teacher&apos;s remarks and signature
                  </td>
                </tr>
                <tr>
                  <td className="border border-slate-800 px-2 py-2 font-semibold">
                    Parents Signature
                  </td>
                </tr>
                <tr>
                  <td className="border border-slate-800 px-2 py-5 font-semibold">
                    Principal stamp and Signature
                  </td>
                </tr>
              </tbody>
            </table>
          ) : (
            <div className="border border-slate-800 p-3 grid grid-cols-3 gap-4 text-[9px] mb-2">
            <div>
              <div className="font-bold uppercase mb-1">FIRST DECISION</div>
              {['Promoted', '2nd sitting', 'Repeated', 'Discontinued', 'Promoted elsewhere', 'Repeated elsewhere'].map((opt) => (
                <div key={opt} className="flex items-center gap-1.5 leading-tight">
                  <span>{report.first_decision === opt ? '☑' : '☐'}</span>
                  <span>{opt}</span>
                </div>
              ))}
            </div>

            <div>
              <div className="font-bold uppercase mb-1">FINAL DECISION</div>
              {['Promoted', 'Promoted after re-assessment', '2nd sitting', 'Advised to repeat', 'Discontinued'].map((opt) => (
                <div key={opt} className="flex items-center gap-1.5 leading-tight">
                  <span>{report.final_decision === opt ? '☑' : '☐'}</span>
                  <span>{opt}</span>
                </div>
              ))}
            </div>

            <div className="flex flex-col justify-between text-center">
              <div className="text-left">{report.date_str}</div>
              <div>
                <div className="font-bold mb-8">Headmaster</div>
                <div className="font-bold">{report.headmaster}</div>
              </div>
            </div>
          </div>
          )}

          <div className="text-[8px] text-slate-500">
            TTC SAVE — School Code: 221311 • Official Academic Management System
          </div>
        </div>
      )}
    </div>
  );
};
