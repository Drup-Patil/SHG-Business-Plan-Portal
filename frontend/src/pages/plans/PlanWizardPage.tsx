import { useCallback, useEffect, useRef, useState } from "react";
import { Navigate, useNavigate, useParams } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { toast } from "sonner";
import {
  ArrowLeft, ArrowRight, ClipboardList, Factory, FileCheck2, Flag, Landmark, Lock, Package,
  ShieldAlert, Store, TrendingUp, Wrench, type LucideIcon,
} from "lucide-react";
import { api, post } from "@/api/client";
import type { CalcOut, PlanData, PlanOut } from "@/api/types";
import { ResultsBar, type SaveState } from "@/components/plans/ResultsBar";
import {
  StepCapital, StepDetails, StepFunding, StepLicences, StepMarket, StepProduction, StepRisks, StepRunning, StepSales,
  type StepProps,
} from "@/components/plans/steps";
import { StatusBadge } from "@/components/plans/ViabilityBadge";
import { StepComments } from "@/components/plans/Workflow";
import { Button } from "@/components/ui/button";
import { ErrorBox, Loading } from "@/components/ui/form";
import { errorText } from "@/lib/errors";
import { loc } from "@/lib/loc";
import { cn } from "@/lib/utils";

type StepKey = "details" | "capital" | "running" | "production" | "sales" | "funding" | "market" | "risks" | "licences";
const STEPS: { key: StepKey; icon: LucideIcon; ready: boolean; view?: (p: StepProps) => JSX.Element | null }[] = [
  { key: "details", icon: ClipboardList, ready: true, view: StepDetails },
  { key: "capital", icon: Wrench, ready: true, view: StepCapital },
  { key: "running", icon: Package, ready: true, view: StepRunning },
  { key: "production", icon: Factory, ready: true, view: StepProduction },
  { key: "sales", icon: TrendingUp, ready: true, view: StepSales },
  { key: "funding", icon: Landmark, ready: true, view: StepFunding },
  { key: "market", icon: Store, ready: true, view: StepMarket },
  { key: "risks", icon: ShieldAlert, ready: true, view: StepRisks },
  { key: "licences", icon: FileCheck2, ready: true, view: StepLicences },
];
const SAVED_KEYS = new Set<keyof PlanData>(["details", "capital", "running", "production", "funding", "market", "risks", "licences"]);
const READY = STEPS.filter((s) => s.ready);

export function PlanWizardPage() {
  const { id = "", step = "details" } = useParams();
  const plan = useQuery({ queryKey: ["plan", id], queryFn: () => api<PlanOut>(`/plans/${id}`), staleTime: Infinity });
  if (plan.isPending) return <Loading />;
  if (plan.isError) return <ErrorBox error={plan.error} />;
  if (!plan.data.editable) return <Navigate to={`/plans/${id}`} replace />;
  if (!READY.some((s) => s.key === step)) return <Navigate to={`/plans/${id}/step/details`} replace />;
  return <Wizard key={plan.data.id} plan={plan.data} step={step as StepKey} />;
}

