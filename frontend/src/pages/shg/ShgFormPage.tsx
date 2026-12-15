import { useEffect } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { useTranslation } from "react-i18next";
import { Save } from "lucide-react";
import { toast } from "sonner";
import { z } from "zod";
import { api, patch, post } from "@/api/client";
import type { Gp, Page, Shg } from "@/api/types";
import { PageTitle } from "@/components/PageTitle";
import { Card } from "@/components/ui/card";
import { ErrorBox, Field, Loading, Rupee, btnPrimary, inputCls } from "@/components/ui/form";
import { loc, paiseToRupees, rupeesToPaise } from "@/lib/loc";

const money = z.coerce.number({ invalid_type_error: "v.number" }).min(0, "v.notNegative");
const schema = z.object({
  name: z.string().trim().min(2, "v.required"),
  gp_id: z.string().min(1, "v.required"),
  village: z.string().trim().min(2, "v.required"),
  formation_date: z.string().optional(),
  vo_name: z.string().optional(),
  clf_name: z.string().optional(),
  bank_account: z.string().regex(/^(\d{9,18})?$/, "v.account").optional(),
  total_savings: money,
  existing_loan_outstanding: money,
  repayment_status: z.enum(["", "regular", "irregular", "overdue", "none"]),
});
type Form = z.infer<typeof schema>;

export function ShgFormPage() {
  const { id } = useParams();
  const editing = !!id;
  const { t, i18n } = useTranslation();
  const nav = useNavigate();
  const qc = useQueryClient();

  const gps = useQuery({ queryKey: ["gps"], queryFn: () => api<Page<Gp>>("/gps?size=200") });
  const shg = useQuery({ queryKey: ["shg", id], queryFn: () => api<Shg>(`/shgs/${id}`), enabled: editing });

  const { register, handleSubmit, reset, formState: { errors } } = useForm<Form>({
    resolver: zodResolver(schema),
    defaultValues: { total_savings: 0, existing_loan_outstanding: 0, repayment_status: "" },
  });

  useEffect(() => {
    if (shg.data) {
      const s = shg.data;
      reset({
        name: s.name, gp_id: s.gp_id, village: s.village, formation_date: s.formation_date ?? "",
        vo_name: s.vo_name ?? "", clf_name: s.clf_name ?? "", bank_account: "",
        total_savings: paiseToRupees(s.total_savings),
        existing_loan_outstanding: paiseToRupees(s.existing_loan_outstanding),
        repayment_status: s.repayment_status ?? "",
      });
    }
  }, [shg.data, reset]);

  const save = useMutation({
    mutationFn: (f: Form) => {
      const body = {
        ...f,
        formation_date: f.formation_date || null,
        vo_name: f.vo_name || null,
        clf_name: f.clf_name || null,
        bank_account: f.bank_account || undefined,
        repayment_status: f.repayment_status || null,
        total_savings: rupeesToPaise(f.total_savings),
        existing_loan_outstanding: rupeesToPaise(f.existing_loan_outstanding),
      };
      if (editing) {
        const { gp_id: _gp, ...rest } = body;
        void _gp;
        return patch<Shg>(`/shgs/${id}`, rest);
      }
      return post<Shg>("/shgs", body);
    },
    onSuccess: (s) => {
      toast.success(t("common.saved"));
      qc.invalidateQueries({ queryKey: ["shgs"] });
      qc.setQueryData(["shg", s.id], s);
      nav(`/shgs/${s.id}`, { replace: true });
    },
  });

  if (editing && shg.isPending) return <Loading />;

  return (
    <section className="mx-auto max-w-xl">
      <PageTitle title={t(editing ? "shg.editTitle" : "shg.newTitle")} back={editing ? `/shgs/${id}` : "/shgs"} />
      <Card className="p-5 sm:p-6"><form onSubmit={handleSubmit((f) => save.mutate(f))} className="space-y-5" noValidate>
        <Field label={t("shg.name")} error={errors.name?.message}>
          <input className={inputCls} {...register("name")} />
        </Field>
        <Field label={t("shg.gp")} error={errors.gp_id?.message}>
          <select className={inputCls} disabled={editing} {...register("gp_id")}>
            <option value="">{t("common.choose")}</option>
            {gps.data?.items.map((g) => <option key={g.id} value={g.id}>{loc(g, "name", i18n.language)}</option>)}
          </select>
        </Field>
        <Field label={t("shg.village")} error={errors.village?.message}>
          <input className={inputCls} {...register("village")} />
        </Field>
        <Field label={t("shg.formationDate")}>
          <input type="date" className={inputCls} {...register("formation_date")} />
        </Field>
        <Field label={t("shg.voName")}>
          <input className={inputCls} {...register("vo_name")} />
        </Field>
        <Field label={t("shg.clfName")}>
          <input className={inputCls} {...register("clf_name")} />
        </Field>
        <Field label={t("shg.bankAccount")} error={errors.bank_account?.message}
          hint={editing ? t("shg.bankAccountKeep", { masked: shg.data?.bank_account_masked ?? "-" }) : t("shg.bankAccountHint")}>
          <input className={inputCls} inputMode="numeric" autoComplete="off" {...register("bank_account")} />
        </Field>
        <Field label={t("shg.totalSavings")} error={errors.total_savings?.message}>
          <Rupee><input className={inputCls} inputMode="numeric" {...register("total_savings")} /></Rupee>
        </Field>
        <Field label={t("shg.loanOutstanding")} error={errors.existing_loan_outstanding?.message}>
          <Rupee><input className={inputCls} inputMode="numeric" {...register("existing_loan_outstanding")} /></Rupee>
        </Field>
        <Field label={t("shg.repayment")}>
          <select className={inputCls} {...register("repayment_status")}>
            <option value="">{t("common.choose")}</option>
            {(["regular", "irregular", "overdue", "none"] as const).map((r) => (
              <option key={r} value={r}>{t(`shg.repaymentStatus.${r}`)}</option>
            ))}
          </select>
        </Field>
        {save.error && <ErrorBox error={save.error} />}
        <button className={`${btnPrimary} w-full min-h-[56px] text-lg`} disabled={save.isPending}>
          <Save className="h-5 w-5" aria-hidden /> {t("common.save")}
        </button>
      </form></Card>
    </section>
  );
}
