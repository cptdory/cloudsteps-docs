import Sidebar from "@/components/Sidebar";
import { getAllManuals } from "@/lib/manuals";

export default function DocsLayout({ children }: { children: React.ReactNode }) {
  const nav = getAllManuals().map((m) => ({
    slug: m.slug,
    role: m.role,
    sections: m.blocks.flatMap((b) => (b.type === "h2" ? [{ id: b.id, text: b.text }] : [])),
  }));
  return (
    <div className="docs-shell">
      <Sidebar manuals={nav} />
      {children}
    </div>
  );
}
