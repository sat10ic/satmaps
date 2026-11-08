import { useMemo, useState } from "react";
import { Treemap, type TreemapNode } from "@/components/arc/treemap/treemap";
import { packToTreemap, fmtNum, type Pack } from "@/lib/pack";

/* Map = treemap of the pack's territories. Area is traded value; shade is 3-mo RS.
   Arc handles focus (drill into a branch) with a breadcrumb back — the exact
   drill/back task path the Flow audit demanded. */
export function MapView({ pack, onOpenSymbol }: { pack: Pack; onOpenSymbol: (symbol: string) => void }) {
  const data = useMemo(() => packToTreemap(pack), [pack]);
  const [focus, setFocus] = useState<string>("all");
  const [readout, setReadout] = useState<string>("");

  function nodeById(node: TreemapNode, id: string): TreemapNode | null {
    if (node.id === id) return node;
    for (const c of node.children ?? []) {
      const hit = nodeById(c, id);
      if (hit) return hit;
    }
    return null;
  }

  const focused = useMemo(() => nodeById(data, focus), [data, focus]);

  function membersOf(node: TreemapNode | null): string[] {
    if (!node) return [];
    const hasKids = !!(node as { children?: TreemapNode[] }).children;
    if (!hasKids) {
      // Leaf = sub-industry; its members come from the pack territory bearing that id.
      const terr = pack.territories.find((t) => t.sub_territories.some((s) => s.id === node.id));
      const sub = terr?.sub_territories.find((s) => s.id === node.id);
      return sub ? sub.members : (terr?.members ?? []);
    }
    // Branch: members from sub-territories, counted once (a name lives in one sub).
    return [...new Set((node as { children?: TreemapNode[] }).children!.flatMap((c) => membersOf(c)))];
  }

  return (
    <section className="satmaps-view" aria-label="Market map">
      <div className="satmaps-panel">
        <h2>Market map — tile size = traded value, shade = 3-mo relative strength</h2>
        <p className="satmaps-hint">
          Click a tile to drill in; click the breadcrumb to come back. Darker = stronger. Area means traded
          value, not strength — read both.
        </p>
        <Treemap
          data={asNode(data)}
          label="Industry treemap"
          height={520}
          colorLabel="3-mo relative strength"
          formatValue={(v) => fmtNum(v, 1)}
          formatColor={(v) => `${fmtNum(v, 1)} pp`}
          focus={focus}
          onFocusChange={(id) => setFocus(id)}
          className="satmaps-treemap"
        />
        {focus !== "all" && (
          <div className="satmaps-cohort">
            <strong>{focused?.label ?? focus}</strong>
            {(() => {
              const mem = membersOf(focused);
              return mem.length ? (
                <>
                  <div className="satmaps-num" style={{ marginTop: 4 }}>
                    {mem.length} names in cohort
                  </div>
                  <div className="satmaps-chiplist">
                    {mem.map((s) => (
                      <button key={s} type="button" className="satmaps-chip satmaps-num" onClick={() => onOpenSymbol(s)}>
                        {s}
                      </button>
                    ))}
                  </div>
                </>
              ) : null;
            })()}
          </div>
        )}
        <p className="satmaps-hint">{readout || "Point at a tile to read its exact value and band."}</p>
      </div>
    </section>
  );
}

/* Arc's Treemap props take its own TreemapNode type; our mapper returns the same shape. */
function asNode(data: ReturnType<typeof packToTreemap>): TreemapNode {
  return data as unknown as TreemapNode;
}