function Wizard({ plan, step }: { plan: PlanOut; step: StepKey }) {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [data, setData] = useState<PlanData>(plan.data);
  const [live, setLive] = useState<CalcOut | null>(
    plan.viability_detail ? { results: plan.results, viability: plan.viability_detail } : null);
  const [save, setSave] = useState<SaveState>("idle");
  const dataRef = useRef(data);
  dataRef.current = data;
  const dirty = useRef(new Set<keyof PlanData>());
  const chain = useRef<Promise<boolean>>(Promise.resolve(true));
  const first = useRef(true);

  const update = useCallback(<K extends keyof PlanData>(key: K, value: PlanData[K]) => {
    dirty.current.add(key);
    setData((d) => ({ ...d, [key]: value }));
  }, []);

  /** Saves every changed step, one after another (FR-6.3 auto-save). */
  const saveNow = useCallback((): Promise<boolean> => {
    chain.current = chain.current.then(async () => {
      const keys = [...dirty.current].filter((k) => SAVED_KEYS.has(k));
      if (!keys.length) return true;
      setSave("saving");
      try {
        let out: PlanOut | null = null;
        for (const k of keys) {
          dirty.current.delete(k);
          out = await api<PlanOut>(`/plans/${plan.id}/steps/${k}`, { method: "PUT", body: JSON.stringify(dataRef.current[k]) });
        }
        if (out) qc.setQueryData(["plan", plan.id], { ...out, data: dataRef.current });
        qc.invalidateQueries({ queryKey: ["plans"] });
        setSave("saved");
        return true;
      } catch (e) {
        keys.forEach((k) => dirty.current.add(k));
        setSave("error");
        toast.error(errorText(e, i18n.language, t));
        return false;
      }
    });
    return chain.current;
  }, [plan.id, qc, i18n.language, t]);

  /** The server changed the plan (scheme applied/removed): take its data, keep unsaved edits elsewhere. */
  const replace = useCallback((p: PlanOut) => {
    qc.setQueryData(["plan", plan.id], p);
    dirty.current.delete("funding");
    setData((d) => ({ ...d, funding: p.data.funding }));
    if (p.viability_detail) setLive({ results: p.results, viability: p.viability_detail });
  }, [plan.id, qc]);

  // Live preview: same server formulas, nothing stored. Idle auto-save after 3 s.
  useEffect(() => {
    if (first.current) { first.current = false; return; }
    const preview = setTimeout(() => {
      post<CalcOut>(`/plans/${plan.id}/calculate`, { data }).then(setLive).catch(() => undefined);
    }, 400);
    const idle = setTimeout(() => { void saveNow(); }, 3000);
    return () => { clearTimeout(preview); clearTimeout(idle); };
  }, [data, plan.id, saveNow]);

  // Leaving the wizard (menu, back button): save what is left.
  useEffect(() => () => { void saveNow(); }, [saveNow]);

  const idx = READY.findIndex((s) => s.key === step);
  const go = async (to: string) => { if (await saveNow()) navigate(to); };
  const View = STEPS[idx].view!;
  const unit = loc(data.production, "unit", i18n.language);

  return (
    <div className="pb-36 md:pb-28 lg:pb-0">
      <header className="mb-4 space-y-1">
        <button onClick={() => go(`/plans/${plan.id}`)} className="-ml-2 inline-flex min-h-touch items-center gap-1 rounded-xl px-2 font-medium text-brand-800 hover:bg-brand-50">
          <ArrowLeft className="h-5 w-5" aria-hidden /> {t("plan.toSummary")}
        </button>
        <div className="flex flex-wrap items-center gap-2 text-sm text-stone-600">
          <span className="font-mono">{plan.plan_no}</span> · <span>{plan.shg_name}</span> <StatusBadge status={plan.status} />
        </div>
        <h1 className="font-display text-xl font-bold sm:text-2xl">{data.details.title}</h1>
      </header>

      <div className="mb-3 h-2.5 overflow-hidden rounded-full bg-stone-200/70" role="progressbar"
        aria-valuemin={1} aria-valuemax={STEPS.length} aria-valuenow={idx + 1} aria-label={t("plan.stepOf", { n: idx + 1, total: STEPS.length })}>
        <div className="h-full rounded-full bg-saffron-grad transition-all duration-500" style={{ width: `${((idx + 1) / STEPS.length) * 100}%` }} />
      </div>
      <nav aria-label={t("plan.steps")} className="-mx-4 mb-6 overflow-x-auto px-4 pb-1">
        <ol className="flex min-w-max gap-1.5">
          {STEPS.map((s, i) => {
            const active = s.key === step;
            const done = i < idx;
            return (
              <li key={s.key}>
                <button type="button" disabled={!s.ready} onClick={() => go(`/plans/${plan.id}/step/${s.key}`)}
                  aria-current={active ? "step" : undefined}
                  className={cn("flex min-h-touch items-center gap-2 rounded-full px-3 text-sm font-semibold transition",
                    active ? "bg-brand-grad text-white shadow-glow-brand" : done ? "bg-brand-50 text-brand-800 hover:bg-brand-100"
                      : s.ready ? "bg-white text-stone-700 ring-1 ring-stone-200 hover:bg-stone-50" : "bg-stone-100 text-stone-400")}>
                  <span className={cn("flex h-6 w-6 items-center justify-center rounded-full text-xs", active ? "bg-white/20" : "bg-black/5")}>{i + 1}</span>
                  <s.icon className="h-4 w-4" aria-hidden />
                  {t(`plan.step.${s.key}`)}
                  {!s.ready && <Lock className="h-3.5 w-3.5" aria-label={t("comingSoon")} />}
                </button>
              </li>
            );
          })}
        </ol>
      </nav>

      <div className="grid gap-6 lg:grid-cols-[1fr_340px]">
        <section className="min-w-0 space-y-5">
          <div className="rounded-3xl bg-gradient-to-br from-brand-50 to-white p-5 ring-1 ring-brand-100">
            <p className="text-sm font-semibold text-marigold-700">{t("plan.stepOf", { n: idx + 1, total: STEPS.length })}</p>
            <h2 className="font-display text-xl font-bold">{t(`plan.step.${step}`)}</h2>
            <p className="text-stone-600">{t(`plan.stepHelp.${step}`)}</p>
          </div>
          <StepComments planId={plan.id} step={step} />
          <View data={data} update={update} live={live} shgId={plan.shg_id} planId={plan.id} flush={saveNow} replace={replace} />
          <div className="flex gap-3 pt-2">
            {idx > 0 && (
              <Button variant="outline" size="lg" className="flex-1" onClick={() => go(`/plans/${plan.id}/step/${READY[idx - 1].key}`)}>
                <ArrowLeft className="h-5 w-5" aria-hidden /> {t("common.prev")}
              </Button>
            )}
            {idx < READY.length - 1 ? (
              <Button size="lg" className="flex-1" onClick={() => go(`/plans/${plan.id}/step/${READY[idx + 1].key}`)}>
                {t("common.next")} <ArrowRight className="h-5 w-5" aria-hidden />
              </Button>
            ) : (
              <Button variant="accent" size="lg" className="flex-1" onClick={() => go(`/plans/${plan.id}`)}>
                <Flag className="h-5 w-5" aria-hidden /> {t("plan.finishForNow")}
              </Button>
            )}
          </div>
        </section>
        <ResultsBar live={live} save={save} unit={unit} />
      </div>
    </div>
  );
}
