import React from 'react';
import {
  Clock,
  Send,
  Eye,
  RotateCcw,
  CheckCircle,
  CheckCheck,
  ShieldCheck,
  FileQuestion,
} from 'lucide-react';

interface AssessmentWorkflowBadgeProps {
  state: string;
  className?: string;
}

export const AssessmentWorkflowBadge: React.FC<AssessmentWorkflowBadgeProps> = ({
  state,
  className = "",
}) => {
  switch (state) {
    case 'NOT_ENTERED':
      return (
        <span className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-slate-100 text-slate-600 border border-slate-300 ${className}`}>
          <FileQuestion className="w-3.5 h-3.5" />
          <span>Not Entered</span>
        </span>
      );
    case 'DRAFT':
      return (
        <span className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-blue-50 text-blue-700 border border-blue-300 ${className}`}>
          <Clock className="w-3.5 h-3.5 text-blue-500" />
          <span>Draft Entry</span>
        </span>
      );
    case 'SUBMITTED':
      return (
        <span className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-amber-50 text-amber-700 border border-amber-300 ${className}`}>
          <Send className="w-3.5 h-3.5 text-amber-500" />
          <span>Submitted (Awaiting DOS)</span>
        </span>
      );
    case 'UNDER_REVIEW':
      return (
        <span className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-purple-50 text-purple-700 border border-purple-300 ${className}`}>
          <Eye className="w-3.5 h-3.5 text-purple-500" />
          <span>Under Review</span>
        </span>
      );
    case 'RETURNED':
      return (
        <span className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-red-50 text-red-700 border border-red-300 ${className}`}>
          <RotateCcw className="w-3.5 h-3.5 text-red-500" />
          <span>Returned to Teacher</span>
        </span>
      );
    case 'VERIFIED':
      return (
        <span className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-300 ${className}`}>
          <CheckCircle className="w-3.5 h-3.5 text-emerald-600" />
          <span>DOS Verified</span>
        </span>
      );
    case 'APPROVED':
      return (
        <span className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-teal-50 text-teal-800 border border-teal-300 ${className}`}>
          <CheckCheck className="w-3.5 h-3.5 text-teal-600" />
          <span>Principal Approved</span>
        </span>
      );
    case 'PUBLISHED':
      return (
        <span className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-800 text-white shadow-xs ${className}`}>
          <ShieldCheck className="w-3.5 h-3.5 text-emerald-200" />
          <span>Published Snapshot</span>
        </span>
      );
    default:
      return (
        <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-slate-100 text-slate-800 ${className}`}>
          {state}
        </span>
      );
  }
};
