import {
  BarChart3, BookOpen, LifeBuoy, ClipboardCheck, FileText, Home, Landmark, Settings, UserRound, Users,
  type LucideIcon,
} from "lucide-react";
import type { Role } from "@/api/types";

export type NavItem = { key: string; to: string; icon: LucideIcon; roles: Role[] | "all"; desc?: boolean };

const ALL_BUT_BANK: Role[] = ["shg_member", "shg_leader", "crp", "gp_officer", "block_officer", "admin"];

/** Navigation and home tiles, per role (S3). */
export const NAV: NavItem[] = [
  { key: "home", to: "/", icon: Home, roles: "all" },
  { key: "myShgs", to: "/shgs", icon: Users, roles: ALL_BUT_BANK, desc: true },
  { key: "newPlan", to: "/templates", icon: BookOpen, roles: ["shg_leader", "crp"], desc: true },
  { key: "plans", to: "/plans", icon: FileText, roles: ALL_BUT_BANK, desc: true },
  { key: "review", to: "/review", icon: ClipboardCheck, roles: ["crp"], desc: true },
  { key: "bankInbox", to: "/bank", icon: Landmark, roles: ["bank_officer"], desc: true },
  { key: "dashboard", to: "/dashboard", icon: BarChart3, roles: ["gp_officer", "block_officer", "admin"], desc: true },
  { key: "admin", to: "/admin", icon: Settings, roles: ["admin"], desc: true },
  { key: "support", to: "/support", icon: LifeBuoy, roles: ["shg_member", "shg_leader", "crp", "bank_officer", "gp_officer", "block_officer"] },
  { key: "profile", to: "/profile", icon: UserRound, roles: "all" },
];

export const navFor = (role: Role) => NAV.filter((n) => n.roles === "all" || n.roles.includes(role));

/** Bottom bar on phones: home, up to 3 role items, profile. */
export function bottomNavFor(role: Role): NavItem[] {
  const items = navFor(role);
  const middle = items.filter((n) => n.key !== "home" && n.key !== "profile").slice(0, 3);
  return [items[0], ...middle, items[items.length - 1]];
}
