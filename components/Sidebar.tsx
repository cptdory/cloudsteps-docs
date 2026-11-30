"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";

export type NavManual = { slug: string; role: string; sections: { id: string; text: string }[] };

export default function Sidebar({ manuals }: { manuals: NavManual[] }) {
  const pathname = usePathname();
  return (
    <nav className="sidebar" aria-label="Manuals">
      <div className="sidebar-group-title">User manuals</div>
      {manuals.map((m) => {
        const active = pathname === `/docs/${m.slug}`;
        return (
          <div key={m.slug}>
            <Link href={`/docs/${m.slug}`} className={`nav-link ${active ? "active" : ""}`}>{m.role}</Link>
            {active && (
              <div className="nav-sub">
                {m.sections.map((s) => (
                  <a key={s.id} href={`#${s.id}`}>{s.text}</a>
                ))}
              </div>
            )}
          </div>
        );
      })}
    </nav>
  );
}
