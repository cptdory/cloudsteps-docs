import Link from "next/link";
import { getAllManuals } from "@/lib/manuals";

export default function Home() {
  const manuals = getAllManuals();
  return (
    <main className="home">
      <section className="hero">
        <h1>Cloud Requisition Management Docs</h1>
        <p>
          Step-by-step guides for every role, from creating a requisition to receiving goods. Pick your role to get
          started, or press <kbd>Ctrl K</kbd> to search.
        </p>
        <Link className="btn" href={`/docs/${manuals[0].slug}`}>
          Get started
        </Link>
      </section>
      <section id="roles" className="cards">
        {manuals.map((m) => (
          <Link key={m.slug} href={`/docs/${m.slug}`} className="card">
            <h3>{m.role}</h3>
            <p>{m.description}</p>
            <span className="card-meta">{m.blocks.filter((b) => b.type === "h2").length} sections →</span>
          </Link>
        ))}
      </section>
    </main>
  );
}
