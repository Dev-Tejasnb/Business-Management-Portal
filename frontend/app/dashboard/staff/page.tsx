"use client";

import { useState, useEffect, useCallback } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import { ProtectedRoute } from "@/components/protected-route";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription, DialogFooter, DialogTrigger } from "@/components/ui/dialog";
import { Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from "@/components/ui/table";
import { Select, SelectTrigger, SelectValue, SelectContent, SelectItem } from "@/components/ui/select";
import { toast } from "@/components/ui/use-toast";
import { staffApi, type CreateStaffPayload } from "@/lib/api";
import {
  ALL_SHOP_ROLES,
  ASSIGNABLE_STAFF_ROLES,
  ROLE_BADGE_VARIANTS,
  formatShopRole,
} from "@/lib/roles";
import { Plus, Search, Loader2, MoreHorizontal, Edit, Eye, UserPlus, ShieldCheck, ShieldX, Crown, Users, ChevronLeft, ChevronRight } from "lucide-react";

function formatDate(dateStr: string) {
  return new Date(dateStr).toLocaleDateString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function StaffManagementContent() {
  const { user } = useAuth();
  const router = useRouter();
  const searchParams = useSearchParams();

  // Get shop_id from URL params or user's current membership
  const shopIdParam = searchParams?.get("shop_id");
  const [shopId, setShopId] = useState<number | null>(shopIdParam ? parseInt(shopIdParam, 10) : null);
  const [myMembership, setMyMembership] = useState<any>(null);
  const [myShopId, setMyShopId] = useState<number | null>(null);

  const [staff, setStaff] = useState<any[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [search, setSearch] = useState("");
  const [roleFilter, setRoleFilter] = useState("");
  const [activeFilter, setActiveFilter] = useState<"true" | "false" | "">("");
  const [loading, setLoading] = useState(false);

  // Dialogs
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  const [createForm, setCreateForm] = useState<CreateStaffPayload>({ email: "", full_name: "", password: "", role: "staff" });
  const [createLoading, setCreateLoading] = useState(false);

  const [roleDialogOpen, setRoleDialogOpen] = useState(false);
  const [roleForm, setRoleForm] = useState<{ membership_id: number; role: CreateStaffPayload["role"] }>({ membership_id: 0, role: "staff" });
  const [roleLoading, setRoleLoading] = useState(false);

  const [openMenuId, setOpenMenuId] = useState<number | null>(null);
  const [viewMember, setViewMember] = useState<any | null>(null);
  const [editMember, setEditMember] = useState<{ membership_id: number; full_name: string } | null>(null);
  const [editLoading, setEditLoading] = useState(false);
  const [statusConfirm, setStatusConfirm] = useState<{
    membership_id: number;
    user_name: string;
    action: "activate" | "deactivate";
  } | null>(null);
  const [statusLoading, setStatusLoading] = useState(false);

  // Fetch my membership to determine shop access
  useEffect(() => {
    if (!shopId && user?.id) {
      // Try to get user's current shop membership
      // For now, we'll just require shop_id in URL
    }
  }, [user]);

  // Fetch shop from membership if no shopId in URL
  useEffect(() => {
    if (!shopId && user?.id && !myShopId) {
      // We need to redirect to a shop context or show shop selector
      // For now, we'll just check if user has a default shop
    }
  }, [user, shopId, myShopId]);

  const fetchStaff = useCallback(async () => {
    if (!shopId) return;
    setLoading(true);
    try {
      const res = await staffApi.listStaff(shopId, {
        page,
        page_size: pageSize,
        search: search || undefined,
        role: roleFilter || undefined,
        is_active: activeFilter === "" ? undefined : activeFilter === "true",
      });
      setStaff(res.items);
      setTotal(res.total);
    } catch (err: any) {
      toast({ title: "Error", description: err.message || "Failed to load staff", variant: "destructive" });
    } finally {
      setLoading(false);
    }
  }, [shopId, page, pageSize, search, roleFilter, activeFilter]);

  useEffect(() => {
    if (shopId) fetchStaff();
  }, [fetchStaff, shopId]);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    setPage(1);
    fetchStaff();
  };

  const handleCreateStaff = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!shopId) return;
    setCreateLoading(true);
    try {
      await staffApi.createStaff(shopId, createForm);
      toast({ title: "Success", description: "Staff member created" });
      setCreateDialogOpen(false);
      setCreateForm({ email: "", full_name: "", password: "", role: "staff" });
      fetchStaff();
    } catch (err: any) {
      toast({ title: "Error", description: err.message || "Failed to create staff", variant: "destructive" });
    } finally {
      setCreateLoading(false);
    }
  };

  const handleChangeRole = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!shopId) return;
    setRoleLoading(true);
    try {
      await staffApi.changeRole(shopId, roleForm.membership_id, roleForm.role);
      toast({ title: "Success", description: "Role updated" });
      setRoleDialogOpen(false);
      fetchStaff();
    } catch (err: any) {
      toast({ title: "Error", description: err.message || "Failed to change role", variant: "destructive" });
    } finally {
      setRoleLoading(false);
    }
  };

  const handleEditStaff = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!shopId || !editMember) return;
    setEditLoading(true);
    try {
      await staffApi.updateStaff(shopId, editMember.membership_id, { full_name: editMember.full_name });
      toast({ title: "Success", description: "Staff details updated" });
      setEditMember(null);
      fetchStaff();
    } catch (err: any) {
      toast({ title: "Error", description: err.message || "Failed to update staff", variant: "destructive" });
    } finally {
      setEditLoading(false);
    }
  };

  const handleConfirmStatusChange = async () => {
    if (!shopId || !statusConfirm) return;
    setStatusLoading(true);
    try {
      if (statusConfirm.action === "deactivate") {
        await staffApi.deactivateStaff(shopId, statusConfirm.membership_id);
        toast({ title: "Success", description: "Staff deactivated" });
      } else {
        await staffApi.activateStaff(shopId, statusConfirm.membership_id);
        toast({ title: "Success", description: "Staff activated" });
      }
      setStatusConfirm(null);
      fetchStaff();
    } catch (err: any) {
      toast({
        title: "Error",
        description: err.message || `Failed to ${statusConfirm.action} staff`,
        variant: "destructive",
      });
    } finally {
      setStatusLoading(false);
    }
  };

  const openRoleDialog = (membershipId: number, currentRole: string) => {
    const assignable = ASSIGNABLE_STAFF_ROLES.some((r) => r.value === currentRole)
      ? (currentRole as CreateStaffPayload["role"])
      : "staff";
    setRoleForm({ membership_id: membershipId, role: assignable });
    setRoleDialogOpen(true);
  };

  const totalPages = Math.ceil(total / pageSize);

  // If no shopId, show shop selector or redirect message
  if (!shopId) {
    return (
      <div className="container mx-auto py-8 flex flex-col items-center justify-center min-h-[60vh] text-center">
        <Users className="h-16 w-16 text-muted-foreground mb-4" />
        <h1 className="text-2xl font-bold mb-2">Select a Shop</h1>
        <p className="text-muted-foreground mb-6 max-w-md">
          Please select a shop to manage staff. Navigate from the Platform Shops page or add <code>?shop_id=X</code> to the URL.
        </p>
        <Button onClick={() => router.push("/platform/shops")}>
          <ChevronLeft className="mr-2 h-4 w-4" />
          Go to Platform Shops
        </Button>
      </div>
    );
  }

  return (
    <div className="container mx-auto py-8">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Shop Staff</h1>
          <p className="text-muted-foreground">Manage staff members for shop ID: {shopId}</p>
        </div>
        <Dialog open={createDialogOpen} onOpenChange={setCreateDialogOpen}>
          <DialogTrigger asChild>
            <Button onClick={() => setCreateDialogOpen(true)}>
              <UserPlus className="mr-2 h-4 w-4" />
              Add Staff
            </Button>
          </DialogTrigger>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Add Staff Member</DialogTitle>
              <DialogDescription>
                Creates a new user account and adds them as staff to this shop.
              </DialogDescription>
            </DialogHeader>
            <form onSubmit={handleCreateStaff}>
              <div className="grid gap-4 py-4">
                <div className="grid gap-2">
                  <label htmlFor="email" className="text-sm font-medium">Email</label>
                  <Input
                    id="email"
                    type="email"
                    value={createForm.email}
                    onChange={(e) => setCreateForm({ ...createForm, email: e.target.value })}
                    placeholder="staff@example.com"
                    required
                    disabled={createLoading}
                  />
                </div>
                <div className="grid gap-2">
                  <label htmlFor="full_name" className="text-sm font-medium">Full Name</label>
                  <Input
                    id="full_name"
                    value={createForm.full_name}
                    onChange={(e) => setCreateForm({ ...createForm, full_name: e.target.value })}
                    placeholder="John Doe"
                    required
                    disabled={createLoading}
                  />
                </div>
                <div className="grid gap-2">
                  <label htmlFor="password" className="text-sm font-medium">Password</label>
                  <Input
                    id="password"
                    type="password"
                    value={createForm.password}
                    onChange={(e) => setCreateForm({ ...createForm, password: e.target.value })}
                    placeholder="••••••••"
                    required
                    disabled={createLoading}
                    minLength={8}
                  />
                </div>
                <div className="grid gap-2">
                  <label htmlFor="role" className="text-sm font-medium">Role</label>
                  <Select value={createForm.role} onValueChange={(v) => setCreateForm({ ...createForm, role: v as CreateStaffPayload["role"] })}>
                    <SelectTrigger>
                      <SelectValue placeholder="Select role" />
                    </SelectTrigger>
                    <SelectContent>
                      {ASSIGNABLE_STAFF_ROLES.map((r) => (
                        <SelectItem key={r.value} value={r.value}>
                          {r.label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              </div>
              <DialogFooter>
                <Button type="button" variant="outline" onClick={() => setCreateDialogOpen(false)} disabled={createLoading}>
                  Cancel
                </Button>
                <Button type="submit" disabled={createLoading}>
                  {createLoading ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : null}
                  Add Staff
                </Button>
              </DialogFooter>
            </form>
          </DialogContent>
        </Dialog>
      </div>

      {/* Search and Filters */}
      <form onSubmit={handleSearch} className="flex flex-col sm:flex-row gap-4 mb-6">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder="Search by name or email..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="pl-9"
          />
        </div>
        <Select value={roleFilter} onValueChange={setRoleFilter}>
          <SelectTrigger className="w-full sm:w-[160px]">
            <SelectValue placeholder="All Roles" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="">All Roles</SelectItem>
            {ALL_SHOP_ROLES.map((r) => (
              <SelectItem key={r.value} value={r.value}>
                {r.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Select value={activeFilter} onValueChange={(v) => setActiveFilter(v as "true" | "false" | "")}>
          <SelectTrigger className="w-full sm:w-[160px]">
            <SelectValue placeholder="All Status" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="">All Status</SelectItem>
            <SelectItem value="true">Active</SelectItem>
            <SelectItem value="false">Inactive</SelectItem>
          </SelectContent>
        </Select>
      </form>

      {/* Staff Table */}
      <div className="rounded-md border">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Member</TableHead>
              <TableHead>Email</TableHead>
              <TableHead>Role</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Joined</TableHead>
              <TableHead className="text-right">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {loading ? (
              <TableRow>
                <TableCell colSpan={6} className="text-center py-8">
                  <Loader2 className="mx-auto h-6 w-6 animate-spin text-muted-foreground" />
                </TableCell>
              </TableRow>
            ) : staff.length === 0 ? (
              <TableRow>
                <TableCell colSpan={6} className="text-center py-8 text-muted-foreground">
                  No staff members found. Add your first staff member to get started.
                </TableCell>
              </TableRow>
            ) : (
              staff.map((member) => (
                <TableRow key={member.membership_id}>
                  <TableCell className="font-medium">{member.user_name}</TableCell>
                  <TableCell>{member.user_email}</TableCell>
                  <TableCell>
                    <Badge variant={ROLE_BADGE_VARIANTS[member.role] || "default"}>
                      {formatShopRole(member.role)}
                    </Badge>
                  </TableCell>
                  <TableCell>
                    <Badge variant={member.is_active ? "success" : "muted"}>
                      {member.is_active ? "Active" : "Inactive"}
                    </Badge>
                  </TableCell>
                  <TableCell>{formatDate(member.created_at)}</TableCell>
                  <TableCell className="text-right">
                    <div className="relative inline-block text-left">
                      <Button
                        variant="ghost"
                        size="icon"
                        aria-label={`Actions for ${member.user_name}`}
                        aria-expanded={openMenuId === member.membership_id}
                        onClick={() =>
                          setOpenMenuId(
                            openMenuId === member.membership_id ? null : member.membership_id
                          )
                        }
                        title="Actions"
                      >
                        <MoreHorizontal className="h-4 w-4" />
                      </Button>
                      {openMenuId === member.membership_id && (
                        <div className="absolute right-0 z-50 mt-1 w-48 rounded-md border bg-popover p-1 text-popover-foreground shadow-md">
                          <button
                            type="button"
                            className="flex w-full items-center gap-2 rounded-sm px-2 py-1.5 text-sm hover:bg-accent"
                            onClick={() => {
                              setOpenMenuId(null);
                              setViewMember(member);
                            }}
                          >
                            <Eye className="h-4 w-4" />
                            View Details
                          </button>
                          <button
                            type="button"
                            className="flex w-full items-center gap-2 rounded-sm px-2 py-1.5 text-sm hover:bg-accent"
                            onClick={() => {
                              setOpenMenuId(null);
                              setEditMember({
                                membership_id: member.membership_id,
                                full_name: member.user_name,
                              });
                            }}
                          >
                            <Edit className="h-4 w-4" />
                            Edit Name
                          </button>
                          <button
                            type="button"
                            disabled={!member.is_active || member.role === "shop_owner"}
                            className="flex w-full items-center gap-2 rounded-sm px-2 py-1.5 text-sm hover:bg-accent disabled:pointer-events-none disabled:opacity-50"
                            onClick={() => {
                              setOpenMenuId(null);
                              openRoleDialog(member.membership_id, member.role);
                            }}
                          >
                            <Crown className="h-4 w-4" />
                            Change Role
                          </button>
                          {member.is_active ? (
                            <button
                              type="button"
                              disabled={member.role === "shop_owner"}
                              className="flex w-full items-center gap-2 rounded-sm px-2 py-1.5 text-sm text-red-600 hover:bg-accent disabled:pointer-events-none disabled:opacity-50"
                              onClick={() => {
                                setOpenMenuId(null);
                                setStatusConfirm({
                                  membership_id: member.membership_id,
                                  user_name: member.user_name,
                                  action: "deactivate",
                                });
                              }}
                            >
                              <ShieldX className="h-4 w-4" />
                              Deactivate
                            </button>
                          ) : (
                            <button
                              type="button"
                              className="flex w-full items-center gap-2 rounded-sm px-2 py-1.5 text-sm text-green-600 hover:bg-accent"
                              onClick={() => {
                                setOpenMenuId(null);
                                setStatusConfirm({
                                  membership_id: member.membership_id,
                                  user_name: member.user_name,
                                  action: "activate",
                                });
                              }}
                            >
                              <ShieldCheck className="h-4 w-4" />
                              Activate
                            </button>
                          )}
                        </div>
                      )}
                    </div>
                  </TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between mt-4">
          <p className="text-sm text-muted-foreground">
            Page {page} of {totalPages} — {total} total
          </p>
          <div className="flex gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              disabled={page === 1 || loading}
            >
              <ChevronLeft className="mr-2 h-4 w-4" />
              Previous
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              disabled={page === totalPages || loading}
            >
              Next
              <ChevronRight className="ml-2 h-4 w-4" />
            </Button>
          </div>
        </div>
      )}

      {/* Change Role Dialog */}
      <Dialog open={roleDialogOpen} onOpenChange={setRoleDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Change Staff Role</DialogTitle>
            <DialogDescription>
              Select a new role for this staff member.
            </DialogDescription>
          </DialogHeader>
          <form onSubmit={handleChangeRole}>
            <div className="grid gap-4 py-4">
              <div className="grid gap-2">
                <label htmlFor="role" className="text-sm font-medium">New Role</label>
                <Select value={roleForm.role} onValueChange={(v) => setRoleForm({ ...roleForm, role: v as CreateStaffPayload["role"] })}>
                  <SelectTrigger>
                    <SelectValue placeholder="Select role" />
                  </SelectTrigger>
                  <SelectContent>
                    {ASSIGNABLE_STAFF_ROLES.map((r) => (
                      <SelectItem key={r.value} value={r.value}>
                        {r.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </div>
            <DialogFooter>
              <Button type="button" variant="outline" onClick={() => setRoleDialogOpen(false)} disabled={roleLoading}>
                Cancel
              </Button>
              <Button type="submit" disabled={roleLoading}>
                {roleLoading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                Update Role
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>

      {/* View Staff Dialog */}
      <Dialog open={!!viewMember} onOpenChange={(open) => !open && setViewMember(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Staff Member Details</DialogTitle>
          </DialogHeader>
          {viewMember && (
            <div className="space-y-2 text-sm">
              <p><span className="font-medium">Name:</span> {viewMember.user_name}</p>
              <p><span className="font-medium">Email:</span> {viewMember.user_email}</p>
              <p><span className="font-medium">Role:</span> {formatShopRole(viewMember.role)}</p>
              <p><span className="font-medium">Status:</span> {viewMember.is_active ? "Active" : "Inactive"}</p>
              <p><span className="font-medium">Joined:</span> {formatDate(viewMember.created_at)}</p>
            </div>
          )}
          <DialogFooter>
            <Button variant="outline" onClick={() => setViewMember(null)}>Close</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Edit Staff Name Dialog */}
      <Dialog open={!!editMember} onOpenChange={(open) => !open && setEditMember(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Edit Staff Member</DialogTitle>
          </DialogHeader>
          <form onSubmit={handleEditStaff}>
            <div className="grid gap-4 py-4">
              <div className="grid gap-2">
                <label htmlFor="edit_full_name" className="text-sm font-medium">Full Name</label>
                <Input
                  id="edit_full_name"
                  value={editMember?.full_name ?? ""}
                  onChange={(e) =>
                    editMember && setEditMember({ ...editMember, full_name: e.target.value })
                  }
                  minLength={2}
                  required
                  disabled={editLoading}
                />
              </div>
            </div>
            <DialogFooter>
              <Button type="button" variant="outline" onClick={() => setEditMember(null)} disabled={editLoading}>
                Cancel
              </Button>
              <Button type="submit" disabled={editLoading}>
                {editLoading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                Save Changes
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>

      {/* Activate / Deactivate Confirmation Dialog */}
      <Dialog open={!!statusConfirm} onOpenChange={(open) => !open && setStatusConfirm(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>
              {statusConfirm?.action === "deactivate" ? "Deactivate Staff Member" : "Activate Staff Member"}
            </DialogTitle>
            <DialogDescription>
              {statusConfirm?.action === "deactivate"
                ? `Are you sure you want to deactivate ${statusConfirm?.user_name}? They will immediately lose access to this shop.`
                : `Are you sure you want to reactivate ${statusConfirm?.user_name}?`}
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => setStatusConfirm(null)} disabled={statusLoading}>
              Cancel
            </Button>
            <Button
              type="button"
              variant={statusConfirm?.action === "deactivate" ? "destructive" : "default"}
              onClick={handleConfirmStatusChange}
              disabled={statusLoading}
            >
              {statusLoading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
              {statusConfirm?.action === "deactivate" ? "Confirm Deactivate" : "Confirm Activate"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}

export default function StaffManagementPage() {
  return (
    <ProtectedRoute>
      <StaffManagementContent />
    </ProtectedRoute>
  );
}