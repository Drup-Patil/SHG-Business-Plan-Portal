import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { useTranslation } from "react-i18next";
import { Save, UserPlus, X } from "lucide-react";
import { toast } from "sonner";
import { z } from "zod";
import { post } from "@/api/client";
import type { Member } from "@/api/types";
import { ErrorBox, Field, btnPrimary, btnSecondary, inputCls } from "@/components/ui/form";

const schema = z.object({
  name: z.string().trim().min(2, "v.required"),
  age: z.union([z.literal(""), z.coerce.number().int().min(18, "v.age").max(100, "v.age")]),
  mobile: z.string().regex(/^([6-9]\d{9})?$/, "v.mobile"),
  education: z.string().optional(),
  skills: z.string().optional(),
  role_in_shg: z.enum(["president", "secretary", "treasurer", "member"]),
  consent: z.boolean(),
});
type Form = z.infer<typeof schema>;

export function MemberForm({ shgId, onDone }: { shgId: string; onDone: () => void }) {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const { register, handleSubmit, formState: { errors } } = useForm<Form>({
    resolver: zodResolver(schema),
    defaultValues: { age: "", mobile: "", role_in_shg: "member", consent: false },
  });
  const save = useMutation({
    mutationFn: (f: Form) => post<Member>(`/shgs/${shgId}/members`, {
      ...f,
      age: f.age === "" ? null : f.age,
      mobile: f.mobile || null,
      education: f.education || null,
      skills: (f.skills ?? "").split(",").map((s) => s.trim()).filter(Boolean),
    }),
    onSuccess: () => {
      toast.success(t("member.added"));
      qc.invalidateQueries({ queryKey: ["members", shgId] });
      qc.invalidateQueries({ queryKey: ["shg", shgId] });
      onDone();
    },
  });

  return (
    <form onSubmit={handleSubmit((f) => save.mutate(f))} className="space-y-4 rounded-2xl border-2 border-brand-200 bg-white p-5 shadow-card animate-fade-up" noValidate>
      <h3 className="flex items-center gap-2 font-display text-lg font-bold"><UserPlus className="h-6 w-6 text-brand-700" aria-hidden /> {t("member.addTitle")}</h3>
      <Field label={t("member.name")} error={errors.name?.message}>
        <input className={inputCls} {...register("name")} />
      </Field>
      <Field label={t("member.age")} error={errors.age?.message}>
        <input className={inputCls} inputMode="numeric" {...register("age")} />
      </Field>
      <Field label={t("member.mobile")} error={errors.mobile?.message}>
        <input className={inputCls} type="tel" inputMode="numeric" maxLength={10} {...register("mobile")} />
      </Field>
      <Field label={t("member.education")}>
        <input className={inputCls} {...register("education")} />
      </Field>
      <Field label={t("member.skills")} hint={t("member.skillsHint")}>
        <input className={inputCls} {...register("skills")} />
      </Field>
      <Field label={t("member.role")}>
        <select className={inputCls} {...register("role_in_shg")}>
          {(["president", "secretary", "treasurer", "member"] as const).map((r) => (
            <option key={r} value={r}>{t(`member.roles.${r}`)}</option>
          ))}
        </select>
      </Field>
      <label className="flex min-h-touch cursor-pointer items-start gap-3 rounded-xl border border-marigold-200 bg-marigold-50 p-4">
        <input type="checkbox" className="mt-0.5 h-6 w-6 accent-brand-700" {...register("consent")} />
        <span>{t("member.consentText")}</span>
      </label>
      {save.error && <ErrorBox error={save.error} />}
      <div className="grid grid-cols-2 gap-3">
        <button type="button" className={btnSecondary} onClick={onDone}>
          <X className="h-5 w-5" aria-hidden /> {t("common.cancel")}
        </button>
        <button className={btnPrimary} disabled={save.isPending}>
          <Save className="h-5 w-5" aria-hidden /> {t("common.save")}
        </button>
      </div>
    </form>
  );
}
