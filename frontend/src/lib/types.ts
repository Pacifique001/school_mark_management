export type RoleCode = 
  | 'ADMIN' 
  | 'PRINCIPAL' 
  | 'DEAN_STUDIES' 
  | 'DEAN_DISCIPLINE' 
  | 'BURSAR' 
  | 'SECRETARY' 
  | 'TEACHER' 
  | 'STUDENT';

export interface User {
  id: string;
  username: string;
  email: string | null;
  phone?: string | null;
  full_name: string;
  avatar_url?: string | null;
  must_change_password?: boolean;
  is_active: boolean;
  roles: RoleCode[];
  permissions: string[];
  teacher_id?: string | null;
  student_id?: string | null;
}

export interface AuthResponse {
  user?: User;
  user_id?: string;
  username?: string;
  email?: string | null;
  phone?: string | null;
  full_name?: string;
  avatar_url?: string | null;
  roles?: RoleCode[];
  permissions?: string[];
  must_change_password?: boolean;
  access_token: string;
  refresh_token?: string;
  token_type: string;
  expires_in?: number;
  expires_in_minutes?: number;
}

export interface AcademicYear {
  id: string;
  code: string;
  start_date: string;
  end_date: string;
  is_current: boolean;
}

export interface Term {
  id: string;
  academic_year_id: string;
  term_number: number;
  name: string;
  start_date: string;
  end_date: string;
  is_current: boolean;
}

export interface AssessmentPeriod {
  id: string;
  term_id: string;
  code: string;
  name: string;
  kind: 'PERIODIC' | 'END_TERM_EXAM';
  sequence_order: number;
  is_locked: boolean;
}

export interface Level {
  id: string;
  code: string;
  name: string;
  sequence_order: number;
}

export interface Combination {
  id: string;
  code: string;
  name: string;
  description?: string;
  is_active: boolean;
}

export interface ClassSection {
  id: string;
  level_id: string;
  level_code: string;
  combination_id: string;
  combination_code: string;
  stream: string;
  display_name: string;
  academic_year_id: string;
  is_active: boolean;
}

export interface Subject {
  id: string;
  code: string;
  name: string | null;
  category: 'CORE' | 'SUBSIDIARY' | 'PRACTICE' | 'CO_CURRICULAR';
  is_examinable: boolean;
  is_active: boolean;
}

export interface TemplateColumn {
  id: string;
  subject_code: string;
  subject_name?: string | null;
  column_label: string;
  max_mark: number;
  entry_max?: number | null;
  weight: number;
  display_order: number;
  is_enabled: boolean;
}

export interface AssessmentTemplate {
  id: string;
  code: string;
  name: string;
  level_id: string;
  level_code: string;
  combination_id: string;
  combination_code: string;
  kind: 'PERIODIC' | 'END_TERM_EXAM';
  version: number;
  is_active: boolean;
  columns?: TemplateColumn[];
}

export interface SchoolSettings {
  school_code: string;
  school_name: string;
  current_academic_year: string;
  missing_marks_policy: 'BLOCK_RESULT' | 'ZERO' | 'EXCLUDE_FROM_DENOMINATOR';
  allow_per_student_selection_override: boolean;
  require_principal_approval: boolean;
  max_login_attempts: number;
  lockout_minutes: number;
  session_timeout_minutes: number;
  is_confirmed: boolean;
}
