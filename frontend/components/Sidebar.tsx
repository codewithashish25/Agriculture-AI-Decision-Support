"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import FieldStrip from "@/components/FieldStrip";
import { Icons, type IconName } from "@/components/Icons";
import { api } from "@/lib/api";
import type { ModuleStatus } from "@/types/predictions";

const LINKS: {
  href: string;
  label: string;
  key: keyof ModuleStatus | null;
  icon: IconName;
}[] = [
  { href: "/", label: "Overview", key: null, icon: "overview" },
  { href: "/crop", label: "Crop recommendation", key: "crop", icon: "crop" },
  { href: "/disease", label: "Disease detection", key: "disease", icon: "disease" },
  { href: "/yield", label: "Yield prediction", key: "yield", icon: "yield" },
  { href: "/price", label: "Market price", key: "price", icon: "price" },
  { href: "/methodology", label: "Methodology", key: null, icon: "methodology" },
];

export default function Sidebar() {
  const pathname = usePathname();
  const [status, setStatus] = useState<ModuleStatus | null>(null);

  useEffect(() => {
    api.status().then(setStatus).catch(() => setStatus(null));
  }, []);

  return (
    <nav className="nav" aria-label="Modules">
      <div className="nav-brand">
        <div className="nav-brand-row">
          <svg width="26" height="26" viewBox="0 0 24 24" fill="none" aria-hidden="true">
            <path d="M12 22V10" stroke="#f0c96a" strokeWidth="2" strokeLinecap="round" />
            <path d="M12 13c0-4 3-6.5 7-6.5 0 4-3 6.5-7 6.5Z" fill="#4c8f52" />
            <path d="M12 18c0-3.4-2.6-5.5-6-5.5 0 3.4 2.6 5.5 6 5.5Z" fill="#2f6b3c" />
          </svg>
          <span className="nav-brand-name">AgriAI</span>
        </div>
        <span className="nav-brand-sub">Decision support for Indian farms</span>
      </div>

      <ul className="nav-list">
        {LINKS.map((link) => {
          const ready = link.key && status ? status[link.key] : undefined;
          return (
            <li key={link.href}>
              <Link
                href={link.href}
                className="nav-link"
                aria-current={pathname === link.href ? "page" : undefined}
              >
                {Icons[link.icon]}
                {link.label}
                {link.key && (
                  <span
                    className={`nav-dot${ready ? " ready" : ""}`}
                    title={ready ? "Model loaded" : "Model not loaded"}
                  />
                )}
              </Link>
            </li>
          );
        })}
      </ul>

      <div className="nav-field" aria-hidden="true">
        <FieldStrip height={80} tone="dark" />
      </div>
      <div className="nav-foot">Four models, one interface.</div>
    </nav>
  );
}
