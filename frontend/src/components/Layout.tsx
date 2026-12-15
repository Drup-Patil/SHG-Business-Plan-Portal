import { Link, NavLink, Outlet } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { ChevronRight, FlaskConical, Plus } from "lucide-react";
import { useAuth } from "@/features/auth/AuthContext";
import { bottomNavFor, navFor } from "@/lib/nav";
import { NotificationBell } from "@/components/NotificationBell";
import { cn } from "@/lib/utils";
import { Avatar } from "./Avatar";
import { LanguageToggle } from "./LanguageToggle";
import { Logo } from "./illustrations/Logo";

export function Layout() {
  const { t } = useTranslation();
  const { me } = useAuth();

  // Landing, login and consent screens draw their own full-page layout.
  if (!me || !me.consent_at) return <Outlet />;

  const side = navFor(me.role).filter((n) => n.key !== "profile");
  const bottom = bottomNavFor(me.role);

  return (
    <div className="min-h-screen pb-28 md:pb-10 lg:pl-72">
      {/* Desktop sidebar */}
      <aside className="bg-rangoli fixed inset-y-0 left-0 z-40 hidden w-72 flex-col bg-brand-950 text-white lg:flex">
        <span className="pointer-events-none absolute -right-20 top-24 h-60 w-60 rounded-full bg-brand-500/25 blur-3xl" aria-hidden />
        <span className="pointer-events-none absolute -left-10 bottom-24 h-48 w-48 rounded-full bg-marigold-500/20 blur-3xl" aria-hidden />
        <Link to="/" className="relative flex items-center gap-3 px-6 pb-6 pt-7">
          <Logo className="h-12 w-12" />
          <span>
            <span className="block font-display text-lg font-bold leading-tight">{t("app.short")}</span>
            <span className="block text-xs text-brand-200">{t("app.tagline")}</span>
          </span>
        </Link>
        <nav className="relative flex-1 space-y-1 overflow-y-auto px-3">
          {side.map((n) => (
            <NavLink key={n.key} to={n.to} end={n.to === "/"}
              className={({ isActive }) => cn("group flex min-h-[52px] items-center gap-3 rounded-2xl px-3 font-semibold transition",
                isActive ? "bg-white text-brand-900 shadow-lg" : "text-brand-100 hover:bg-white/10 hover:text-white")}>
              {({ isActive }) => (
                <>
                  <span className={cn("flex h-9 w-9 items-center justify-center rounded-xl transition",
                    isActive ? "bg-saffron-grad text-white shadow-glow" : "bg-white/10")}>
                    <n.icon className="h-5 w-5" aria-hidden />
                  </span>
                  {t(`nav.${n.key}`)}
                </>
              )}
            </NavLink>
          ))}
        </nav>
        <div className="relative space-y-3 p-4">
          <p className="flex items-center gap-2 rounded-2xl bg-marigold-500/15 px-3 py-2 text-xs font-medium text-marigold-200 ring-1 ring-marigold-400/30">
            <FlaskConical className="h-4 w-4 shrink-0" aria-hidden /> {t("demo")}
          </p>
          <Link to="/profile" className="flex items-center gap-3 rounded-2xl bg-white/10 p-3 ring-1 ring-white/10 transition hover:bg-white/15">
            <Avatar name={me.name} className="h-11 w-11 text-base" />
            <span className="min-w-0 flex-1">
              <span className="block truncate font-semibold">{me.name}</span>
              <span className="block truncate text-xs text-brand-200">{t(`roles.${me.role}`)}</span>
            </span>
            <ChevronRight className="h-5 w-5 text-brand-300" aria-hidden />
          </Link>
        </div>
      </aside>

      {/* Top bar */}
      <header className="sticky top-0 z-30 border-b border-stone-200/60 bg-paper/80 backdrop-blur-xl">
        <div className="mx-auto flex max-w-6xl items-center gap-3 px-4 py-2.5 sm:px-6">
          <Link to="/" className="flex items-center gap-2 lg:hidden">
            <Logo className="h-10 w-10" />
            <span className="font-display text-lg font-bold leading-tight text-brand-900">{t("app.short")}</span>
          </Link>
          <p className="hidden text-sm font-medium text-ink-mute lg:block">{t("login.project")}</p>
          <div className="ml-auto flex items-center gap-2">
            <span className="hidden items-center gap-1 rounded-full bg-marigold-100 px-3 py-1 text-sm font-medium text-marigold-800 sm:flex lg:hidden">
              <FlaskConical className="h-4 w-4" aria-hidden /> {t("demo")}
            </span>
            <NotificationBell />
            <LanguageToggle />
            <Link to="/profile" aria-label={t("nav.profile")} className="rounded-full ring-2 ring-transparent transition hover:ring-brand-200 lg:hidden">
              <Avatar name={me.name} className="h-11 w-11 text-base" />
            </Link>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-6 animate-fade-up sm:px-6 lg:py-8">
        <Outlet />
      </main>

      {/* Phone bottom bar: icon + word, big targets, raised "new plan" button */}
      <nav className="fixed inset-x-0 bottom-0 z-40 pb-[env(safe-area-inset-bottom)] md:hidden">
        <div className="mx-2 mb-2 rounded-3xl border border-stone-200/70 bg-white/95 shadow-[0_-10px_30px_-12px_rgb(15_31_24/0.25)] backdrop-blur-xl">
          <ul className="mx-auto grid max-w-lg" style={{ gridTemplateColumns: `repeat(${bottom.length}, minmax(0, 1fr))` }}>
            {bottom.map((n) => n.key === "newPlan" ? (
              <li key={n.key} className="flex justify-center">
                <Link to={n.to} className="-mt-6 flex flex-col items-center gap-1 text-xs font-bold text-marigold-700">
                  <span className="flex h-16 w-16 items-center justify-center rounded-full bg-saffron-grad text-white shadow-glow ring-4 ring-paper">
                    <Plus className="h-8 w-8" aria-hidden />
                  </span>
                  <span className="max-w-full truncate px-1">{t(`nav.${n.key}`)}</span>
                </Link>
              </li>
            ) : (
              <li key={n.key}>
                <NavLink to={n.to} end={n.to === "/"}
                  className={({ isActive }) => cn("flex min-h-[64px] flex-col items-center justify-center gap-0.5 text-xs font-semibold",
                    isActive ? "text-brand-700" : "text-ink-mute")}>
                  {({ isActive }) => (
                    <>
                      <span className={cn("flex h-8 w-14 items-center justify-center rounded-full transition", isActive && "bg-brand-100")}>
                        <n.icon className="h-5 w-5" aria-hidden />
                      </span>
                      <span className="max-w-full truncate px-1">{t(`nav.${n.key}`)}</span>
                    </>
                  )}
                </NavLink>
              </li>
            ))}
          </ul>
        </div>
      </nav>
    </div>
  );
}
