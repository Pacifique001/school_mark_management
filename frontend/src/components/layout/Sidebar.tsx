import React from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import { useAuth } from '@/features/auth/AuthContext';
import {
  GraduationCap,
  LayoutDashboard,
  Calendar,
  Layers,
  Users,
  UserCheck,
  FileSpreadsheet,
  CheckSquare,
  ClipboardCheck,
  BarChart3,
  Award,
  FileText,
  Settings,
  ShieldAlert,
} from 'lucide-react';

export const Sidebar: React.FC = () => {
  const { user, hasPermission } = useAuth();
  const location = useLocation();
  const isSubmittedMarksTab = location.pathname === '/dashboard' && location.search.includes('tab=submitted-marks');

  const navItems = [
    {
      to: '/dashboard',
      label: 'Dashboard',
      icon: LayoutDashboard,
      visible: true,
    },
    {
      to: '/academic',
      label: 'Academic Structure',
      icon: Calendar,
      visible: hasPermission('acad.config'),
    },
    {
      to: '/templates',
      label: 'Assessment Templates',
      icon: Layers,
      visible: hasPermission('templates.manage'),
    },
    {
      to: '/students',
      label: 'Students & Rosters',
      icon: Users,
      visible: hasPermission('students.manage') || user?.roles.includes('SECRETARY'),
    },
    {
      to: '/teachers',
      label: 'Teachers & Courses',
      icon: UserCheck,
      visible: hasPermission('teachers.assign') || hasPermission('users.manage'),
    },
    {
      to: '/marks',
      label: 'Marks Entry',
      icon: FileSpreadsheet,
      visible:
        (hasPermission('marks.enter') || user?.roles.includes('ADMIN')) &&
        !(user?.roles.includes('DEAN_STUDIES') && !user?.roles.includes('ADMIN') && !user?.roles.includes('TEACHER')),
    },
    {
      to: '/dashboard?tab=submitted-marks',
      label: 'Submitted Marks',
      icon: ClipboardCheck,
      visible:
        hasPermission('assessments.verify') ||
        user?.roles.includes('DEAN_STUDIES') ||
        user?.roles.includes('PRINCIPAL') ||
        user?.roles.includes('ADMIN'),
    },
    {
      to: '/analytics',
      label: 'Analytics',
      icon: BarChart3,
      visible:
        user?.roles.includes('DEAN_STUDIES') ||
        user?.roles.includes('PRINCIPAL') ||
        user?.roles.includes('ADMIN'),
    },
    {
      to: '/selections',
      label: 'Mark Selections',
      icon: CheckSquare,
      visible:
        (hasPermission('selection.submit') || user?.roles.includes('ADMIN')) &&
        !(user?.roles.includes('DEAN_STUDIES') && !user?.roles.includes('ADMIN') && !user?.roles.includes('TEACHER')),
    },
    {
      to: '/results',
      label: 'Term Results',
      icon: Award,
      visible: hasPermission('results.run') || hasPermission('results.approve') || hasPermission('results.publish'),
    },
    {
      to: '/reports',
      label: 'Report Cards',
      icon: FileText,
      visible:
        hasPermission('reports.generate') ||
        hasPermission('reports.view_own') ||
        user?.roles.includes('TEACHER') ||
        user?.roles.includes('DEAN_STUDIES'),
    },
    {
      to: '/profile',
      label: 'My Profile',
      icon: Users,
      visible: true,
    },
    {
      to: '/settings',
      label: 'System Settings',
      icon: Settings,
      visible:
        hasPermission('settings.edit') ||
        user?.roles.includes('ADMIN') ||
        user?.roles.includes('PRINCIPAL'),
    },
    {
      to: '/audit',
      label: 'Audit Logs',
      icon: ShieldAlert,
      visible:
        hasPermission('audit.view') ||
        user?.roles.includes('ADMIN') ||
        user?.roles.includes('PRINCIPAL'),
    },
  ];

  return (
    <aside className="w-64 bg-slate-900 text-slate-200 flex flex-col shrink-0 min-h-screen print:hidden">
      {/* Brand Header */}
      <div className="p-4 border-b border-slate-800 flex items-center gap-3">
        <div className="w-10 h-10 rounded-lg bg-emerald-600 flex items-center justify-center text-white font-bold shadow-md">
          <GraduationCap className="w-6 h-6" />
        </div>
        <div>
          <div className="font-bold text-white text-base leading-tight">TTC SAVE</div>
          <div className="text-xs text-emerald-400 font-mono">Code: 221311</div>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        {navItems
          .filter((item) => item.visible)
          .map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) => {
                  const active =
                    item.to === '/dashboard?tab=submitted-marks'
                      ? isSubmittedMarksTab
                      : item.to === '/dashboard'
                      ? isActive && !isSubmittedMarksTab
                      : isActive;
                  return `flex items-center gap-3 px-3 py-2.5 rounded-md text-sm font-medium transition-colors ${
                    active
                      ? 'bg-emerald-700 text-white shadow-xs'
                      : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                  }`;
                }}
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
      </nav>

      {/* Footer info */}
      <div className="p-4 border-t border-slate-800 text-xs text-slate-400">
        <div>Academic Year: <span className="text-slate-200 font-semibold">2026/2027</span></div>
        <div className="text-slate-500 mt-1">Years 1–3 System v0.1.0</div>
      </div>
    </aside>
  );
};
