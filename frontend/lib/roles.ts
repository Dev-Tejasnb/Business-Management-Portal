/**
 * Centralized shop role definitions matching backend/app/core/roles.py and
 * backend/app/modules/staff/schemas.py (AssignableStaffRole).
 *
 * SHOP_OWNER cannot be assigned via regular staff creation or role-change
 * endpoints; ownership must be assigned via Shop Onboarding or Ownership Transfer.
 */

export type ShopRoleValue =
  | "shop_owner"
  | "shop_manager"
  | "staff"
  | "financial_staff";

export type AssignableStaffRoleValue =
  | "shop_manager"
  | "staff"
  | "financial_staff";

export interface RoleOption<T extends string = string> {
  value: T;
  label: string;
}

export const ASSIGNABLE_STAFF_ROLES: readonly RoleOption<AssignableStaffRoleValue>[] = [
  { value: "shop_manager", label: "Shop Manager" },
  { value: "staff", label: "Staff" },
  { value: "financial_staff", label: "Financial Staff" },
] as const;

export const ALL_SHOP_ROLES: readonly RoleOption<ShopRoleValue>[] = [
  { value: "shop_owner", label: "Shop Owner" },
  ...ASSIGNABLE_STAFF_ROLES,
] as const;

export const ROLE_BADGE_VARIANTS: Record<
  string,
  "default" | "success" | "warning" | "destructive" | "muted" | "info"
> = {
  shop_owner: "success",
  shop_manager: "info",
  staff: "default",
  financial_staff: "warning",
};

export function formatShopRole(role: string): string {
  const found = ALL_SHOP_ROLES.find((r) => r.value === role);
  if (found) return found.label;
  return role
    .replace(/_/g, " ")
    .replace(/\b\w/g, (l) => l.toUpperCase());
}
