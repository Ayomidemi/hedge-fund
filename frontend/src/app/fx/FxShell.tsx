"use client";

import { WorkspaceShell } from "@/components/shell/WorkspaceShell";

export function FxShell({ children, org, admin, primary }: {
  children: React.ReactNode;
  org: string | null;
  admin: boolean;
  primary: "capital" | "invest";
}) {
  return <WorkspaceShell product="fx" homeHref="/fx" primaryProduct={primary}
    navigationGroups={[{ label: "Workspace", items: [
      { label: "Trading desk", href: "/fx", icon: "overview" },
      { label: "Open positions", href: "/fx#positions", icon: "strategy" },
      { label: "Trade history", href: "/fx#history", icon: "journal" },
    ] }]}
    accountHref={primary === "invest" ? "/invest/profile" : "/settings"}
    accountHint="Your account" userOrgName={org} canSwitchProducts={admin}
    isItemActive={(pathname, href) => pathname === href}
    titleForPath={() => "Trading desk"}>
    {children}
  </WorkspaceShell>;
}
