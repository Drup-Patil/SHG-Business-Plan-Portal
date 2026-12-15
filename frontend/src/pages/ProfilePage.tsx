import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { toast } from "sonner";
import { Eye, EyeOff, KeyRound, LogOut, Phone, ShieldCheck } from "lucide-react";
import { post } from "@/api/client";
import { useAuth } from "@/features/auth/AuthContext";
import { Avatar } from "@/components/Avatar";
import { LanguagePicker } from "@/components/LanguagePicker";
import { PageTitle } from "@/components/PageTitle";
import { Button } from "@/components/ui/button";
import { Card, SectionTitle } from "@/components/ui/card";
import { ErrorBox, Field, inputCls } from "@/components/ui/form";

export function ProfilePage() {
  const { t } = useTranslation();
  const { me, signOut } = useAuth();
  const [cur, setCur] = useState("");
  const [next, setNext] = useState("");
  const [show, setShow] = useState(false);
  const change = useMutation({
    mutationFn: () => post("/me/password", { current_password: cur, new_password: next }),
    onSuccess: () => { toast.success(t("profile.passwordChanged")); signOut(); },
  });
  if (!me) return null;

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <PageTitle title={t("nav.profile")} />
      <Card className="flex items-center gap-4 overflow-hidden p-5">
        <Avatar name={me.name} className="h-16 w-16 text-2xl" />
        <div className="min-w-0">
          <p className="font-display text-xl font-bold">{me.name}</p>
          <p className="text-stone-600">{t(`roles.${me.role}`)}</p>
          <p className="mt-1 flex items-center gap-1 text-sm text-stone-500"><Phone className="h-4 w-4" aria-hidden /> {me.mobile_masked}</p>
        </div>
      </Card>

      <Card className="space-y-3 p-5">
        <SectionTitle>{t("lang.choose")}</SectionTitle>
        <LanguagePicker />
      </Card>

      {me.login_method === "password" ? (
        <Card className="space-y-4 p-5">
          <SectionTitle icon={KeyRound}>{t("profile.changePassword")}</SectionTitle>
          <Field label={t("profile.currentPassword")}>
            <input className={inputCls} type={show ? "text" : "password"} value={cur} onChange={(e) => setCur(e.target.value)} autoComplete="current-password" />
          </Field>
          <Field label={t("profile.newPassword")} hint={t("profile.passwordRule")}>
            <input className={inputCls} type={show ? "text" : "password"} value={next} onChange={(e) => setNext(e.target.value)} autoComplete="new-password" />
          </Field>
          <Button variant="ghost" type="button" onClick={() => setShow(!show)}>
            {show ? <EyeOff className="h-5 w-5" aria-hidden /> : <Eye className="h-5 w-5" aria-hidden />} {t(show ? "login.hidePassword" : "login.showPassword")}
          </Button>
          {change.error && <ErrorBox error={change.error} />}
          <Button className="w-full" disabled={!cur || next.length < 8 || change.isPending} onClick={() => change.mutate()}>
            {t("profile.savePassword")}
          </Button>
        </Card>
      ) : (
        <Card className="flex items-start gap-3 p-5">
          <ShieldCheck className="h-6 w-6 shrink-0 text-brand-700" aria-hidden />
          <p>{t("profile.otpNote")}</p>
        </Card>
      )}

      <Button variant="danger" size="lg" className="w-full" onClick={signOut}>
        <LogOut className="h-5 w-5" aria-hidden /> {t("common.logout")}
      </Button>
    </div>
  );
}
