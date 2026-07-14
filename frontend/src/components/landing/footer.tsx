import { Sparkles } from "lucide-react";
import Link from "next/link";

const COLUMNS = [
  {
    heading: "Product",
    links: [
      { label: "Dashboard", href: "/dashboard" },
      { label: "Runs", href: "/runs" },
      { label: "Regressions", href: "/regressions" },
      { label: "Reports", href: "/reports" },
    ],
  },
  {
    heading: "Resources",
    links: [
      { label: "Architecture", href: "#architecture" },
      { label: "FAQ", href: "#faq" },
      { label: "Settings", href: "/settings" },
    ],
  },
];

export function Footer() {
  return (
    <footer className="border-t border-border px-6 py-12">
      <div className="mx-auto flex max-w-6xl flex-col gap-8 sm:flex-row sm:justify-between">
        <div className="max-w-xs space-y-3">
          <Link href="/" className="flex items-center gap-2">
            <div className="flex size-7 items-center justify-center rounded-lg bg-gradient-brand text-brand-foreground">
              <Sparkles className="size-4" />
            </div>
            <span className="text-sm font-semibold">Veris Studio</span>
          </Link>
          <p className="text-sm text-muted-foreground">
            The product experience for the Veris Model Regression Detection System.
          </p>
        </div>
        <div className="grid grid-cols-2 gap-8 sm:flex sm:gap-16">
          {COLUMNS.map((column) => (
            <div key={column.heading}>
              <p className="mb-3 text-sm font-medium">{column.heading}</p>
              <ul className="space-y-2">
                {column.links.map((link) => (
                  <li key={link.label}>
                    <Link href={link.href} className="text-sm text-muted-foreground hover:text-foreground">
                      {link.label}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </div>
      <div className="mx-auto mt-10 max-w-6xl border-t border-border pt-6 text-xs text-muted-foreground">
        © {new Date().getFullYear()} Veris. All rights reserved.
      </div>
    </footer>
  );
}
