import type { Me, Shg } from "@/api/types";

export const canCreateShg = (me: Me) => me.role === "crp" || me.role === "admin";
export const canStartPlan = (me: Me) => me.role === "crp" || me.role === "shg_leader";

/** Mirrors backend ensure_can_edit_shg. */
export function canEditShg(me: Me, shg: Shg): boolean {
  if (me.role === "admin") return true;
  if (me.role === "crp") return shg.assigned_crp_id === me.id;
  if (me.role === "shg_leader")
    return me.scopes.some((s) => s.scope_type === "shg" && s.scope_id === shg.id);
  return false;
}
