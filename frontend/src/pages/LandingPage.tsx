import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import {
  ArrowRight, BadgeCheck, Banknote, Building2, Calculator, CheckCircle2, ChevronDown, ClipboardList,
  FileText, Handshake, Landmark, Languages, LogIn, MapPin, Phone, PlayCircle, ShieldCheck, Smartphone,
  Sparkles, Store, TrendingUp, Users, Wallet, type LucideIcon,
} from "lucide-react";
import { useAuth } from "@/features/auth/AuthContext";
import { LanguageToggle } from "@/components/LanguageToggle";
import { Logo } from "@/components/illustrations/Logo";
import { buttonVariants } from "@/components/ui/button";
import { CATEGORIES, CATEGORY_ICON } from "@/lib/templateIcons";
import { cn } from "@/lib/utils";

const img = (name: string) => `/images/${name}.webp`;

function Eyebrow({ children, dark }: { children: React.ReactNode; dark?: boolean }) {
  return (
    <p className={cn("eyebrow", dark ? "glass text-marigold-200" : "bg-marigold-100 text-marigold-800")}>
      <Sparkles className="h-4 w-4" aria-hidden /> {children}
    </p>
  );
}

function SectionHead({ eyebrow, title, sub, center = true }: { eyebrow: string; title: string; sub?: string; center?: boolean }) {
  return (
    <div className={cn("mb-10 max-w-2xl space-y-3", center && "mx-auto text-center")}>
      <Eyebrow>{eyebrow}</Eyebrow>
      <h2 className="font-display text-2xl font-bold leading-tight text-ink sm:text-4xl">{title}</h2>
      {sub && <p className="text-base text-ink-mute">{sub}</p>}
    </div>
  );
}

