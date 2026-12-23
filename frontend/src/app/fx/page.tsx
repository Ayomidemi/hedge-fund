import { getFxDesk } from "@/lib/api";
import { getServerAccessToken } from "@/lib/supabase/server";
import { TradingDesk } from "./TradingDesk";

export default async function FxPage() {
  const accessToken = await getServerAccessToken();
  const initial = await getFxDesk({ accessToken, signal: AbortSignal.timeout(6500) }).catch(() => null);
  return <TradingDesk initial={initial} />;
}
