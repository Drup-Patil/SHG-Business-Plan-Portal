import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { toast } from "sonner";
import { Landmark, MapPin, Pencil, Plus, Save, Trash2, X } from "lucide-react";
import { api, patch, post } from "@/api/client";
import type { Branch, Gp, Page } from "@/api/types";
import { PageTitle } from "@/components/PageTitle";
import { Button } from "@/components/ui/button";
import { Card, CardSkeletons, SectionTitle } from "@/components/ui/card";
import { ConfirmDialog } from "@/components/ui/dialog";
import { ErrorBox, Field, inputCls } from "@/components/ui/form";
import { errorText } from "@/lib/errors";
import { loc } from "@/lib/loc";
import { cn } from "@/lib/utils";

/** FR-12.5: Gram Panchayats and bank branches. */
export function AdminGeoPage() {
  const { t } = useTranslation();
  const gps = useQuery({ queryKey: ["gps"], queryFn: () => api<Page<Gp>>("/gps?size=200") });
  const branches = useQuery({ queryKey: ["branches"], queryFn: () => api<Page<Branch>>("/bank-branches?size=200") });
  return (
    <section className="space-y-6">
      <PageTitle title={t("admin.geo")} back="/admin" />
      <div>
        <SectionTitle icon={MapPin} className="mb-3">{t("geo.gps")}</SectionTitle>
        {gps.isPending ? <CardSkeletons count={2} /> : gps.isError ? <ErrorBox error={gps.error} /> : (
          <ul className="grid gap-3 sm:grid-cols-2">{gps.data.items.map((g) => <GpRow key={g.id} gp={g} />)}</ul>
        )}
      </div>
      <div>
        <SectionTitle icon={Landmark} className="mb-3">{t("geo.branches")}</SectionTitle>
        {branches.isPending ? <CardSkeletons count={2} /> : branches.isError ? <ErrorBox error={branches.error} /> : (
          <div className="space-y-3">
            {branches.data.items.map((b) => <BranchRow key={b.id} branch={b} gps={gps.data?.items ?? []} />)}
            <BranchRow branch={null} gps={gps.data?.items ?? []} />
          </div>
        )}
      </div>
    </section>
  );
}

function useDone() {
  const { t, i18n } = useTranslation();
  const qc = useQueryClient();
  return {
    ok: () => { qc.invalidateQueries({ queryKey: ["gps"] }); qc.invalidateQueries({ queryKey: ["branches"] }); toast.success(t("adm.saved")); },
    err: (e: unknown) => toast.error(errorText(e, i18n.language, t)),
  };
}

function GpRow({ gp }: { gp: Gp }) {
  const { t } = useTranslation();
  const [edit, setEdit] = useState(false);
  const [mr, setMr] = useState(gp.name_mr);
  const [en, setEn] = useState(gp.name_en);
  const done = useDone();
  const save = useMutation({ mutationFn: () => patch<Gp>(`/admin/gps/${gp.id}`, { name_mr: mr, name_en: en }), onSuccess: () => { setEdit(false); done.ok(); }, onError: done.err });
  return (
    <li>
      <Card className="space-y-2 p-4">
        {edit ? (
          <>
            <Field label={t("admin.nameMr")}><input className={inputCls} value={mr} onChange={(e) => setMr(e.target.value)} /></Field>
            <Field label={t("adm.nameEn")}><input className={inputCls} value={en} onChange={(e) => setEn(e.target.value)} /></Field>
            <div className="flex gap-2">
              <Button disabled={mr.trim().length < 2 || en.trim().length < 2 || save.isPending} onClick={() => save.mutate()}><Save className="h-5 w-5" aria-hidden /> {t("common.save")}</Button>
              <Button variant="ghost" onClick={() => setEdit(false)}><X className="h-5 w-5" aria-hidden /> {t("common.cancel")}</Button>
            </div>
          </>
        ) : (
          <div className="flex items-center justify-between gap-2">
            <div><p className="font-semibold">{gp.name_mr}</p><p className="text-sm text-stone-500">{gp.name_en} · {gp.code}</p></div>
            <Button variant="ghost" size="icon" aria-label={t("common.edit")} onClick={() => setEdit(true)}><Pencil className="h-5 w-5" aria-hidden /></Button>
          </div>
        )}
      </Card>
    </li>
  );
}

