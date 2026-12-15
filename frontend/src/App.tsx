import { Route, Routes } from "react-router-dom";
import { Layout } from "@/components/Layout";
import { RequireAuth } from "@/features/auth/RequireAuth";
import { AdminPage } from "@/pages/admin/AdminPage";
import { AdminTemplateEditPage } from "@/pages/admin/AdminTemplateEditPage";
import { AdminTemplatesPage } from "@/pages/admin/AdminTemplatesPage";
import { ComingSoonPage } from "@/pages/ComingSoonPage";
import { ConsentPage } from "@/pages/ConsentPage";
import { HomePage } from "@/pages/HomePage";
import { LandingPage } from "@/pages/LandingPage";
import { LoginPage } from "@/pages/LoginPage";
import { NotFoundPage } from "@/pages/NotFoundPage";
import { NotificationsPage } from "@/pages/NotificationsPage";
import { DashboardPage } from "@/pages/DashboardPage";
import { AdminSchemeEditPage, AdminSchemesPage } from "@/pages/admin/AdminSchemesPage";
import { AdminUserFormPage, AdminUsersPage } from "@/pages/admin/AdminUsersPage";
import { AdminSettingsPage } from "@/pages/admin/AdminSettingsPage";
import { AdminGeoPage } from "@/pages/admin/AdminGeoPage";
import { AdminAuditPage } from "@/pages/admin/AdminAuditPage";
import { AdminTicketsPage, SupportPage } from "@/pages/SupportPage";
import { PlanActualsPage } from "@/pages/plans/PlanActualsPage";
import { PlanListPage } from "@/pages/plans/PlanListPage";
import { PlanNewPage } from "@/pages/plans/PlanNewPage";
import { PlanSummaryPage } from "@/pages/plans/PlanSummaryPage";
import { PlanWizardPage } from "@/pages/plans/PlanWizardPage";
import { ProfilePage } from "@/pages/ProfilePage";
import { ShgFormPage } from "@/pages/shg/ShgFormPage";
import { ShgListPage } from "@/pages/shg/ShgListPage";
import { ShgProfilePage } from "@/pages/shg/ShgProfilePage";
import { TemplateDetailPage } from "@/pages/templates/TemplateDetailPage";
import { TemplateGalleryPage } from "@/pages/templates/TemplateGalleryPage";

const LATER: string[] = [];

export default function App() {
  return (
    <Routes>
      <Route path="/welcome" element={<LandingPage />} />
      <Route element={<Layout />}>
        <Route path="/login" element={<LoginPage />} />
        <Route element={<RequireAuth />}>
          <Route index element={<HomePage />} />
          <Route path="/consent" element={<ConsentPage />} />
          <Route path="/profile" element={<ProfilePage />} />
          <Route path="/shgs" element={<ShgListPage />} />
          <Route path="/shgs/new" element={<ShgFormPage />} />
          <Route path="/shgs/:id" element={<ShgProfilePage />} />
          <Route path="/shgs/:id/edit" element={<ShgFormPage />} />
          <Route path="/templates" element={<TemplateGalleryPage />} />
          <Route path="/templates/:id" element={<TemplateDetailPage />} />
          <Route path="/plans" element={<PlanListPage />} />
          <Route path="/plans/new" element={<PlanNewPage />} />
          <Route path="/plans/:id" element={<PlanSummaryPage />} />
          <Route path="/plans/:id/step/:step" element={<PlanWizardPage />} />
          <Route path="/plans/:id/v/:version" element={<PlanSummaryPage />} />
          <Route path="/plans/:id/actuals" element={<PlanActualsPage />} />
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/review" element={<PlanListPage key="review" queue="review" />} />
          <Route path="/bank" element={<PlanListPage key="bank" queue="bank" />} />
          <Route path="/notifications" element={<NotificationsPage />} />
          <Route path="/admin" element={<AdminPage />} />
          <Route path="/admin/templates" element={<AdminTemplatesPage />} />
          <Route path="/admin/templates/:id" element={<AdminTemplateEditPage />} />
          <Route path="/admin/users" element={<AdminUsersPage />} />
          <Route path="/admin/users/:id" element={<AdminUserFormPage />} />
          <Route path="/admin/schemes" element={<AdminSchemesPage />} />
          <Route path="/admin/schemes/:id" element={<AdminSchemeEditPage />} />
          <Route path="/admin/settings" element={<AdminSettingsPage />} />
          <Route path="/admin/geo" element={<AdminGeoPage />} />
          <Route path="/admin/audit" element={<AdminAuditPage />} />
          <Route path="/admin/tickets" element={<AdminTicketsPage />} />
          <Route path="/admin/tickets/:id" element={<AdminTicketsPage />} />
          <Route path="/support" element={<SupportPage />} />
          {LATER.map((p) => <Route key={p} path={p} element={<ComingSoonPage />} />)}
        </Route>
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}
