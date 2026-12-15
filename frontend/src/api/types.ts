export type Role =
  | "shg_member" | "shg_leader" | "crp" | "bank_officer" | "gp_officer" | "block_officer" | "admin";
export type Lang = "mr" | "en";

export type Me = {
  id: string;
  name: string;
  role: Role;
  language: Lang;
  mobile_masked: string;
  consent_at: string | null;
  login_method: "otp" | "password";
  scopes: { scope_type: string; scope_id: string }[];
};

export type TokenOut = { access_token: string; refresh_token: string; user: Me };
export type OtpRequestOut = { sent: boolean; expires_in: number; demo_otp: string | null };
export type DemoInfo = { otp: string; password: string; accounts: { role: Role; mobile: string }[] };

export type Page<T> = { items: T[]; total: number; page: number; size: number };

export type Gp = { id: string; taluka_id: string; code: string; name_en: string; name_mr: string };

export type RepaymentStatus = "regular" | "irregular" | "overdue" | "none";
export type ShgRole = "president" | "secretary" | "treasurer" | "member";

export type Shg = {
  id: string;
  gp_id: string;
  gp_name_mr: string;
  gp_name_en: string;
  name: string;
  village: string;
  formation_date: string | null;
  vo_name: string | null;
  clf_name: string | null;
  bank_account_masked: string | null;
  total_savings: number; // paise
  existing_loan_outstanding: number; // paise
  repayment_status: RepaymentStatus | null;
  umed_code: string | null;
  assigned_crp_id: string | null;
  member_count: number;
  plan_count: number;
  active_business_count: number;
};

export type Member = {
  id: string;
  shg_id: string;
  name: string;
  age: number | null;
  education: string | null;
  skills: string[];
  experience: string | null;
  role_in_shg: ShgRole;
  mobile_masked: string | null;
  has_login: boolean;
  consent_at: string | null;
};

export type TemplateCategory =
  | "food_processing" | "livestock" | "agri_allied" | "manufacturing" | "textiles" | "services";
export type Difficulty = "easy" | "medium" | "hard";

export type TemplateCard = {
  id: string;
  code: string;
  category: TemplateCategory;
  name_en: string;
  name_mr: string;
  description_en: string | null;
  description_mr: string | null;
  difficulty: Difficulty;
  is_active: boolean;
  version: number;
  typical_investment: number; // paise
  typical_monthly_profit: number | null; // paise, avg over 3 years
};

type Bi = { name_mr: string; name_en: string };
export type TemplateDefaults = {
  unit_mr: string;
  unit_en: string;
  capital_items: (Bi & { kind: string; qty: number; rate: number })[];
  raw_materials: (Bi & { unit_mr: string; unit_en: string; qty_per_unit: number; rate: number })[];
  packaging_per_unit: number;
  fixed_costs: (Bi & { key: string; monthly: number })[];
  units_per_day: number;
  working_days: number;
  market_price: number;
  target_margin: number;
  seasonal_factors: number[];
  working_capital_months: number;
};

export type TemplateDetail = TemplateCard & {
  defaults: TemplateDefaults;
  licences: (Bi & { authority: string | null; cost: number })[];
  risks: { risk_mr: string; risk_en: string; solution_mr: string; solution_en: string }[];
  market_tips_mr: string | null;
  market_tips_en: string | null;
};

// ---- Business plans (Task 5) — all money in paise ----
export type PlanStatus =
  | "draft" | "submitted" | "returned" | "crp_approved" | "sent_to_bank" | "bank_review"
  | "bank_query" | "sanctioned" | "rejected" | "disbursed" | "active" | "closed";
export type Viability = "green" | "yellow" | "red";
export type CapitalKind = "machinery" | "setup" | "licence" | "other";
export type FixedKey = "electricity" | "rent" | "wages" | "transport" | "maintenance" | "other";

export type CapitalItem = Bi & { kind: CapitalKind; qty: number; rate: number };
export type RawMaterial = Bi & { unit_mr: string; unit_en: string; qty_per_unit: number; rate: number };
export type FixedCost = Bi & { key: FixedKey; monthly: number };
export type Loan = { amount: number; annual_rate: number; tenure_months: number };
export type PlanMember = { shg_member_id: string; role_in_business: string | null; monthly_wage: number };