function BranchRow({ branch, gps }: { branch: Branch | null; gps: Gp[] }) {
  const { t, i18n } = useTranslation();
  const [edit, setEdit] = useState(false);
  const [f, setF] = useState({ bank_name: branch?.bank_name ?? "", branch_name: branch?.branch_name ?? "", ifsc: branch?.ifsc ?? "", gp_ids: branch?.gp_ids ?? [] });
  const [removing, setRemoving] = useState(false);
  const done = useDone();
  const save = useMutation({
    mutationFn: () => branch ? api<Branch>(`/admin/bank-branches/${branch.id}`, { method: "PUT", body: JSON.stringify(f) }) : post<Branch>("/admin/bank-branches", f),
    onSuccess: () => { setEdit(false); if (!branch) setF({ bank_name: "", branch_name: "", ifsc: "", gp_ids: [] }); done.ok(); },
    onError: done.err,
  });
  const del = useMutation({ mutationFn: () => api<void>(`/admin/bank-branches/${branch!.id}`, { method: "DELETE" }), onSuccess: done.ok, onError: done.err });
  const ok = f.bank_name.trim().length > 1 && f.branch_name.trim().length > 1 && /^[A-Z]{4}0[A-Z0-9]{6}$/.test(f.ifsc);
  const gpName = (id: string) => loc(gps.find((g) => g.id === id), "name", i18n.language);

  if (!edit) {
    return branch ? (
      <Card className="flex items-start justify-between gap-2 p-4">
        <div className="min-w-0">
          <p className="font-semibold">{branch.bank_name} – {branch.branch_name}</p>
          <p className="font-mono text-xs text-stone-500">{branch.ifsc}</p>
          <p className="text-sm text-stone-600">{t("geo.serves")}: {branch.gp_ids.map(gpName).join(", ") || "—"}</p>
        </div>
        <div className="flex shrink-0">
          <Button variant="ghost" size="icon" aria-label={t("common.edit")} onClick={() => setEdit(true)}><Pencil className="h-5 w-5" aria-hidden /></Button>
          <Button variant="ghost" size="icon" aria-label={t("common.delete")} onClick={() => setRemoving(true)}><Trash2 className="h-5 w-5 text-red-600" aria-hidden /></Button>
        </div>
        <ConfirmDialog open={removing} onOpenChange={setRemoving} title={t("geo.confirmDelete", { name: branch.branch_name })} confirmLabel={t("common.delete")} onConfirm={() => del.mutate()} />
      </Card>
    ) : (
      <Button variant="outline" className="w-full border-dashed" onClick={() => setEdit(true)}><Plus className="h-5 w-5" aria-hidden /> {t("geo.addBranch")}</Button>
    );
  }
  return (
    <Card className="space-y-3 p-4">
      <div className="grid gap-3 sm:grid-cols-3">
        <Field label={t("geo.bank")}><input className={inputCls} value={f.bank_name} onChange={(e) => setF({ ...f, bank_name: e.target.value })} /></Field>
        <Field label={t("geo.branch")}><input className={inputCls} value={f.branch_name} onChange={(e) => setF({ ...f, branch_name: e.target.value })} /></Field>
        <Field label="IFSC"><input className={cn(inputCls, "font-mono uppercase")} maxLength={11} value={f.ifsc} onChange={(e) => setF({ ...f, ifsc: e.target.value.toUpperCase() })} /></Field>
      </div>
      <fieldset>
        <legend className="mb-1.5 text-sm font-semibold text-stone-700">{t("geo.serves")}</legend>
        <div className="grid gap-2 sm:grid-cols-2">
          {gps.map((g) => (
            <label key={g.id} className="flex min-h-touch cursor-pointer items-center gap-3 rounded-xl bg-stone-50 px-3">
              <input type="checkbox" className="h-5 w-5 accent-brand-700" checked={f.gp_ids.includes(g.id)}
                onChange={() => setF({ ...f, gp_ids: f.gp_ids.includes(g.id) ? f.gp_ids.filter((x) => x !== g.id) : [...f.gp_ids, g.id] })} />
              {loc(g, "name", i18n.language)}
            </label>
          ))}
        </div>
      </fieldset>
      <div className="flex gap-2">
        <Button disabled={!ok || save.isPending} onClick={() => save.mutate()}><Save className="h-5 w-5" aria-hidden /> {t("common.save")}</Button>
        <Button variant="ghost" onClick={() => setEdit(false)}><X className="h-5 w-5" aria-hidden /> {t("common.cancel")}</Button>
      </div>
    </Card>
  );
}
