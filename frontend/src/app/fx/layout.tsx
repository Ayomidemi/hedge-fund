import { canAccessCapital, normalizePeaseRole } from "@/lib/pease-role";
import { getServerUserProfile } from "@/lib/supabase/server";
import { FxShell } from "./FxShell";

export const metadata = { title: "Pease FX" };

export default async function FxLayout({ children }: { children: React.ReactNode }) {
  const user = await getServerUserProfile();
  return <FxShell org={user.orgName} admin={user.canSwitchProducts}
    primary={canAccessCapital(normalizePeaseRole(user.role)) ? "capital" : "invest"}>
    {children}
  </FxShell>;
}
