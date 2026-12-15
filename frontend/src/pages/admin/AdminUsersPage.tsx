import { useDeferredValue, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { toast } from "sonner";
import { CheckCircle2, KeyRound, MapPin, Plus, Save, Search, UserCog, UserX, X } from "lucide-react";
import { api, patch, post } from "@/api/client";
import type { AdminUser, Page, Role, Scope, ScopeOptions, ScopeType } from "@/api/types";
import { Avatar } from "@/components/Avatar";
import { PageTitle } from "@/components/PageTitle";
import { Pager } from "@/components/Pager";
import { Button, buttonVariants } from "@/components/ui/button";
import { Card, CardSkeletons, SectionTitle } from "@/components/ui/card";
import { ErrorBox, Field, inputCls, Loading } from "@/components/ui/form";
import { errorText } from "@/lib/errors";
import { formatDate } from "@/lib/format";
import { loc } from "@/lib/loc";
import { cn } from "@/lib/utils";

export const ROLES: Role[] = ["admin", "block_officer", "gp_officer", "crp", "bank_officer", "shg_leader", "shg_member"];
const ROLE_SCOPE: Record<Role, ScopeType[]> = {
  admin: [], block_officer: ["taluka", "district"], gp_officer: ["gp"], crp: ["gp"], bank_officer: ["branch"],
  shg_leader: ["shg"], shg_member: ["shg"],
};
const OTP: Role[] = ["shg_leader", "shg_member"];
const SIZE = 20;

/** FR-12.5: users, roles and areas. */
export function AdminUsersPage() {
  const { t, i18n } = useTranslation();
  const [q, setQ] = useState("");
  const [role, setRole] = useState("");
  const [active, setActive] = useState("");
  const [page, setPage] = useState(1);
  const dq = useDeferredValue(q);
  const params = new URLSearchParams({ page: String(page), size: String(SIZE) });
  if (dq.trim()) params.set("q", dq.trim());
  if (role) params.set("role", role);
  if (active) params.set("active", active);
  const users = useQuery({ queryKey: ["admin-users", params.toString()], queryFn: () => api<Page<AdminUser>>(`/admin/users?${params}`) });

  return (
    <section>
      <PageTitle title={t("admin.users")} subtitle={users.data ? t("adm.userCount", { count: users.data.total }) : undefined} back="/admin">
        <Link to="/admin/users/new" className={buttonVariants({ variant: "accent" })}><Plus className="h-5 w-5" aria-hidden /> {t("adm.newUser")}</Link>
      </PageTitle>
      <Card className="mb-5 grid gap-3 p-3 sm:grid-cols-[1fr_220px_180px]">
        <label className="relative block">
          <span className="sr-only">{t("common.search")}</span>
          <Search className="pointer-events-none absolute left-4 top-1/2 h-5 w-5 -translate-y-1/2 text-stone-400" aria-hidden />
          <input className={cn(inputCls, "pl-12")} placeholder={t("adm.searchUsers")} value={q} onChange={(e) => { setQ(e.target.value); setPage(1); }} />
        </label>
        <select aria-label={t("adm.role")} className={inputCls} value={role} onChange={(e) => { setRole(e.target.value); setPage(1); }}>
          <option value="">{t("adm.allRoles")}</option>
          {ROLES.map((r) => <option key={r} value={r}>{t(`roles.${r}`)}</option>)}
        </select>
        <select aria-label={t("adm.state")} className={inputCls} value={active} onChange={(e) => { setActive(e.target.value); setPage(1); }}>
          <option value="">{t("adm.allStates")}</option>
          <option value="true">{t("admin.active")}</option>
          <option value="false">{t("admin.inactive")}</option>
        </select>
      </Card>
      {users.isPending ? <CardSkeletons count={4} /> : users.isError ? <ErrorBox error={users.error} /> : (
        <>
          <ul className="grid gap-3 sm:grid-cols-2">
            {users.data.items.map((u) => (
              <li key={u.id}>
                <Link to={`/admin/users/${u.id}`} className="block h-full">
                  <Card interactive className={cn("flex h-full items-start gap-3 p-4", !u.is_active && "opacity-70")}>
                    <Avatar name={u.name} className="h-11 w-11" />
                    <div className="min-w-0 flex-1">
                      <p className="truncate font-semibold">{u.name}</p>
                      <p className="text-sm text-stone-600">{t(`roles.${u.role}`)} · {u.mobile_masked}</p>
                      {u.scopes.length > 0 && <p className="truncate text-sm text-stone-500"><MapPin className="mr-1 inline h-3.5 w-3.5" aria-hidden />{u.scopes.map((s) => loc(s, "label", i18n.language)).join(", ")}</p>}
                    </div>
                    <span className={cn("inline-flex shrink-0 items-center gap-1 rounded-full px-2.5 py-1 text-xs font-bold",
                      u.is_active ? "bg-emerald-50 text-emerald-800" : "bg-stone-100 text-stone-600")}>
                      {u.is_active ? <CheckCircle2 className="h-3.5 w-3.5" aria-hidden /> : <UserX className="h-3.5 w-3.5" aria-hidden />}
                      {u.is_active ? t("admin.active") : t("admin.inactive")}
                    </span>
                  </Card>
                </Link>
              </li>
            ))}
          </ul>
          <Pager page={page} size={SIZE} total={users.data.total} onPage={setPage} />
        </>
      )}
    </section>
  );
}

export function AdminUserFormPage() {
  const { id } = useParams();
  const isNew = !id || id === "new";
  const user = useQuery({ queryKey: ["admin-user", id], enabled: !isNew, queryFn: () => api<AdminUser>(`/admin/users/${id}`) });
  if (!isNew && user.isPending) return <Loading />;
  if (!isNew && user.isError) return <ErrorBox error={user.error} />;
  return <UserForm user={isNew ? null : user.data ?? null} />;
}

function UserForm({ user }: { user: AdminUser | null }) {
  const { t, i18n } = useTranslation();
  const L = i18n.language;
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [name, setName] = useState(user?.name ?? "");
  const [mobile, setMobile] = useState("");
  const [role, setRole] = useState<Role>(user?.role ?? "crp");
  const [language, setLanguage] = useState(user?.language ?? "mr");
  const [password, setPassword] = useState("");
  const [isActive, setIsActive] = useState(user?.is_active ?? true);
  const [scopes, setScopes] = useState<Scope[]>(user?.scopes.map(({ scope_type, scope_id }) => ({ scope_type, scope_id })) ?? []);
  const [newPw, setNewPw] = useState("");
  const opts = useQuery({ queryKey: ["scope-options"], queryFn: () => api<ScopeOptions>("/admin/users/scope-options") });
  const kinds = ROLE_SCOPE[role];
  const [kind, setKind] = useState<ScopeType | "">(kinds[0] ?? "");
  const [pick, setPick] = useState("");
  const label = (s: Scope) => {
    const o = opts.data?.[s.scope_type].find((x) => x.id === s.scope_id);
    return o ? loc(o, "name", L) : "…";
  };
  const changeRole = (r: Role) => {
    setRole(r);
    setScopes((sc) => sc.filter((s) => ROLE_SCOPE[r].includes(s.scope_type)));
    setKind(ROLE_SCOPE[r][0] ?? "");
    setPick("");
  };
  const single = role === "gp_officer" || role === "bank_officer" || OTP.includes(role);
  const addScope = () => {
    if (!kind || !pick) return;
    const s = { scope_type: kind, scope_id: pick };
    setScopes((sc) => (single ? [s] : sc.some((x) => x.scope_id === pick) ? sc : [...sc, s]));
    setPick("");
  };
  const done = (u: AdminUser) => {
    qc.invalidateQueries({ queryKey: ["admin-users"] });
    qc.setQueryData(["admin-user", u.id], u);
    toast.success(t("adm.saved"));
    navigate("/admin/users");
  };
  const onErr = (e: unknown) => toast.error(errorText(e, L, t));
  const save = useMutation({
    mutationFn: () => user
      ? patch<AdminUser>(`/admin/users/${user.id}`, { name, role, language, is_active: isActive, scopes })
      : post<AdminUser>("/admin/users", { name, mobile, role, language, scopes, password: OTP.includes(role) ? null : password }),
    onSuccess: done, onError: onErr,
  });
  const reset = useMutation({
    mutationFn: () => post<{ ok: boolean }>(`/admin/users/${user!.id}/reset-password`, { new_password: newPw }),
    onSuccess: () => { setNewPw(""); toast.success(t("adm.passwordReset")); }, onError: onErr,
  });
  const ok = name.trim().length >= 2 && (user || (mobile.replace(/\D/g, "").length >= 10 && (OTP.includes(role) || password.length >= 8)))
    && (kinds.length === 0 || scopes.length > 0);

  return (
    <section className="space-y-5">
      <PageTitle title={user ? t("adm.editUser") : t("adm.newUser")} subtitle={user ? `${user.name} · ${user.mobile_masked}` : undefined} back="/admin/users" />
      <Card className="space-y-4 p-5">
        <SectionTitle icon={UserCog}>{t("adm.details")}</SectionTitle>
        <div className="grid gap-3 sm:grid-cols-2">
          <Field label={t("adm.name")}><input className={inputCls} value={name} onChange={(e) => setName(e.target.value)} /></Field>
          {!user && (
            <Field label={t("adm.mobile")}>
              <input className={inputCls} inputMode="numeric" maxLength={10} value={mobile} onChange={(e) => setMobile(e.target.value.replace(/\D/g, ""))} />
            </Field>
          )}
          <Field label={t("adm.role")}>
            <select className={inputCls} value={role} onChange={(e) => changeRole(e.target.value as Role)}>
              {ROLES.filter((r) => !user || OTP.includes(r) === OTP.includes(user.role)).map((r) => <option key={r} value={r}>{t(`roles.${r}`)}</option>)}
            </select>
          </Field>
          <Field label={t("adm.language")}>
            <select className={inputCls} value={language} onChange={(e) => setLanguage(e.target.value as "mr" | "en")}>
              <option value="mr">मराठी</option><option value="en">English</option>
            </select>
          </Field>
          {!user && !OTP.includes(role) && (
            <Field label={t("adm.password")} hint={t("adm.passwordHint")}>
              <input type="password" autoComplete="new-password" className={inputCls} value={password} onChange={(e) => setPassword(e.target.value)} />
            </Field>
          )}
        </div>
        {OTP.includes(role) && <p className="rounded-xl bg-sky-50 p-3 text-sm text-sky-900">{t("adm.otpNote")}</p>}
        {user && (
          <label className="flex min-h-touch cursor-pointer items-center gap-3 rounded-xl bg-stone-50 px-3 font-medium">
            <input type="checkbox" className="h-6 w-6 accent-brand-700" checked={isActive} onChange={() => setIsActive(!isActive)} />
            {t("adm.isActive")}
          </label>
        )}
      </Card>

      {kinds.length > 0 && (
        <Card className="space-y-3 p-5">
          <SectionTitle icon={MapPin}>{t("adm.areas")}</SectionTitle>
          <p className="text-sm text-stone-600">{t(`adm.areaHint.${role}`)}</p>
          <ul className="flex flex-wrap gap-2">
            {scopes.map((s) => (
              <li key={s.scope_id} className="inline-flex items-center gap-1 rounded-full bg-brand-50 py-1 pl-3 pr-1 text-sm font-semibold text-brand-900">
                {t(`adm.scope.${s.scope_type}`)}: {label(s)}
                <button type="button" aria-label={t("common.delete")} className="flex h-8 w-8 items-center justify-center rounded-full hover:bg-brand-100"
                  onClick={() => setScopes((sc) => sc.filter((x) => x.scope_id !== s.scope_id))}><X className="h-4 w-4" aria-hidden /></button>
              </li>
            ))}
          </ul>
          <div className="grid gap-2 sm:grid-cols-[160px_1fr_auto]">
            {kinds.length > 1 && (
              <select aria-label={t("adm.areaType")} className={inputCls} value={kind} onChange={(e) => { setKind(e.target.value as ScopeType); setPick(""); }}>
                {kinds.map((k) => <option key={k} value={k}>{t(`adm.scope.${k}`)}</option>)}
              </select>
            )}
            <select aria-label={t("adm.area")} className={cn(inputCls, kinds.length === 1 && "sm:col-span-2")} value={pick} onChange={(e) => setPick(e.target.value)}>
              <option value="">{t("adm.chooseArea")}</option>
              {kind && opts.data?.[kind].map((o) => <option key={o.id} value={o.id}>{loc(o, "name", L)}</option>)}
            </select>
            <Button type="button" variant="outline" disabled={!pick} onClick={addScope}><Plus className="h-5 w-5" aria-hidden /> {t("adm.addArea")}</Button>
          </div>
        </Card>
      )}

      <Button size="lg" className="w-full sm:w-auto" disabled={!ok || save.isPending} onClick={() => save.mutate()}>
        <Save className="h-5 w-5" aria-hidden /> {t("common.save")}
      </Button>

      {user && !user.uses_otp && (
        <Card className="space-y-3 p-5">
          <SectionTitle icon={KeyRound}>{t("adm.resetPassword")}</SectionTitle>
          <div className="grid gap-2 sm:grid-cols-[1fr_auto]">
            <input type="password" autoComplete="new-password" aria-label={t("adm.password")} className={inputCls} placeholder={t("adm.passwordHint")} value={newPw} onChange={(e) => setNewPw(e.target.value)} />
            <Button variant="outline" disabled={newPw.length < 8 || reset.isPending} onClick={() => reset.mutate()}>{t("adm.resetPassword")}</Button>
          </div>
        </Card>
      )}
      {user && <p className="text-sm text-stone-500">{t("adm.lastLogin", { date: user.last_login_at ? formatDate(user.last_login_at) : "—" })}</p>}
    </section>
  );
}
