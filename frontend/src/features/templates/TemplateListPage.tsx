import React, { useState } from 'react';
import { PageHeader } from '@/components/common/PageHeader';
import { Layers, CheckCircle2, ChevronRight, Calculator, AlertTriangle } from 'lucide-react';

interface TemplateItem {
  id: string;
  code: string;
  name: string;
  level: string;
  combination: string;
  columnsCount: number;
  pr1Sum: number;
  pr3Sum: number;
  hasOverrides: boolean;
  notes?: string;
}

export const TemplateListPage: React.FC = () => {
  const [selectedTemplate, setSelectedTemplate] = useState<string | null>('TPL_Y1_MSE_PR');

  const templates: TemplateItem[] = [
    { id: 'TPL_Y1_MSE_PR', code: 'Y1-MSE-PR', name: 'Year 1 MSE Periodic Template', level: 'Year 1', combination: 'MSE', columnsCount: 16, pr1Sum: 490, pr3Sum: 485, hasOverrides: true, notes: 'TMP Set 20 in PR1/PR2, 15 in PR3. Legacy sheet header says /450 or /480 but true sum is 490/485.' },
    { id: 'TPL_Y1_ECDLPE_PR', code: 'Y1-ECDLPE-PR', name: 'Year 1 ECDLPE Periodic Template', level: 'Year 1', combination: 'ECDLPE', columnsCount: 14, pr1Sum: 420, pr3Sum: 420, hasOverrides: false },
    { id: 'TPL_Y1_SSLE_PR', code: 'Y1-SSLE-PR', name: 'Year 1 SSLE Periodic Template', level: 'Year 1', combination: 'SSLE', columnsCount: 15, pr1Sum: 460, pr3Sum: 460, hasOverrides: false },
    { id: 'TPL_Y2_SME_PR', code: 'Y2-SME-PR', name: 'Year 2 SME Periodic Template', level: 'Year 2', combination: 'SME', columnsCount: 12, pr1Sum: 380, pr3Sum: 380, hasOverrides: false },
    { id: 'TPL_Y3_SME_PR', code: 'Y3-SME-PR', name: 'Year 3 SME Periodic Template', level: 'Year 3', combination: 'SME', columnsCount: 12, pr1Sum: 380, pr3Sum: 380, hasOverrides: false },
    { id: 'TPL_Y2_SSE_PR', code: 'Y2-SSE-PR', name: 'Year 2 SSE Periodic Template', level: 'Year 2', combination: 'SSE', columnsCount: 13, pr1Sum: 410, pr3Sum: 410, hasOverrides: false },
    { id: 'TPL_Y3_SSE_PR', code: 'Y3-SSE-PR', name: 'Year 3 SSE Periodic Template', level: 'Year 3', combination: 'SSE', columnsCount: 13, pr1Sum: 410, pr3Sum: 410, hasOverrides: false },
    { id: 'TPL_Y2_LE_PR', code: 'Y2-LE-PR', name: 'Year 2 LE Periodic Template', level: 'Year 2', combination: 'LE', columnsCount: 11, pr1Sum: 350, pr3Sum: 350, hasOverrides: false },
    { id: 'TPL_Y3_LE_PR', code: 'Y3-LE-PR', name: 'Year 3 LE Periodic Template', level: 'Year 3', combination: 'LE', columnsCount: 11, pr1Sum: 350, pr3Sum: 350, hasOverrides: false },
    { id: 'TPL_Y2_ECLPE_PR', code: 'Y2-ECLPE-PR', name: 'Year 2 ECLPE Periodic Template', level: 'Year 2', combination: 'ECLPE', columnsCount: 14, pr1Sum: 440, pr3Sum: 450, hasOverrides: true, notes: 'FOE max mark 50 in PR1, 60 in PR2/PR3.' },
    { id: 'TPL_Y3_ECLPE_PR', code: 'Y3-ECLPE-PR', name: 'Year 3 ECLPE Periodic Template', level: 'Year 3', combination: 'ECLPE', columnsCount: 14, pr1Sum: 440, pr3Sum: 440, hasOverrides: false },
  ];

  const y1MseColumns = [
    { subject: 'MAT', label: 'MAT', max: 70, entryMax: null },
    { subject: 'PHY', label: 'PHY', max: 70, entryMax: null },
    { subject: 'CHE', label: 'CHE', max: 70, entryMax: null },
    { subject: 'BIO', label: 'BIO', max: 70, entryMax: 30, note: 'Scaled from /30 entry' },
    { subject: 'ENG', label: 'ENG', max: 20, entryMax: null },
    { subject: 'KIN', label: 'KIN', max: 20, entryMax: null },
    { subject: 'FRE', label: 'FRE', max: 20, entryMax: null },
    { subject: 'ICT', label: 'ICT', max: 20, entryMax: null },
    { subject: 'ENT', label: 'ENT', max: 10, entryMax: null },
    { subject: 'GS', label: 'GS', max: 10, entryMax: null },
    { subject: 'FOE', label: 'FOE', max: 50, entryMax: null },
    { subject: 'ECE', label: 'ECE', max: 10, entryMax: null },
    { subject: 'SET', label: 'SET', max: 10, entryMax: null },
    { subject: 'SMT', label: 'SMT', max: 10, entryMax: null },
    { subject: 'TMP', label: 'TMP Math', max: 10, entryMax: null },
    { subject: 'TMP Set', label: 'TMP Set', max: 20, entryMax: null, note: 'Override: 15 in PR3' },
  ];

  return (
    <div>
      <PageHeader
        title="Assessment Templates"
        description="Dynamic subject columns, max marks, scale conversions, and periodic overrides."
      />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Templates List */}
        <div className="lg:col-span-1 space-y-2">
          <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">
            Configured Templates (11)
          </div>
          {templates.map((tpl) => {
            const isSelected = selectedTemplate === tpl.id;
            return (
              <div
                key={tpl.id}
                onClick={() => setSelectedTemplate(tpl.id)}
                className={`p-3.5 rounded-xl border cursor-pointer transition-all ${
                  isSelected
                    ? 'bg-emerald-50/70 border-emerald-500 shadow-xs'
                    : 'bg-white border-slate-200 hover:border-slate-300 hover:bg-slate-50/50'
                }`}
              >
                <div className="flex items-center justify-between">
                  <div className="font-bold text-sm text-slate-900">{tpl.code}</div>
                  <ChevronRight className={`w-4 h-4 ${isSelected ? 'text-emerald-600' : 'text-slate-400'}`} />
                </div>
                <div className="text-xs text-slate-600 mt-0.5">{tpl.name}</div>
                <div className="flex items-center gap-2 mt-2 text-xs">
                  <span className="font-semibold text-slate-700">{tpl.columnsCount} columns</span>
                  <span className="text-slate-300">•</span>
                  <span className="font-mono text-emerald-700 font-semibold">PR1: /{tpl.pr1Sum}</span>
                  {tpl.hasOverrides && (
                    <>
                      <span className="text-slate-300">•</span>
                      <span className="px-1.5 py-0.2 rounded bg-amber-100 text-amber-800 text-[10px] font-semibold">
                        Override
                      </span>
                    </>
                  )}
                </div>
              </div>
            );
          })}
        </div>

        {/* Selected Template Detail View */}
        <div className="lg:col-span-2">
          <div className="bg-white rounded-xl shadow-xs border border-slate-200 overflow-hidden">
            <div className="p-5 border-b border-slate-200 bg-slate-50 flex items-center justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <Layers className="w-5 h-5 text-emerald-700" />
                  <h3 className="font-bold text-slate-900 text-base">Year 1 MSE Periodic Template</h3>
                </div>
                <div className="text-xs text-slate-500 mt-1">Combination: MSE | Level: Year 1 | 16 Subject Columns</div>
              </div>
              <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200 flex items-center gap-1">
                <CheckCircle2 className="w-3.5 h-3.5" />
                Active
              </span>
            </div>

            {/* Inferred vs Dynamic Denominator Callout */}
            <div className="m-5 p-3.5 rounded-lg bg-amber-50 border border-amber-200 text-amber-900 text-xs flex items-start gap-2.5">
              <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
              <div>
                <span className="font-bold">Calculated Dynamic Denominators:</span> In PR1/PR2, the sum of enabled max marks is <span className="font-mono font-bold">490</span>. In PR3, due to the TMP Set override (15), the sum is <span className="font-mono font-bold">485</span>. Header labels in legacy sheets claiming /450 or /480 are safely ignored by the calculation engine.
              </div>
            </div>

            <div className="p-5 overflow-x-auto">
              <table className="w-full text-left text-sm border-collapse">
                <thead>
                  <tr className="border-b border-slate-200 text-slate-500 uppercase text-xs">
                    <th className="py-2.5 px-3 font-semibold">Subject</th>
                    <th className="py-2.5 px-3 font-semibold">Column Label</th>
                    <th className="py-2.5 px-3 font-semibold text-right">Max Mark</th>
                    <th className="py-2.5 px-3 font-semibold text-right">Entry Scale</th>
                    <th className="py-2.5 px-3 font-semibold">Special Rules</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 font-mono text-sm text-slate-800">
                  {y1MseColumns.map((col, idx) => (
                    <tr key={idx} className="hover:bg-slate-50">
                      <td className="py-2 px-3 font-bold text-slate-900">{col.subject}</td>
                      <td className="py-2 px-3">{col.label}</td>
                      <td className="py-2 px-3 text-right font-bold text-emerald-800">{col.max}</td>
                      <td className="py-2 px-3 text-right text-slate-500">
                        {col.entryMax ? `/${col.entryMax}` : '—'}
                      </td>
                      <td className="py-2 px-3 font-sans text-xs text-slate-500">
                        {col.note ? (
                          <span className="px-2 py-0.5 rounded-md bg-amber-50 text-amber-700 border border-amber-200">
                            {col.note}
                          </span>
                        ) : (
                          'Standard'
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
                <tfoot>
                  <tr className="bg-slate-50 font-bold border-t border-slate-200">
                    <td className="py-3 px-3 font-sans text-slate-700">Dynamic Total</td>
                    <td className="py-3 px-3 text-xs text-slate-500 font-sans">PR1 / PR2</td>
                    <td className="py-3 px-3 text-right font-mono text-emerald-800 text-base">/ 490</td>
                    <td className="py-3 px-3 text-right font-mono text-xs text-slate-500">PR3: / 485</td>
                    <td className="py-3 px-3 text-xs text-emerald-700 font-sans flex items-center gap-1">
                      <Calculator className="w-3.5 h-3.5" />
                      Dynamic sum
                    </td>
                  </tr>
                </tfoot>
              </table>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
