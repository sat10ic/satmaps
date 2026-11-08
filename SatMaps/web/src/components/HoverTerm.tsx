import { useId, type ReactNode } from "react";
export function HoverTerm({ children, term, detail }: { children: ReactNode; term: string; detail?: ReactNode }) {
  const id = useId();
  return <span className="hover-term" tabIndex={0} aria-describedby={id}>{children}<span id={id} role="tooltip" className="hover-card"><b>{term}</b>{detail && <span>{detail}</span>}</span></span>;
}
