import { useState } from "react";
import { Link, Navigate, useLocation } from "react-router-dom";
import { useMutation, useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import {
  ArrowLeft, BadgeCheck, Building2, Calculator, ChevronRight, Eye, EyeOff, FileText,
  FlaskConical, HandHeart, Info, KeyRound, Landmark, Languages, Loader2, Lock, Phone, ShieldCheck, Users,
  type LucideIcon,
} from "lucide-react";
import { z } from "zod";
import { api, post } from "@/api/client";
import type { DemoInfo, OtpRequestOut, Role, TokenOut } from "@/api/types";
import { useAuth } from "@/features/auth/AuthContext";
import { LanguagePicker } from "@/components/LanguagePicker";
import { Logo } from "@/components/illustrations/Logo";
import { Button } from "@/components/ui/button";
import { inputCls } from "@/components/ui/form";
import { errorText } from "@/lib/errors";
import { cn } from "@/lib/utils";

const mobileOk = (m: string) => z.string().regex(/^[6-9]\d{9}$/).safeParse(m).success;
type GroupKey = "shg" | "crp" | "bank" | "gov" | "admin";
type Group = { key: GroupKey; roles: Role[]; otp: boolean; icon: LucideIcon; tone: string };
const GROUPS: Group[] = [
  { key: "shg", roles: ["shg_member", "shg_leader"], otp: true, icon: Users, tone: "bg-saffron-grad text-white shadow-glow" },
  { key: "crp", roles: ["crp"], otp: false, icon: HandHeart, tone: "bg-brand-grad text-white shadow-glow-brand" },
  { key: "bank", roles: ["bank_officer"], otp: false, icon: Landmark, tone: "bg-sky-700 text-white" },
  { key: "gov", roles: ["gp_officer", "block_officer"], otp: false, icon: Building2, tone: "bg-stone-700 text-white" },
  { key: "admin", roles: ["admin"], otp: false, icon: ShieldCheck, tone: "bg-stone-200 text-stone-800" },
];
const groupOf = (role: Role) => GROUPS.find((g) => g.roles.includes(role))!;

function HeroPanel() {
  const { t } = useTranslation();
  const features = [
    { icon: Languages, text: t("login.feature1") },
    { icon: Calculator, text: t("login.feature2") },
    { icon: FileText, text: t("login.feature3") },
  ];
  return (
    <aside className="relative isolate overflow-hidden bg-brand-950 px-6 pb-10 pt-6 text-white lg:sticky lg:top-0 lg:flex lg:h-screen lg:flex-col lg:justify-between lg:px-12 lg:py-10">
      <img src="/images/smiling.webp" alt="" className="absolute inset-0 -z-20 h-full w-full animate-ken-burns object-cover object-top" />
      <div className="absolute inset-0 -z-10 bg-gradient-to-t from-brand-950 via-brand-950/80 to-brand-950/30" aria-hidden />
      <div className="bg-rangoli absolute inset-0 -z-10 opacity-50" aria-hidden />
      <Link to="/welcome" className="relative flex items-center gap-3">
        <Logo className="h-12 w-12 drop-shadow" />
        <div>
          <p className="font-display text-base font-bold leading-tight">{t("app.name")}</p>
          <p className="text-sm text-brand-100">{t("login.project")}</p>
        </div>
      </Link>
      <div className="relative mt-24 lg:mt-0">
        <h1 className="max-w-xl font-display text-xl font-bold leading-tight lg:text-3xl">{t("login.heroTitle")}</h1>
        <p className="mt-3 max-w-lg text-base text-brand-100">{t("login.heroText")}</p>
        <ul className="mt-6 hidden gap-3 sm:grid">
          {features.map(({ icon: Icon, text }) => (
            <li key={text} className="glass flex max-w-md items-center gap-3 rounded-2xl p-3">
              <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-saffron-grad shadow-glow">
                <Icon className="h-5 w-5" aria-hidden />
              </span>
              <span className="text-base font-medium">{text}</span>
            </li>
          ))}
        </ul>
      </div>
      <p className="relative mt-6 hidden text-sm text-brand-200 lg:block">{t("login.footer")}</p>
    </aside>
  );
}

export function LoginPage() {
  const { t, i18n } = useTranslation();
  const { me, signIn } = useAuth();
  const loc = useLocation();
  const [who, setWho] = useState<GroupKey | null>(null);
  const group = GROUPS.find((g) => g.key === who) ?? null;
  const [mobile, setMobile] = useState("");
  const [otp, setOtp] = useState("");
  const [password, setPassword] = useState("");
  const [showPw, setShowPw] = useState(false);
  const [otpSent, setOtpSent] = useState(false);
  const [fieldError, setFieldError] = useState<string | null>(null);

  const demo = useQuery({ queryKey: ["demo-info"], queryFn: () => api<DemoInfo>("/auth/demo-info"), retry: false, staleTime: Infinity });

  const requestOtp = useMutation({
    mutationFn: () => post<OtpRequestOut>("/auth/otp/request", { mobile }),
    onSuccess: () => { setOtpSent(true); setOtp(""); },
  });
  // Sign in only when the account belongs to the chosen login type.
  const onToken = (tok: TokenOut) => {
    if (group && !group.roles.includes(tok.user.role)) {
      const right = groupOf(tok.user.role).key;
      return setFieldError(t("login.wrongGroup", { group: t(`login.groups.${right}.title`) }));
    }
    signIn(tok);
  };
  const verifyOtp = useMutation({ mutationFn: () => post<TokenOut>("/auth/otp/verify", { mobile, otp }), onSuccess: onToken });
  const pwLogin = useMutation({ mutationFn: () => post<TokenOut>("/auth/password/login", { mobile, password }), onSuccess: onToken });

  if (me) return <Navigate to={(loc.state as { from?: string })?.from ?? "/"} replace />;

  const reset = () => {
    setWho(null); setOtpSent(false); setOtp(""); setPassword(""); setFieldError(null);
    requestOtp.reset(); verifyOtp.reset(); pwLogin.reset();
  };
  const fillDemo = (role: Role, m: string) => {
    reset();
    setMobile(m);
    const g = groupOf(role);
    setWho(g.key);
    if (!g.otp) setPassword(demo.data?.password ?? "");
  };

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!mobileOk(mobile)) return setFieldError(t("login.mobileInvalid"));
    if (!group?.otp) {
      if (!password) return setFieldError(t("login.passwordRequired"));
      setFieldError(null);
      return pwLogin.mutate();
    }
    if (!otpSent) { setFieldError(null); return requestOtp.mutate(); }
    if (!/^\d{6}$/.test(otp)) return setFieldError(t("login.otpInvalid"));
    setFieldError(null);
    verifyOtp.mutate();
  };

  const apiErr = requestOtp.error ?? verifyOtp.error ?? pwLogin.error;
  const error = fieldError ?? (apiErr ? errorText(apiErr, i18n.language, t) : null);
  const busy = requestOtp.isPending || verifyOtp.isPending || pwLogin.isPending;

  const main = GROUPS.filter((g) => g.key !== "admin");
  const admin = GROUPS.find((g) => g.key === "admin")!;
  const demoAccounts = (demo.data?.accounts ?? []).filter((a) => !group || group.roles.includes(a.role));

  return (
    <div className="min-h-screen bg-cream lg:grid lg:grid-cols-[1.1fr_1fr]">
      <HeroPanel />
      <main className="relative -mt-6 flex items-start justify-center rounded-t-4xl bg-cream px-4 py-8 lg:mt-0 lg:items-center lg:rounded-none">
        <div className="w-full max-w-md space-y-5 animate-fade-up">
          <LanguagePicker compact />

          <div className="rounded-4xl border border-stone-200/60 bg-white p-6 shadow-lift sm:p-8">
            {group === null ? (
              <div className="space-y-3">
                <div>
                  <h2 className="font-display text-xl font-bold">{t("login.welcome")}</h2>
                  <p className="text-stone-600">{t("login.whoAreYou")}</p>
                </div>
                {main.map((g) => (
                  <button key={g.key} type="button" onClick={() => setWho(g.key)}
                    className={cn("group flex w-full items-center gap-3 rounded-3xl border p-3 text-left transition hover:-translate-y-0.5 hover:shadow-card",
                      g.key === "shg" ? "border-marigold-200 bg-marigold-50/60 hover:border-marigold-300" : "border-stone-200 hover:border-brand-300 hover:bg-brand-50/50")}>
                    <span className={cn("flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl", g.tone)}>
                      <g.icon className="h-6 w-6" aria-hidden />
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="block font-display text-base font-bold">{t(`login.groups.${g.key}.title`)}</span>
                      <span className="block text-sm text-stone-600">{t(`login.groups.${g.key}.sub`)}</span>
                    </span>
                    <span className="hidden shrink-0 items-center gap-1 rounded-full bg-white px-2 py-1 text-xs font-semibold text-stone-600 ring-1 ring-stone-200 sm:flex">
                      {g.otp ? <KeyRound className="h-3.5 w-3.5" aria-hidden /> : <Lock className="h-3.5 w-3.5" aria-hidden />}
                      {t(g.otp ? "login.viaOtp" : "login.viaPassword")}
                    </span>
                    <ChevronRight className="h-5 w-5 shrink-0 text-stone-400 transition group-hover:translate-x-1 group-hover:text-brand-700" aria-hidden />
                  </button>
                ))}
                <button type="button" onClick={() => setWho("admin")}
                  className="mx-auto flex min-h-touch items-center gap-2 rounded-xl px-3 text-sm font-semibold text-stone-600 hover:bg-stone-100">
                  <admin.icon className="h-4 w-4" aria-hidden /> {t("login.groups.admin.title")}
                </button>
              </div>
            ) : (
              <form onSubmit={submit} className="space-y-4" noValidate>
                <button type="button" onClick={reset} className="-ml-2 inline-flex min-h-touch items-center gap-1 rounded-xl px-2 font-medium text-brand-800 hover:bg-brand-50">
                  <ArrowLeft className="h-5 w-5" aria-hidden /> {t("common.back")}
                </button>
                <div className="flex items-center gap-3">
                  <span className={cn("flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl", group.tone)}>
                    <group.icon className="h-6 w-6" aria-hidden />
                  </span>
                  <div>
                    <h2 className="font-display text-xl font-bold leading-tight">{t(`login.groups.${group.key}.title`)}</h2>
                    <p className="text-sm text-stone-600">{t(group.otp ? "login.viaOtpLong" : "login.viaPasswordLong")}</p>
                  </div>
                </div>
                <p className="flex gap-2 rounded-xl bg-stone-50 p-3 text-sm text-stone-700">
                  <Info className="mt-0.5 h-4 w-4 shrink-0 text-brand-700" aria-hidden /> {t(`login.groups.${group.key}.hint`)}
                </p>

                <label className="block space-y-1.5">
                  <span className="flex items-center gap-2 font-semibold"><Phone className="h-5 w-5 text-brand-700" aria-hidden /> {t("login.mobile")}</span>
                  <input className={cn(inputCls, "text-lg tracking-wider")} type="tel" inputMode="numeric" autoComplete="tel" maxLength={10}
                    value={mobile} disabled={otpSent} onChange={(e) => setMobile(e.target.value.replace(/\D/g, ""))} />
                </label>

                {!group.otp && (
                  <label className="block space-y-1.5">
                    <span className="flex items-center gap-2 font-semibold"><Lock className="h-5 w-5 text-brand-700" aria-hidden /> {t("login.password")}</span>
                    <div className="relative">
                      <input className={cn(inputCls, "pr-14")} type={showPw ? "text" : "password"} autoComplete="current-password"
                        value={password} onChange={(e) => setPassword(e.target.value)} />
                      <button type="button" onClick={() => setShowPw(!showPw)} aria-label={t(showPw ? "login.hidePassword" : "login.showPassword")}
                        className="absolute right-1 top-1/2 flex h-11 w-11 -translate-y-1/2 items-center justify-center rounded-lg text-stone-500 hover:bg-stone-100">
                        {showPw ? <EyeOff className="h-5 w-5" aria-hidden /> : <Eye className="h-5 w-5" aria-hidden />}
                      </button>
                    </div>
                  </label>
                )}

                {group.otp && otpSent && (
                  <>
                    <p className="flex items-center gap-2 rounded-xl bg-brand-50 p-3 text-brand-900">
                      <BadgeCheck className="h-5 w-5 shrink-0" aria-hidden /> {t("login.otpSentTo", { mobile })}
                    </p>
                    <label className="block space-y-1.5">
                      <span className="flex items-center gap-2 font-semibold"><KeyRound className="h-5 w-5 text-brand-700" aria-hidden /> {t("login.otp")}</span>
                      <input className={cn(inputCls, "text-center font-display text-xl tracking-[0.5em]")} inputMode="numeric"
                        autoComplete="one-time-code" maxLength={6} autoFocus value={otp} onChange={(e) => setOtp(e.target.value.replace(/\D/g, ""))} />
                    </label>
                  </>
                )}

                {error && <p className="rounded-xl border border-red-200 bg-red-50 p-3 text-red-800" role="alert">{error}</p>}

                <Button size="lg" className="w-full" disabled={busy}>
                  {busy && <Loader2 className="h-5 w-5 animate-spin" aria-hidden />}
                  {!group.otp || otpSent ? t("login.verify") : t("login.getOtp")}
                </Button>

                {!group.otp && <p className="text-center text-sm text-stone-500">{t("login.forgotPassword")}</p>}

                {group.otp && otpSent && (
                  <div className="grid grid-cols-2 gap-2">
                    <Button type="button" variant="outline" onClick={() => { setOtpSent(false); requestOtp.reset(); verifyOtp.reset(); }}>
                      {t("login.changeMobile")}
                    </Button>
                    <Button type="button" variant="outline" disabled={busy} onClick={() => requestOtp.mutate()}>{t("login.resend")}</Button>
                  </div>
                )}
              </form>
            )}
          </div>

          {demo.data && demoAccounts.length > 0 && (
            <details className="group rounded-2xl border border-dashed border-marigold-300 bg-marigold-50/60 p-4">
              <summary className="flex min-h-touch cursor-pointer list-none items-center gap-2 font-semibold text-marigold-900">
                <FlaskConical className="h-5 w-5" aria-hidden /> {t("login.demoAccounts")}
                <ChevronRight className="ml-auto h-5 w-5 transition group-open:rotate-90" aria-hidden />
              </summary>
              <p className="mb-3 text-sm text-marigold-900">{t("login.demoHint", { password: demo.data.password })}</p>
              <div className="flex flex-wrap gap-2">
                {demoAccounts.map((a) => (
                  <button key={a.mobile} type="button" onClick={() => fillDemo(a.role, a.mobile)}
                    className="min-h-touch rounded-full bg-white px-4 text-sm font-semibold text-stone-700 ring-1 ring-marigold-200 hover:bg-marigold-100">
                    {t(`roles.${a.role}`)}
                  </button>
                ))}
              </div>
            </details>
          )}
        </div>
      </main>
    </div>
  );
}
