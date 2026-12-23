"use client";

import Link from "next/link";
import { theme } from "@/components/ui/theme";

const products = [
  { key: "capital", href: "/", label: "Capital" },
  { key: "invest", href: "/invest", label: "Invest" },
  { key: "fx", href: "/fx", label: "FX" },
] as const;

type ProductSwitcherProps = {
  active: "capital" | "invest" | "fx";
  primary?: "capital" | "invest";
  admin: boolean;
};

export function ProductSwitcher({ active, primary, admin }: ProductSwitcherProps) {
  return (
    <nav aria-label="Products" className="inline-flex items-center gap-1 rounded-lg border border-rule bg-paper p-1">
      {products.filter(({ key }) => admin || key === "fx" || key === (primary ?? active)).map(({ key, href, label }) => (
        <Link key={key} href={href} aria-current={active === key ? "page" : undefined}
          className={`rounded-md px-2.5 py-1 text-xs font-semibold tracking-wide transition ${active === key ? theme.navActive : theme.navIdle}`}>
          {label}
        </Link>
      ))}
    </nav>
  );
}
