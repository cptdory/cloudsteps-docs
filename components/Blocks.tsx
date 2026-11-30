import type { Block, Run } from "@/lib/manuals";
import ZoomImage from "./ZoomImage";

function Runs({ runs }: { runs: Run[] }) {
  return (
    <>
      {runs.map((r, i) => {
        let el: React.ReactNode = r.t;
        if (r.b) el = <strong>{el}</strong>;
        if (r.i) el = <em>{el}</em>;
        return <span key={i}>{el}</span>;
      })}
    </>
  );
}

const stepMatch = /^(Step\s+\d+\.?)\s*(.*)$/;

export default function Blocks({ blocks }: { blocks: Block[] }) {
  const out: React.ReactNode[] = [];
  for (let i = 0; i < blocks.length; i++) {
    const b = blocks[i];
    if (b.type === "li") {
      const items: Extract<Block, { type: "li" }>[] = [];
      while (i < blocks.length && blocks[i].type === "li") items.push(blocks[i++] as never);
      i--;
      const Tag = items[0].ordered ? "ol" : "ul";
      out.push(
        <Tag key={i} className="doc-list">
          {items.map((li, k) => (
            <li key={k} style={{ marginLeft: li.level * 20 }}>
              <Runs runs={li.runs} />
            </li>
          ))}
        </Tag>,
      );
    } else if (b.type === "h2" || b.type === "h3" || b.type === "h4") {
      const H = b.type;
      out.push(
        <H key={i} id={b.id} className="doc-heading">
          <a href={`#${b.id}`} className="anchor" aria-label="Link to section">#</a>
          {b.text}
        </H>,
      );
    } else if (b.type === "image") {
      out.push(<ZoomImage key={i} src={b.src} alt={b.alt} />);
    } else if (b.type === "callout") {
      out.push(
        <aside key={i} className="callout">
          <Runs runs={b.runs} />
        </aside>,
      );
    } else {
      const text = b.runs.map((r) => r.t).join("");
      if (/^(Note|Tip|Important|Warning)\s*:/i.test(text)) {
        const kind = text.split(":")[0].toLowerCase();
        out.push(
          <aside key={i} className={`callout ${kind === "warning" || kind === "important" ? "warn" : ""}`}>
            <Runs runs={b.runs} />
          </aside>,
        );
      } else if (stepMatch.test(text)) {
        // "Step 3. Fill in the General FastTab." -> badge + text
        const m = text.match(stepMatch)!;
        const first = b.runs[0];
        const rest: Run[] = [];
        let consumed = 0;
        for (const r of b.runs) {
          const start = consumed;
          consumed += r.t.length;
          if (consumed <= m[1].length) continue;
          const cut = Math.max(0, m[1].length - start);
          rest.push({ ...r, t: start < m[1].length ? r.t.slice(cut).trimStart() : r.t });
        }
        void first;
        out.push(
          <p key={i} className="step">
            <span className="step-badge">{m[1].replace(/\.$/, "")}</span>
            <span><Runs runs={rest} /></span>
          </p>,
        );
      } else {
        out.push(<p key={i}><Runs runs={b.runs} /></p>);
      }
    }
  }
  return <>{out}</>;
}