export type PlanData = {
  details: {
    title: string; products: string | null; place: string | null; start_month: string; members: PlanMember[];
    applicant_type: ApplicantType; unit_status: UnitStatus;
  };
  capital: { items: CapitalItem[] };
  running: { raw_materials: RawMaterial[]; packaging_per_unit: number; fixed_costs: FixedCost[] };
  production: {
    unit_mr: string; unit_en: string; units_per_day: number; working_days: number;
    capacity_utilisation: number[]; seasonal_factors: number[]; market_price: number;
    target_margin: number; selling_price: number; working_capital_months: number;
  };
  funding: { own_contribution: number; shg_loan: Loan; bank_loan: Loan; subsidy: number };
  market: { buyers: Buyer[]; selling_plan: string | null; competition: string | null; tips: string | null };
  risks: { items: RiskItem[] };
  licences: { items: LicenceItem[] };
};

export type ApplicantType = "shg" | "individual_woman" | "group";
export type UnitStatus = "new" | "existing";
export const BUYERS = [
  "weekly_market", "local_shops", "hotels", "institutions", "door_to_door", "wholesalers", "exhibitions", "online", "other",
] as const;
export type Buyer = (typeof BUYERS)[number];
export type RiskItem = { risk_mr: string; risk_en: string; solution_mr: string; solution_en: string; checked: boolean };
export type LicenceStatus = "needed" | "applied" | "have";
export type LicenceItem = { name_mr: string; name_en: string; authority: string | null; cost: number; status: LicenceStatus };

export type SchemeResult = "eligible" | "maybe" | "not_eligible";
export type SchemeMsg = { code: string; params: Record<string, unknown>; message_en: string; message_mr: string };
export type SchemeMatch = {
  scheme_id: string; code: string; name_mr: string; name_en: string;
  description_mr: string | null; description_en: string | null; official_url: string | null;
  result: SchemeResult; reasons: SchemeMsg[]; notes: SchemeMsg[]; subsidy_amount: number;
  documents: { name_mr: string; name_en: string }[]; applied: boolean;
};

export type MonthRow = {
  month: number; ym: string; units: number; revenue: number; running_cost: number;
  depreciation: number; interest: number; principal: number; net_profit: number;
};
export type YearRow = {
  year: number; units: number; revenue: number; running_cost: number; depreciation: number;
  interest: number; net_profit: number;
};
export type ScheduleRow = { month: number; opening: number; interest: number; principal: number; emi: number; closing: number };

export type PlanResults = {
  total_capital_cost: number; capital_by_kind: Record<string, number>; working_capital: number;
  total_project_cost: number; variable_cost_per_unit: number; fixed_monthly_costs: number;
  member_wages: number; units_per_month_y1: number; monthly_running_cost_y1: number;
  cost_per_unit: number; suggested_price: number; selling_price: number; market_price: number;
  monthly_revenue_y1: number; monthly_depreciation: number; emi_bank: number; emi_shg: number;
  avg_monthly_net_profit: number; payback_months: number | null; breakeven_units_per_month: number | null;
  avg_dscr: number | null; means_of_finance: number; funding_gap: number;
  income_per_member: { shg_member_id: string; monthly: number }[]; profit_share_per_member: number | null;
  months: MonthRow[]; years: YearRow[]; repayment_schedule: ScheduleRow[]; repayment_schedule_shg: ScheduleRow[];
};

export type ViabilityItem = { code: string; params: Record<string, number>; message_en: string; message_mr: string };
export type ViabilityDetail = { level: Viability; reasons: ViabilityItem[]; suggestions: ViabilityItem[] };

export type PlanCard = {
  id: string; plan_no: string; title: string; status: PlanStatus; viability: Viability | null;
  shg_id: string; shg_name: string; gp_name_mr: string; gp_name_en: string; template_code: string | null;
  total_project_cost: number | null; avg_monthly_profit: number | null; loan_amount: number | null;
  updated_at: string;
};
export type PlanAction =
  | "submit" | "return" | "approve" | "send_to_bank" | "start_review" | "raise_query" | "answer_query"
  | "sanction" | "reject" | "disburse";
