/* One story, one row. Mirrors web/tools/notify.py (overlaps, merge_stories, plain_name, _exit_facts, LENS_WORDS) so the screen and the
   notifications merge alerts the same way: same session and state, member sets overlap (Jaccard >= 0.5, or one set inside the other),
   the highest-priority lens heads the story (super > sub > emergent > industry), the rest are "also seen as". Keep the two in step. */
export interface AlertEv {
  session: string; lens: string; group: string; name: string; state: string; reason?: string; score?: number | null; members?: string[];
  leaders?: { s: string; hint?: string }[]; leaderDdAdr?: number | null; leaderDdPct?: number | null; exc3?: number | null; medAdr?: number | null; dist3?: number | null;
}
export interface Story extends AlertEv { also: { lens: string; name: string; group: string }[]; storyScore: number | null }

export const LENS_PRIORITY = ["super", "sub", "emergent", "industry"];
export const LENS_WORDS: Record<string, string> = { super: "theme", sub: "sub-industry", emergent: "data-found cluster", industry: "industry" };
const PLAIN_NAMES: Record<string, string> = {
  "Computers - Software & Consulting": "IT", "IT - Software": "IT", "IT - Services": "IT services", "IT Enabled Services": "IT services",
  "Public Sector Bank": "PSU banks", "Private Sector Bank": "Private banks", "PSU Banks & PSU Lenders": "PSU banks and lenders", "Banks": "Banks",
  "Pharmaceuticals": "Pharma", "Pharmaceuticals & Biotechnology": "Pharma", "Aerospace & Defense": "Defence", "Defence & Shipbuilding": "Defence",
  "Cement & Cement Products": "Cement", "Residential, Commercial Projects": "Real estate", "Telecom - Cellular & Fixed line services": "Telecom",
  "Non Banking Financial Company (NBFC)": "NBFCs", "Auto Components & Equipments": "Auto parts", "Passenger Cars & Utility Vehicles": "Cars",
  "Housing Finance Company": "Housing finance", "Heavy Electrical Equipment": "Heavy electricals", "Hotels & Resorts": "Hotels",
  "E-Retail/ E-Commerce": "E-commerce", "Refineries & Marketing": "Oil refiners", "Stockbroking & Allied": "Brokers", "Capital Markets": "Capital markets",
  "Iron & Steel": "Steel", "Iron & Steel Products": "Steel products", "Tea & Coffee": "Tea and coffee", "Dairy Products": "Dairy",
  "Other Agricultural Products": "Farm products", "Agri & Rural Staples": "Agri and rural staples", "Breweries & Distilleries": "Liquor and spirits",
};
export const plainName = (name: string) => String(name).split(" + ").map((x) => PLAIN_NAMES[x.trim()] ?? x.trim()).join(" + ");

export function overlaps(a: string[] | undefined, b: string[] | undefined, jaccard = 0.5): boolean {
  const A = new Set(a ?? []), B = new Set(b ?? []);
  if (!A.size || !B.size) return false;
  let inter = 0; A.forEach((x) => { if (B.has(x)) inter++; });
  return inter === A.size || inter === B.size || inter / (A.size + B.size - inter) >= jaccard;
}

export function mergeStories(events: AlertEv[], lensPriority: string[] = LENS_PRIORITY, jaccard = 0.5): Story[] {
  const pri = (e: AlertEv) => { const i = lensPriority.indexOf(e.lens); return i < 0 ? lensPriority.length : i; };
  // Python sorts by Unicode code point, independently of the machine's locale.
  const textOrder = (a: string, b: string) => {
    const A = Array.from(a, (c) => c.codePointAt(0)!), B = Array.from(b, (c) => c.codePointAt(0)!);
    for (let i = 0; i < Math.min(A.length, B.length); i++) if (A[i] !== B[i]) return A[i]! - B[i]!;
    return A.length - B.length;
  };
  const order = events.slice().sort((a, b) => textOrder(a.session, b.session) || textOrder(a.state, b.state) || pri(a) - pri(b) || (b.score ?? -1e9) - (a.score ?? -1e9) || textOrder(a.name, b.name));
  const parent = order.map((_, i) => i);
  const root = (start: number) => {
    let i = start;
    while (parent[i] !== i) { parent[i] = parent[parent[i]!]!; i = parent[i]!; }
    return i;
  };
  for (let i = 0; i < order.length; i++) for (let j = 0; j < i; j++) {
    const a = order[i]!, b = order[j]!;
    if (a.session === b.session && a.state === b.state && overlaps(a.members, b.members, jaccard)) {
      const left = root(i), right = root(j);
      parent[Math.max(left, right)] = Math.min(left, right);
    }
  }
  // An index-keyed array, not a Map: the merge must transpile unchanged to ES5 (the parity test downlevels the file).
  const components: AlertEv[][] = [];
  order.forEach((e, i) => { const key = root(i); (components[key] || (components[key] = [])).push(e); });
  return components.filter((c): c is AlertEv[] => Boolean(c)).map((comp) => {
    const head = comp[0]!, also = comp.slice(1);
    const sc = [head, ...also].map((x) => x.score).filter((x): x is number => x != null);
    return { ...head, also: also.map((x) => ({ lens: x.lens, name: x.name, group: x.group })), storyScore: sc.length ? Math.max(...sc) : null };
  });
}

const pct = (x: number) => Math.max(1, Math.round(Math.abs(x)));
/* The plain reasons an exit watch fired, strongest first (notify.py _exit_facts). */
export function exitFacts(e: AlertEv): string[] {
  const out: string[] = [];
  if (e.leaderDdAdr != null && e.leaderDdAdr >= 1.5 && e.leaderDdPct != null) out.push(`its top stocks are down about ${pct(e.leaderDdPct)}% from their recent high`);
  if (e.exc3 != null && e.medAdr && e.exc3 <= -1.5 * e.medAdr) out.push(`the group is about ${pct(e.exc3)}% behind the market over 3 days`);
  if (e.dist3 != null && e.dist3 >= 30) out.push("an unusual share of its stocks are closing weak");
  return out.length ? out : ["its momentum is fading"];
}
export const alsoSeen = (s: Story) => (s.also.length ? "Also seen as: " + s.also.map((x) => `${plainName(x.name)} (${LENS_WORDS[x.lens] ?? x.lens})`).join(", ") + "." : "");
