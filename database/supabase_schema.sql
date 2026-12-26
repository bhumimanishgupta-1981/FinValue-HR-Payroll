-- FinValue HR & Payroll: shared PostgreSQL schema for Supabase
-- Run in Supabase Dashboard > SQL Editor. Enable RLS before using real employee data.
create extension if not exists pgcrypto;

create table if not exists public.departments (
  id uuid primary key default gen_random_uuid(),
  name text not null unique,
  is_active boolean not null default true,
  created_at timestamptz not null default now()
);

create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  full_name text not null default '',
  role text not null default 'employee' check (role in ('admin','employee')),
  employee_id uuid,
  created_at timestamptz not null default now()
);

create table if not exists public.employees (
  id uuid primary key default gen_random_uuid(),
  employee_code text not null unique,
  full_name text not null,
  date_of_joining date not null,
  date_of_exit date,
  department_id uuid references public.departments(id),
  designation text not null default '',
  monthly_gross numeric(12,2) not null check (monthly_gross >= 0),
  bank_account text,
  ifsc text,
  status text not null default 'active' check (status in ('active','inactive')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
alter table public.profiles drop constraint if exists profiles_employee_id_fkey;
alter table public.profiles add constraint profiles_employee_id_fkey
  foreign key (employee_id) references public.employees(id) on delete set null;

create table if not exists public.attendance (
  id uuid primary key default gen_random_uuid(),
  employee_id uuid not null references public.employees(id) on delete cascade,
  attendance_date date not null,
  status text not null check (status in ('present','absent','paid_leave','weekly_off','holiday')),
  remarks text not null default '',
  marked_by uuid references auth.users(id),
  created_at timestamptz not null default now(),
  unique(employee_id, attendance_date)
);

create table if not exists public.payroll_runs (
  id uuid primary key default gen_random_uuid(),
  payroll_month date not null unique,
  status text not null default 'draft' check (status in ('draft','processed','locked')),
  processed_by uuid references auth.users(id),
  processed_at timestamptz,
  created_at timestamptz not null default now()
);

create table if not exists public.payroll_items (
  id uuid primary key default gen_random_uuid(),
  payroll_run_id uuid not null references public.payroll_runs(id) on delete cascade,
  employee_id uuid not null references public.employees(id),
  gross numeric(12,2) not null default 0,
  employee_pf numeric(12,2) not null default 0,
  employer_pf numeric(12,2) not null default 0,
  employee_esic numeric(12,2) not null default 0,
  employer_esic numeric(12,2) not null default 0,
  other_deductions numeric(12,2) not null default 0,
  net_pay numeric(12,2) not null default 0,
  payslip_path text,
  created_at timestamptz not null default now(),
  unique(payroll_run_id, employee_id)
);

create index if not exists idx_employees_status on public.employees(status);
create index if not exists idx_attendance_date on public.attendance(attendance_date);
create index if not exists idx_attendance_employee on public.attendance(employee_id);
create index if not exists idx_payroll_items_employee on public.payroll_items(employee_id);

create or replace function public.current_user_role()
returns text language sql stable security definer set search_path = public
as $$ select role from public.profiles where id = auth.uid() $$;

create or replace function public.current_employee_id()
returns uuid language sql stable security definer set search_path = public
as $$ select employee_id from public.profiles where id = auth.uid() $$;

alter table public.departments enable row level security;
alter table public.profiles enable row level security;
alter table public.employees enable row level security;
alter table public.attendance enable row level security;
alter table public.payroll_runs enable row level security;
alter table public.payroll_items enable row level security;

-- Departments are visible to signed-in users; only admins maintain them.
drop policy if exists "departments_read_authenticated" on public.departments;
create policy "departments_read_authenticated" on public.departments for select to authenticated using (true);
drop policy if exists "departments_admin_write" on public.departments;
create policy "departments_admin_write" on public.departments for all to authenticated
  using (public.current_user_role() = 'admin') with check (public.current_user_role() = 'admin');

-- Users can read their own profile. Admins can read and manage all profiles.
drop policy if exists "profiles_read_self_or_admin" on public.profiles;
create policy "profiles_read_self_or_admin" on public.profiles for select to authenticated
  using (id = auth.uid() or public.current_user_role() = 'admin');
drop policy if exists "profiles_admin_write" on public.profiles;
create policy "profiles_admin_write" on public.profiles for all to authenticated
  using (public.current_user_role() = 'admin') with check (public.current_user_role() = 'admin');

-- Admins see/manage all employee records. Employees see only their own linked record.
drop policy if exists "employees_read_admin_or_self" on public.employees;
create policy "employees_read_admin_or_self" on public.employees for select to authenticated
  using (public.current_user_role() = 'admin' or id = public.current_employee_id());
drop policy if exists "employees_admin_write" on public.employees;
create policy "employees_admin_write" on public.employees for all to authenticated
  using (public.current_user_role() = 'admin') with check (public.current_user_role() = 'admin');

-- Admins manage attendance; employees can read only their own attendance.
drop policy if exists "attendance_read_admin_or_self" on public.attendance;
create policy "attendance_read_admin_or_self" on public.attendance for select to authenticated
  using (public.current_user_role() = 'admin' or employee_id = public.current_employee_id());
drop policy if exists "attendance_admin_write" on public.attendance;
create policy "attendance_admin_write" on public.attendance for all to authenticated
  using (public.current_user_role() = 'admin') with check (public.current_user_role() = 'admin');

-- Payroll runs are admin-only. Employees can read only their own payslip rows.
drop policy if exists "payroll_runs_admin_only" on public.payroll_runs;
create policy "payroll_runs_admin_only" on public.payroll_runs for all to authenticated
  using (public.current_user_role() = 'admin') with check (public.current_user_role() = 'admin');
drop policy if exists "payroll_items_read_admin_or_self" on public.payroll_items;
create policy "payroll_items_read_admin_or_self" on public.payroll_items for select to authenticated
  using (public.current_user_role() = 'admin' or employee_id = public.current_employee_id());
drop policy if exists "payroll_items_admin_write" on public.payroll_items;
create policy "payroll_items_admin_write" on public.payroll_items for all to authenticated
  using (public.current_user_role() = 'admin') with check (public.current_user_role() = 'admin');

insert into public.departments(name) values
 ('HR Operations'),('Finance'),('Accounts'),('Operations'),('Technology'),('Sales'),('Administration'),('Other')
on conflict (name) do nothing;