export type PlanOut = PlanCard & {
  template_id: string | null; version_no: number; locked: boolean; editable: boolean;
  data: PlanData; results: PlanResults; viability_detail: ViabilityDetail | null;
  actions: PlanAction[]; current_version_no: number | null; bank_branch_id: string | null;
  sanctioned_amount: number | null; sanctioned_on: string | null; disbursed_amount: number | null; disbursed_on: string | null;
};
export type PlanEvent = {
  id: string; from_status: PlanStatus | null; to_status: PlanStatus; actor_name: string; actor_role: Role;
  remark: string | null; amount: number | null; event_at: string;
};
export type PlanComment = {
  id: string; step_key: string | null; body: string; author_name: string; author_role: Role;
  version_no: number; resolved: boolean; created_at: string;
};
export type VersionCard = {
  version_no: number; locked: boolean; created_at: string; created_by_name: string | null;
  viability: Viability | null; total_project_cost: number | null; current: boolean;
};
export type AppNotification = {
  id: string; type: string; title_mr: string; title_en: string; link: string | null; read_at: string | null; created_at: string;
};
export type Branch = { id: string; bank_name: string; branch_name: string; ifsc: string; gp_ids: string[] };
export type CalcOut = { results: PlanResults; viability: ViabilityDetail };

// ---------- M11 plan vs actual ----------
export type ActualRow = {
  month: string; planned_revenue: number | null; actual_revenue: number; planned_profit: number | null;
  actual_profit: number; actual_expenses: number; planned_units: number | null; actual_units: number;
  variance: number | null; variance_pct: number | null; below: boolean; member_incomes: Record<string, number>;
};
export type MemberIncome = {
  shg_member_id: string; name: string; planned_monthly: number | null; last_window_income: number;
  months_recorded: number; lakhpati: boolean;
};
export type ActualsOut = {
  open: boolean; can_edit: boolean; rows: ActualRow[]; alert: boolean; alert_months: string[];
  total_planned_profit: number; total_actual_profit: number; members: MemberIncome[];
  alert_profit_pct: number; lakhpati_income: number; window_months: number;
};

// ---------- M12 dashboard ----------
export type DashboardOut = {
  cards: {
    shgs: number; plans: number; by_status: Record<PlanStatus, number>; green: number; yellow: number; red: number;
    viable_share: number | null; requested: number; sanctioned: number; disbursed: number; active: number;
    lakhpati: number; women_tracked: number;
  };
  by_gp: { gp_id: string; name_mr: string; name_en: string; plans: number; green: number; yellow: number; red: number }[];
  by_type: { template_id: string | null; name_mr: string | null; name_en: string | null; plans: number }[];
  funnel: { status: PlanStatus; count: number }[];
  income: { month: string; planned_profit: number; actual_profit: number; plans: number }[];
};

// ---------- M12 admin ----------
export type ScopeType = "district" | "taluka" | "gp" | "branch" | "shg";
export type Scope = { scope_type: ScopeType; scope_id: string };
export type AdminUser = {
  id: string; name: string; mobile_masked: string; role: Role; language: Lang; is_active: boolean; uses_otp: boolean;
  last_login_at: string | null; created_at: string; scopes: (Scope & { label_mr: string; label_en: string })[];
};
export type Option = { id: string; name_mr: string; name_en: string };
export type ScopeOptions = Record<ScopeType, Option[]>;
export type AdminScheme = {
  id: string; code: string; name_mr: string; name_en: string; description_mr: string | null; description_en: string | null;
  official_url: string | null; rules: Record<string, unknown>; subsidy_pct: number; subsidy_cap: number | null;
  own_contribution_pct: number; documents: { name_mr: string; name_en: string }[]; is_active: boolean; updated_at: string;
};
export type SettingRow = { key: string; value: Record<string, unknown>; defaults: Record<string, unknown>; description: string | null; updated_at: string | null };
export type AuditRow = {
  id: string; at: string; actor_id: string | null; actor_name: string | null; actor_role: Role | null; action: string;
  entity: string; entity_id: string | null; before: Record<string, unknown> | null; after: Record<string, unknown> | null; ip: string | null;
};
export type TicketStatus = "open" | "in_progress" | "resolved" | "closed";
export type Ticket = {
  id: string; subject: string; body: string; status: TicketStatus; raised_by_name: string; raised_by_role: Role;
  gp_name_mr: string | null; gp_name_en: string | null; response: string | null; first_response_at: string | null;
  resolved_at: string | null; created_at: string; due_at: string; overdue: boolean;
};
