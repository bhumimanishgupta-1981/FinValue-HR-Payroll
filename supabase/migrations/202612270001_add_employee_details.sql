-- Employee personal, statutory and bank details.
-- Access is restricted to authenticated HR admins; employees can read only their own record.
create table if not exists public.employee_personal_details (
  employee_id uuid primary key references public.employees(id) on delete cascade,
  father_name text not null default '',
  date_of_birth date,
  gender text not null default '',
  mobile text not null default '',
  email text not null default '',
  alternate_mobile text not null default '',
  current_address text not null default '',
  permanent_address text not null default '',
  emergency_contact_name text not null default '',
  emergency_contact_number text not null default '',
  blood_group text not null default '',
  updated_at timestamptz not null default now()
);
create table if not exists public.employee_statutory_details (
  employee_id uuid primary key references public.employees(id) on delete cascade,
  uan_number text not null default '',
  pf_member_id text not null default '',
  pf_applicable boolean not null default false,
  esic_ip_number text not null default '',
  esic_applicable boolean not null default false,
  pan_number text not null default '',
  aadhaar_last4 text not null default '',
  updated_at timestamptz not null default now(),
  constraint aadhaar_last4_format check (aadhaar_last4 = '' or aadhaar_last4 ~ '^[0-9]{4}$')
);
create table if not exists public.employee_bank_details (
  employee_id uuid primary key references public.employees(id) on delete cascade,
  account_holder_name text not null default '',
  bank_name text not null default '',
  account_number text not null default '',
  ifsc_code text not null default '',
  branch_name text not null default '',
  updated_at timestamptz not null default now()
);
alter table public.employee_personal_details enable row level security;
alter table public.employee_statutory_details enable row level security;
alter table public.employee_bank_details enable row level security;
revoke all on public.employee_personal_details, public.employee_statutory_details, public.employee_bank_details from anon, authenticated;
grant select, insert, update, delete on public.employee_personal_details, public.employee_statutory_details, public.employee_bank_details to authenticated;
create policy employee_personal_admin_all on public.employee_personal_details for all to authenticated using (public.current_user_role() = 'admin') with check (public.current_user_role() = 'admin');
create policy employee_personal_read_self on public.employee_personal_details for select to authenticated using (employee_id = public.current_employee_id());
create policy employee_statutory_admin_all on public.employee_statutory_details for all to authenticated using (public.current_user_role() = 'admin') with check (public.current_user_role() = 'admin');
create policy employee_statutory_read_self on public.employee_statutory_details for select to authenticated using (employee_id = public.current_employee_id());
create policy employee_bank_admin_all on public.employee_bank_details for all to authenticated using (public.current_user_role() = 'admin') with check (public.current_user_role() = 'admin');
create policy employee_bank_read_self on public.employee_bank_details for select to authenticated using (employee_id = public.current_employee_id());
