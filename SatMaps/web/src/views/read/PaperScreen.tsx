/* 16 Nov 2026: the strip here also draws the seasoned-cohort read (paper_read_cohorts.json): per lane a thinner bar for seasoned stocks
   only, the newly-liquid rows still waiting, and the rule in one line. Tonight's read keeps the plain strip.
   PROOF › Forward paper (15 Nov 2026): the paper-ledger strip of Tonight's read as its own sub-tab of the Proof page, beside LAB
   (spec section 14, screen 5: the forward-paper judge). Same component, same files; nothing else on this page. */
import { Masthead } from "@/components/nav/MastNav";
import { HonestyLine } from "@/components/foundation/HonestyLine";
import "@/views/desk/desk-clean.css";
import { PaperStrip } from "./PaperStrip";
import { PaperAccounts } from "./PaperAccounts";
import { dayShort, usePolyRead } from "./polyRead";
import "./read.css";
import "@/views/clean/kit.css";
import { CARD_SRC, DataDate } from "@/views/clean/dates";

export function PaperScreen({ onNav }: { onNav: (t: string) => void }) {
  /* 16 Nov tier correction (poly_read.json board.correction): the replay result the leader lanes test was downgraded; the lanes are the test now */
  const C = usePolyRead()?.board?.correction;
  const notes = C ? { asym: `The replay result these lanes test was downgraded on ${dayShort(C.date)}; these lanes are now the test.` } : undefined;
  return (
    <div className="satmaps-app dc-root" data-screen="paper-clean" data-look="clean">
      <div className="sm-root"><Masthead current="paper" onNav={onNav} /></div>
      <HonestyLine screen="paper" el="PP-HON" what="every forward paper lane" doText="wait for a lane's bar to fill before trusting it" files={["paper_ledger.json", "paper_ledger_asym.json", "paper_ledger_who.json", "paper_ledger_wave.json"]} primary="paper_ledger_asym.json" />
      <main className="dc pp" data-el="PP">
        <header className="rd-top"><div className="rd-headl"><h1>Forward paper</h1><p className="dc-meta">The judge for every study: trades recorded after each rule was frozen. A lane is read only when its bar fills.</p></div></header>
        <section className="dc-card rd-card" data-el="PP-ACCOUNTS"><header className="dc-card-h"><div><h2>Paper accounts</h2><p className="dc-sub">Eight ₹1,50,000 accounts, each following one fixed rule (four from the 16 Nov close, four from the 17 Nov close)</p></div><DataDate src={CARD_SRC["PP-ACCOUNTS"]} /></header><PaperAccounts el="PP-PA" /></section>
        <section className="dc-card rd-card" data-el="PP-CARD"><header className="dc-card-h"><div><h2>Every paper lane</h2></div><DataDate src={CARD_SRC["PP-CARD"]} /></header><PaperStrip el="PP-PAPER" cohorts notes={notes} /></section>
      </main>
    </div>);
}
