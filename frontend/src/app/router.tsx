import React from 'react';
import { createBrowserRouter, Navigate } from 'react-router-dom';
import { AppLayout } from '@/components/layout/AppLayout';
import { LoginPage } from '@/features/auth/LoginPage';
import { ForgotPasswordPage } from '@/features/auth/ForgotPasswordPage';
import { ResetPasswordPage } from '@/features/auth/ResetPasswordPage';
import { ForceChangePasswordPage } from '@/features/auth/ForceChangePasswordPage';
import { ProfilePage } from '@/features/profile/ProfilePage';
import { DashboardPage } from '@/features/dashboard/DashboardPage';
import { AcademicSetupPage } from '@/features/academic/AcademicSetupPage';
import { TemplateListPage } from '@/features/templates/TemplateListPage';
import { SettingsPage } from '@/features/settings/SettingsPage';
import { StudentListPage } from '@/features/students/StudentListPage';
import { TeachersPage } from '@/features/teachers/TeachersPage';
import { MarksEntryPage } from '@/features/marks/MarksEntryPage';
import { SelectionPage } from '@/features/selection/SelectionPage';
import { TermResultsPage } from '@/features/results/TermResultsPage';
import { ReportCardViewerPage } from '@/features/reports/ReportCardViewerPage';
import { AnalyticsPage } from '@/features/analytics/AnalyticsPage';
import { SubmittedMarksPage } from '@/features/workflow/SubmittedMarksPage';
import { useAuth } from '@/features/auth/AuthContext';

const ProtectedRoute = ({ children, allowMustChange = false }: { children: React.ReactNode; allowMustChange?: boolean }) => {
  const { user, isAuthenticated, isLoading } = useAuth();
  if (isLoading) {
    return <div className="p-8 text-center text-slate-500">Loading session...</div>;
  }
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }
  if (user?.must_change_password && !allowMustChange) {
    return <Navigate to="/force-change-password" replace />;
  }
  return <>{children}</>;
};

export const router = createBrowserRouter([
  {
    path: '/login',
    element: <LoginPage />,
  },
  {
    path: '/forgot-password',
    element: <ForgotPasswordPage />,
  },
  {
    path: '/reset-password',
    element: <ResetPasswordPage />,
  },
  {
    path: '/force-change-password',
    element: (
      <ProtectedRoute allowMustChange>
        <ForceChangePasswordPage />
      </ProtectedRoute>
    ),
  },
  {
    path: '/',
    element: (
      <ProtectedRoute>
        <AppLayout />
      </ProtectedRoute>
    ),
    children: [
      {
        index: true,
        element: <Navigate to="/dashboard" replace />,
      },
      {
        path: 'dashboard',
        element: <DashboardPage />,
      },
      {
        path: 'profile',
        element: <ProfilePage />,
      },
      {
        path: 'academic',
        element: <AcademicSetupPage />,
      },
      {
        path: 'templates',
        element: <TemplateListPage />,
      },
      {
        path: 'settings',
        element: <SettingsPage />,
      },
      {
        path: 'students',
        element: <StudentListPage />,
      },
      {
        path: 'teachers',
        element: <TeachersPage />,
      },
      {
        path: 'marks',
        element: <MarksEntryPage />,
      },
      {
        path: 'selections',
        element: <SelectionPage />,
      },
      {
        path: 'results',
        element: <TermResultsPage />,
      },
      {
        path: 'reports',
        element: <ReportCardViewerPage />,
      },
      {
        path: 'analytics',
        element: <AnalyticsPage />,
      },
      {
        path: 'submitted-marks',
        element: <SubmittedMarksPage />,
      },
      {
        path: '*',
        element: (
          <div className="p-12 text-center">
            <h2 className="text-xl font-bold text-slate-800">Module Under Construction</h2>
            <p className="text-sm text-slate-500 mt-1">This module will be activated in the upcoming phase.</p>
          </div>
        ),
      },
    ],
  },
]);