/** Public home page (before login): what the portal does, for whom, and how. */
export function LandingPage() {
  const { t } = useTranslation();
  const { me } = useAuth();
  const L = (k: string, o?: Record<string, unknown>) => t(`landing.${k}`, o);
  const cta = me ? { to: "/", label: L("toDashboard") } : { to: "/login", label: L("ctaStart") };

  const stats: [string, string][] = [["10", L("stat.gps")], ["40+", L("stat.shgs")], ["10", L("stat.templates")], ["~20", L("stat.minutes")]];
  const steps: [LucideIcon, string][] = [[Store, "s1"], [ClipboardList, "s2"], [Calculator, "s3"], [FileText, "s4"]];
  const features: [LucideIcon, string, string][] = [
    [Languages, "f1", "from-brand-500 to-brand-700"], [Calculator, "f2", "from-marigold-400 to-marigold-600"],
    [TrendingUp, "f3", "from-sky-500 to-sky-700"], [Landmark, "f4", "from-violet-500 to-violet-700"],
    [Smartphone, "f5", "from-rose-500 to-rose-700"], [ShieldCheck, "f6", "from-teal-500 to-teal-700"],
  ];
  const roles: [LucideIcon, string, string][] = [
    [Users, "r1", img("smiling")], [Handshake, "r2", img("group")], [Banknote, "r3", img("tailor")], [Building2, "r4", img("fieldgroup")],
  ];
  const faqs = ["q1", "q2", "q3", "q4", "q5"];

  return (
    <div className="bg-cream text-ink">
      {/* ---------- Header ---------- */}
      <header className="absolute inset-x-0 top-0 z-30">
        <div className="section flex items-center gap-3 py-4">
          <Link to="/welcome" className="flex items-center gap-3 text-white">
            <Logo className="h-11 w-11" />
            <span className="hidden font-display text-lg font-bold leading-tight sm:block">{t("app.short")}</span>
          </Link>
          <nav className="ml-8 hidden items-center gap-1 text-white/85 lg:flex">
            {["how", "features", "businesses", "faq"].map((k) => (
              <a key={k} href={`#${k}`} className="min-h-touch content-center rounded-xl px-3 font-semibold transition hover:bg-white/10 hover:text-white">{L(`nav.${k}`)}</a>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-2">
            <LanguageToggle className="bg-white/10 text-white ring-white/25 hover:bg-white/20 [&_svg]:text-marigold-300" />
            <Link to={cta.to} className={buttonVariants({ variant: "accent" })}>
              <LogIn className="h-5 w-5" aria-hidden /> <span className="hidden sm:inline">{me ? L("toDashboard") : L("login")}</span>
            </Link>
          </div>
        </div>
      </header>

      {/* ---------- Hero ---------- */}
      <section className="relative isolate overflow-hidden bg-brand-950 pb-28 pt-28 text-white sm:pt-36 lg:pb-40">
        <img src={img("tailor2")} alt="" className="absolute inset-0 -z-20 h-full w-full animate-ken-burns object-cover object-[70%_30%]" />
        <div className="absolute inset-0 -z-10 bg-hero-fade-m lg:bg-hero-fade" aria-hidden />
        <div className="bg-rangoli absolute inset-0 -z-10 opacity-60" aria-hidden />
        <span className="absolute -left-24 top-1/3 -z-10 h-80 w-80 animate-blob rounded-full bg-brand-500/30 blur-3xl" aria-hidden />

        <div className="section grid items-center gap-12 lg:grid-cols-[1.15fr_1fr]">
          <div className="max-w-2xl space-y-6 animate-fade-up">
            <Eyebrow dark>{t("login.project")}</Eyebrow>
            <h1 className="font-display text-3xl font-bold leading-[1.1] sm:text-5xl">
              {L("heroA")} <span className="text-gradient">{L("heroB")}</span>
            </h1>
            <p className="max-w-xl text-base text-brand-50/90 sm:text-lg">{L("heroText")}</p>
            <div className="flex flex-wrap gap-3">
              <Link to={cta.to} className={cn(buttonVariants({ variant: "accent", size: "lg" }), "shine")}>
                {cta.label} <ArrowRight className="h-5 w-5" aria-hidden />
              </Link>
              <a href="#how" className={buttonVariants({ variant: "light", size: "lg" })}>
                <PlayCircle className="h-5 w-5" aria-hidden /> {L("ctaHow")}
              </a>
            </div>
            <ul className="flex flex-wrap gap-x-5 gap-y-2 pt-2 text-brand-50">
              {["t1", "t2", "t3"].map((k) => (
                <li key={k} className="flex items-center gap-2 font-medium"><BadgeCheck className="h-5 w-5 text-marigold-300" aria-hidden /> {L(`trust.${k}`)}</li>
              ))}
            </ul>
          </div>

          {/* Floating sample result card */}
          <div className="relative mx-auto w-full max-w-sm animate-float lg:ml-auto">
            <div className="glass-light rounded-4xl p-5 text-ink shadow-2xl">
              <div className="flex items-center justify-between">
                <p className="text-sm font-semibold text-ink-mute">{L("card.title")}</p>
                <span className="rounded-full bg-stone-100 px-2 py-0.5 text-xs font-semibold text-ink-mute">{L("card.sample")}</span>
              </div>
              <p className="mt-1 font-display text-2xl font-bold">{L("card.business")}</p>
              <span className="mt-3 inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-3 py-1 font-bold text-emerald-800 ring-1 ring-emerald-200">
                <CheckCircle2 className="h-5 w-5" aria-hidden /> {t("plan.viability.green")}
              </span>
              <dl className="mt-4 grid grid-cols-2 gap-3">
                {([[Wallet, "investment", "₹54,000"], [TrendingUp, "profit", "₹41,600"], [Landmark, "emi", "₹1,770"], [Users, "members", "10"]] as const).map(([Icon, k, v]) => (
                  <div key={k} className="rounded-2xl bg-white p-3 shadow-sm ring-1 ring-stone-100">
                    <Icon className="h-5 w-5 text-brand-600" aria-hidden />
                    <dt className="mt-1 text-xs text-ink-mute">{L(`card.${k}`)}</dt>
                    <dd className="font-display text-lg font-bold">{v}</dd>
                  </div>
                ))}
              </dl>
              <div className="mt-4 flex h-16 items-end gap-1.5" aria-hidden>
                {[30, 42, 38, 55, 50, 64, 60, 72, 70, 82, 78, 92].map((h, i) => (
                  <span key={i} className="flex-1 rounded-t-md bg-gradient-to-t from-brand-600 to-brand-300" style={{ height: `${h}%` }} />
                ))}
              </div>
            </div>
            <div className="glass absolute -bottom-6 -left-6 hidden items-center gap-3 rounded-2xl px-4 py-3 text-white shadow-xl sm:flex">
              <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-saffron-grad"><FileText className="h-5 w-5" aria-hidden /></span>
              <span className="text-sm font-semibold leading-tight">{L("card.pdf")}</span>
            </div>
          </div>
        </div>
      </section>

      {/* ---------- Stats band ---------- */}
      <section className="section relative z-10 -mt-16">
        <div className="grid grid-cols-2 gap-px overflow-hidden rounded-4xl bg-stone-200/70 shadow-lift ring-1 ring-stone-200 md:grid-cols-4">
          {stats.map(([n, label]) => (
            <div key={label} className="bg-white p-6 text-center">
              <p className="font-display text-3xl font-bold text-brand-700 sm:text-4xl">{n}</p>
              <p className="mt-1 font-medium text-ink-mute">{label}</p>
            </div>
          ))}
        </div>
      </section>

      {/* ---------- How it works ---------- */}
      <section id="how" className="section scroll-mt-8 py-24">
        <SectionHead eyebrow={L("howEyebrow")} title={L("howTitle")} sub={L("howSub")} />
        <ol className="relative grid gap-6 md:grid-cols-4">
          <span className="absolute left-0 right-0 top-10 hidden h-0.5 bg-gradient-to-r from-brand-200 via-marigold-300 to-brand-200 md:block" aria-hidden />
          {steps.map(([Icon, k], i) => (
            <li key={k} className="relative rounded-4xl bg-white p-6 shadow-card ring-1 ring-stone-100 transition hover:-translate-y-1 hover:shadow-lift">
              <span className="relative flex h-20 w-20 items-center justify-center rounded-3xl bg-brand-grad text-white shadow-glow-brand">
                <Icon className="h-9 w-9" aria-hidden />
                <span className="absolute -right-2 -top-2 flex h-8 w-8 items-center justify-center rounded-full bg-saffron-grad font-display font-bold shadow-glow">{i + 1}</span>
              </span>
              <h3 className="mt-5 text-xl font-bold">{L(`steps.${k}.title`)}</h3>
              <p className="mt-1 text-ink-mute">{L(`steps.${k}.text`)}</p>
            </li>
          ))}
        </ol>
      </section>

      {/* ---------- Made for women: photo mosaic ---------- */}
      <section className="relative overflow-hidden bg-brand-950 py-24 text-white">
        <div className="bg-rangoli absolute inset-0" aria-hidden />
        <span className="absolute -right-32 top-10 h-96 w-96 animate-blob rounded-full bg-marigold-500/20 blur-3xl" aria-hidden />
        <div className="section relative grid items-center gap-12 lg:grid-cols-2">
          <div className="grid grid-cols-2 gap-4">
            <img src={img("smiling")} alt={L("alt.smiling")} loading="lazy" className="h-72 w-full rounded-4xl object-cover shadow-2xl sm:h-96" />
            <div className="grid gap-4 pt-10">
              <img src={img("tailor")} alt={L("alt.tailor")} loading="lazy" className="h-40 w-full rounded-4xl object-cover shadow-2xl sm:h-52" />
              <img src={img("farmer")} alt={L("alt.farmer")} loading="lazy" className="h-40 w-full rounded-4xl object-cover shadow-2xl sm:h-52" />
            </div>
          </div>
          <div className="space-y-6">
            <Eyebrow dark>{L("womenEyebrow")}</Eyebrow>
            <h2 className="font-display text-2xl font-bold leading-tight sm:text-4xl">{L("womenTitle")}</h2>
            <p className="text-base text-brand-100">{L("womenText")}</p>
            <ul className="grid gap-3 sm:grid-cols-2">
              {["w1", "w2", "w3", "w4"].map((k) => (
                <li key={k} className="glass flex items-start gap-3 rounded-2xl p-4">
                  <CheckCircle2 className="mt-0.5 h-6 w-6 shrink-0 text-marigold-300" aria-hidden />
                  <span className="font-medium">{L(`women.${k}`)}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      {/* ---------- Features ---------- */}
      <section id="features" className="section scroll-mt-8 py-24">
        <SectionHead eyebrow={L("featEyebrow")} title={L("featTitle")} sub={L("featSub")} />
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {features.map(([Icon, k, grad]) => (
            <article key={k} className="group rounded-4xl bg-white p-7 shadow-card ring-1 ring-stone-100 transition hover:-translate-y-1 hover:shadow-lift">
              <span className={cn("flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br text-white shadow-lg transition group-hover:scale-110", grad)}>
                <Icon className="h-7 w-7" aria-hidden />
              </span>
              <h3 className="mt-5 text-xl font-bold">{L(`feat.${k}.title`)}</h3>
              <p className="mt-1 text-ink-mute">{L(`feat.${k}.text`)}</p>
            </article>
          ))}
        </div>
      </section>

      {/* ---------- Businesses ---------- */}
      <section id="businesses" className="scroll-mt-8 bg-gradient-to-b from-marigold-50 to-cream py-24">
        <div className="section">
          <SectionHead eyebrow={L("bizEyebrow")} title={L("bizTitle")} sub={L("bizSub")} />
          <div className="grid gap-5 lg:grid-cols-[1.2fr_1fr]">
            <div className="relative overflow-hidden rounded-4xl shadow-lift">
              <img src={img("fieldgroup")} alt={L("alt.fieldgroup")} loading="lazy" className="h-full min-h-[320px] w-full object-cover" />
              <div className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-brand-950/90 to-transparent p-6 text-white">
                <p className="font-display text-2xl font-bold">{L("bizPhotoTitle")}</p>
                <p className="text-brand-100">{L("bizPhotoText")}</p>
              </div>
            </div>
            <ul className="grid grid-cols-2 gap-4">
              {CATEGORIES.map((c) => {
                const Icon = CATEGORY_ICON[c];
                return (
                  <li key={c} className="flex flex-col justify-between gap-4 rounded-3xl bg-white p-5 shadow-card ring-1 ring-stone-100 transition hover:-translate-y-1 hover:shadow-lift">
                    <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-marigold-100 text-marigold-700"><Icon className="h-6 w-6" aria-hidden /></span>
                    <span className="font-display text-lg font-bold leading-tight">{t(`template.categories.${c}`)}</span>
                  </li>
                );
              })}
            </ul>
          </div>
        </div>
      </section>

      {/* ---------- Roles ---------- */}
      <section className="section py-24">
        <SectionHead eyebrow={L("rolesEyebrow")} title={L("rolesTitle")} />
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {roles.map(([Icon, k, photo]) => (
            <article key={k} className="group relative isolate flex min-h-[300px] flex-col justify-end overflow-hidden rounded-4xl p-6 text-white shadow-lift">
              <img src={photo} alt="" loading="lazy" className="absolute inset-0 -z-20 h-full w-full object-cover transition duration-700 group-hover:scale-110" />
              <div className="absolute inset-0 -z-10 bg-gradient-to-t from-brand-950 via-brand-950/70 to-transparent" aria-hidden />
              <span className="glass mb-3 flex h-12 w-12 items-center justify-center rounded-2xl"><Icon className="h-6 w-6 text-marigold-300" aria-hidden /></span>
              <h3 className="text-xl font-bold">{L(`roles.${k}.title`)}</h3>
              <p className="text-brand-100">{L(`roles.${k}.text`)}</p>
            </article>
          ))}
        </div>
      </section>

      {/* ---------- FAQ ---------- */}
      <section id="faq" className="section scroll-mt-8 pb-24">
        <SectionHead eyebrow={L("faqEyebrow")} title={L("faqTitle")} />
        <div className="mx-auto max-w-3xl space-y-3">
          {faqs.map((k) => (
            <details key={k} className="group rounded-3xl bg-white shadow-card ring-1 ring-stone-100 open:ring-brand-200">
              <summary className="flex min-h-[64px] cursor-pointer list-none items-center gap-3 px-6 py-4 text-lg font-bold">
                <span className="flex-1">{L(`faq.${k}.q`)}</span>
                <ChevronDown className="h-6 w-6 shrink-0 text-brand-700 transition group-open:rotate-180" aria-hidden />
              </summary>
              <p className="px-6 pb-5 text-ink-soft">{L(`faq.${k}.a`)}</p>
            </details>
          ))}
        </div>
      </section>

      {/* ---------- CTA ---------- */}
      <section className="section pb-24">
        <div className="relative isolate overflow-hidden rounded-4xl px-6 py-16 text-center text-white shadow-lift sm:px-16">
          <img src={img("group")} alt="" loading="lazy" className="absolute inset-0 -z-20 h-full w-full object-cover" />
          <div className="absolute inset-0 -z-10 bg-brand-950/80" aria-hidden />
          <div className="bg-rangoli absolute inset-0 -z-10" aria-hidden />
          <h2 className="mx-auto max-w-2xl font-display text-2xl font-bold leading-tight sm:text-4xl">{L("ctaTitle")}</h2>
          <p className="mx-auto mt-3 max-w-xl text-base text-brand-100">{L("ctaText")}</p>
          <Link to={cta.to} className={cn(buttonVariants({ variant: "accent", size: "lg" }), "shine mt-8")}>
            {cta.label} <ArrowRight className="h-5 w-5" aria-hidden />
          </Link>
        </div>
      </section>

      {/* ---------- Footer ---------- */}
      <footer className="bg-brand-950 text-brand-100">
        <div className="section grid gap-10 py-14 md:grid-cols-[1.4fr_1fr_1fr]">
          <div className="space-y-4">
            <div className="flex items-center gap-3 text-white">
              <Logo className="h-12 w-12" />
              <span className="font-display text-lg font-bold">{t("app.name")}</span>
            </div>
            <p className="max-w-sm">{L("footerAbout")}</p>
          </div>
          <div className="space-y-3">
            <h3 className="font-bold text-white">{L("footerArea")}</h3>
            <p className="flex items-center gap-2"><MapPin className="h-5 w-5 text-marigold-300" aria-hidden /> {L("footerPlace")}</p>
            <p className="flex items-center gap-2"><Phone className="h-5 w-5 text-marigold-300" aria-hidden /> {L("footerHelp")}</p>
          </div>
          <div className="space-y-3">
            <h3 className="font-bold text-white">{L("footerLinks")}</h3>
            {["how", "features", "faq"].map((k) => <a key={k} href={`#${k}`} className="block hover:text-white">{L(`nav.${k}`)}</a>)}
            <Link to="/login" className="block hover:text-white">{L("login")}</Link>
          </div>
        </div>
        <div className="border-t border-white/10">
          <p className="section py-5 text-sm text-brand-300">{L("footerNote")}</p>
        </div>
      </footer>
    </div>
  );
}
