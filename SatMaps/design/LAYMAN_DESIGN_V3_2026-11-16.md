# SatMaps screens, design v3: built for a beginner

Owner, 16 Nov 2026: "these screens are not very layman friendly... Layman friendly doesn't mean only over simplifying the text... Also the visualization needs to be easy to follow, and the overall structure and flow." And, the same day: "I keep saying think about better data viz options and you keep ignoring it and keep using the same type everytime."

Revision 2 (16 Nov). Revision 1 limited step screens to four basic picture kinds. That was the same mistake again: easy to build, not chosen for the question. This revision picks the picture by the question each screen asks, from a wide set of forms, and says what was considered and why the choice was made.

Status (16 Nov 2026, after the owner saw the captures): built and audited as a **preview, not the default**. The clean look still opens on Tonight's read; the masthead's last item "Preview: new design" opens `#step/1`; the gallery is `#viz`. The pictures will be redrawn from new comps by the main session; the data wiring under them is audited (attr-satmaps-cloud-design-v3-audit-20261116-113).

This is the design. Builders implement it; they do not redesign it. Clean look only. No screen, panel or datapoint is removed: everything that exists stays reachable, one level down.

## 1. What is wrong today (from the 16 Nov captures)

1. **No path.** Five pages, sixteen sub-screens, each a pile of cards. Nothing says where to start, what comes next, or when you are finished.
2. **The same few chart types everywhere.** Bars, dots on scales, grids of numbers. The form was chosen because it was to hand, not because it shows the answer.
3. **Charts that need a statistician.** A bar, a whisker and a ring in each of thirty cells; two 3x3 tables of counts.
4. **Screens contradict themselves.** The stock page for TEXINFRA says "buy next open, 304 shares", then "REJECTED", then "wait".
5. **Two dates double every page.**
6. **Words from the workshop.** Playbook, pooled, liquid, breadth, footprint, surge.

## 2. Structure and flow: one evening, five questions

The tool opens on a guided evening. A step bar across the top shows five steps, the one you are on, and Next / Back. Each step is one screen that answers one question.

| Step | Question (the screen's title) | Answer, first thing on the screen |
|---|---|---|
| 1 | Is the market helping or hurting tonight? | One word (Helping / Mixed / Hurting) and one sentence |
| 2 | What moved today, and where is money going? | Three groups, three stocks |
| 3 | Which stocks are worth a look tonight? | A short list, or "None tonight" with the reason |
| 4 | If I buy this one: where, how much, and when am I wrong? | One stock, one picture of the plan in rupees |
| 5 | Has any of this actually worked? | The honest score so far |

Rules for every step screen:
- **Top third: the answer.** The question as the title, one verdict word in colour, one sentence of at most 25 words, and one hero picture.
- **Then two to four "why" pictures**, each answering one follow-up question that is written as its title.
- **First screen budget:** at most 170 words of prose on the first 1600 x 1000 screen with the first two why-pictures open, step bar included, labels drawn inside pictures not counted (main session, 16 Nov: pictures matter more than a tight fold).
- **Bottom: "See everything"**, links into the existing detailed screens for that step. Those screens stay.
- **One date line** per step: "Prices: 13 Nov. Older parts: 8 Nov." Older content sits in a closed drawer labelled with its date.
- **One status per stock, everywhere**: Nothing to do / Watch / Ready to buy tomorrow / Holding / Exit, decided by the engine's read. Older labels (rejected, wait, confidence) live inside "See everything" with their date.

## 3. How a picture is chosen

For every question: write the question, list at least three forms that could answer it, pick the one where the answer is visible as a shape before any number is read, and write down why. The picks below are the result. Every picture, whatever its form, carries the same beginner aids:

- a **title that is the takeaway** as a sentence;
- **one or two pointers drawn on the picture** ("you are here", "ready zone", "this is the risk");
- a **"how to read this" line**, at most 15 words;
- **hover or tap for the exact figures**, and a "show as table" switch;
- **motion with a purpose**: the picture draws itself in the order you should read it (for example the year fills in left to right and stops on today), once, and never loops;
- colour means one thing everywhere: teal helps you, amber is a warning, grey is context. One highlighted thing per picture; the rest is grey.

Money is in rupees on a Rs 1,50,000 account. Odds are counts out of 100, never bare multiples.

## 4. The five steps: question, forms considered, pick

### Step 1. Is the market helping or hurting tonight?

| Question | Considered | Pick and why |
|---|---|---|
| Hero: what kind of market is this, and how long has it been so? | line of the breadth number; thermometer; **calendar of the year** | **Year calendar**: one small square per trading day, weeks as columns, coloured Helping / Mixed / Hurting, today ringed. Spells show up as blocks of colour; nobody has to read an axis. A large word and "5 days running" sit beside it. |
| Is the strength new or old? | three numbers; grouped bars; **nested trend bars** | **Three nested bars**: stocks above their short, medium and long trend, out of 100, drawn inside one another. Short longer than long reads at once as "strength is new". |
| What usually comes next? | 3x3 table of counts; sentence; **flow ribbons** | **Ribbons** from "Mixed today" to "next week": three bands whose thickness is how often each followed, labelled "74 of 100 stayed mixed". Replaces the table. |
| Are more stocks breaking out than breaking down? | two numbers; line; **mirrored bars** | **Mirrored bars** over 60 days: new highs up in teal, new lows down in amber, today labelled. |
| How long do spells like this last? | sentence; histogram; **row of past spells** | **Past spells as bars of their own length**, this one marked, median labelled. |

### Step 2. What moved today, and where is money going?

| Question | Considered | Pick and why |
|---|---|---|
| Hero: where did the money go today? | ranked bars; table; **market map** | **Market map**: one box per industry group, size by money traded, colour by today's move, names on the boxes. Big and bright is where the money went. |
| Which groups are climbing over the weeks, not just today? | bars of 20-day return; small lines; **rank race** | **Rank race**: lines of group rank over the last 12 weeks, the three biggest climbers in colour and named at the right edge, the rest grey. Can replay week by week. |
| Did the whole group move, or one stock? | "9 of 10 up"; segment strip; **dot rows** | **Dot rows**: one row per leading group, one dot per member at its move today. A tight cluster to the right means the group moved together; one far dot means a single stock. |
| Which stocks were unusually busy, and was it buying or selling? | two lists; **busy map** | **Busy map**: each stock a dot, across = how many times its usual trading, up = its move today; corners labelled "bought hard", "sold hard", "quiet". The ten furthest out are named. |
| Is money rotating between groups? | arrows in a table; **rotation wheel** | **Four labelled quarters** (leading, fading, lagging, improving) with a short tail behind each group showing where it came from over four weeks. Top five named. |

### Step 3. Which stocks are worth a look tonight?

| Question | Considered | Pick and why |
|---|---|---|
| Hero: who is close to a buy, and who has already run? | ranked list; cards; **candidate map** | **Candidate map**: each candidate a named dot; across = distance from its buy-above price in "usual daily moves" (left: not there yet; middle band shaded "ready zone"; right: "already ran"); up = strength. It shows late entries, the owner's known leak, as dots on the right. The list sits under it, in the same order. |
| Why so few? | sentence; **narrowing funnel** | **Funnel**: 1,030 actively traded stocks, then each test in plain words with how many remain, as a band that narrows. The last band is tonight's list. |
| What do they look like? | table of numbers; **mini price charts** | **Mini price charts**, one per candidate, same scale rule, the resting area shaded and the buy-above line drawn; six per row. |
| How have stocks like these done? | one average bar; 100 squares; **dot pile of past trades** | **Dot pile**: 50 dots, each standing for 2 of every 100 past trades of this kind in this market, piled along a rupee scale (made or lost per Rs 100 risked). Loss dots amber left of zero, gain dots teal. The lopsidedness is the answer; the average is one marked tick. |
| What is being tested right now? | text; **progress rings** | One ring per paper test: trades finished of the number needed. |

### Step 4. If I buy this one: where, how much, and when am I wrong?

| Question | Considered | Pick and why |
|---|---|---|
| Hero: what is the plan? | three numbers; line with three lines; **price chart with the trade drawn on it** | **Price chart with two boxes**: an amber box from buy-above down to the exit price labelled "risk Rs 1,470", a teal box up to the first target labelled "aim Rs 4,400", the buy line labelled. The shape of the trade, small risk under a larger aim, is visible at once. |
| How much of my money is in this? | "25% of account"; **the account as one bar** | **Account bar**: Rs 1,50,000 as one long bar; the slice this trade uses is marked, and inside it the sliver you lose if wrong. |
| What usually happens after a buy like this? | one average; 100 squares; **path fan** | **Path fan**: day 0 to day 20 after the buy, the middle path as a line, a darker band where half of past trades went and a lighter band for most; the exit price drawn across. It shows that losers usually fail early. |
| Is its group and the market behind it? | two thermometers; **this stock among its peers** | **Peer row**: every stock of its group as a dot on its 20-day move, this one highlighted and named; under it the same for its group among all groups. |
| When would the plan change? | bullets; **a timeline** | **Timeline of the next 20 days** with the rules marked where they bite: "exit if it closes below Rs X", "if it has not moved by day 7, leave". |

### Step 5. Has any of this actually worked?

| Question | Considered | Pick and why |
|---|---|---|
| Hero: how much has been proven? | a sentence; a table of tiers; **every tested setup as a square** | **487 squares**: one per setup tested; teal = made money, grey = better than random but no money, amber = no advantage. After the 16 Nov correction: no teal. The answer is the colour of the whole block. |
| What changed when the trap was removed? | before/after numbers; paired bars; **before-and-after connectors** | **Connectors**: for each headline result a dot before and a dot after joined by a line, on one rupee scale with zero marked. The long lines are the results that were inflated. |
| Which ideas came closest? | table; **results on one line** | **One scale, every study a marker with its likely range**, zero drawn boldly; those whose range touches zero are grey, labelled in plain words. |
| How are the paper tests doing? | bars; **money lines** | When trades have closed: one line per test of what Rs 1,50,000 would have become, against "holding everything". Until then: the rings from Step 3. |
| How have my own calls gone? | table; **call timeline** | A strip in time, one mark per past call, up or down by its result, when the track record is ready. |

## 5. Words

| Workshop | On the screen |
|---|---|
| playbook | kind of setup |
| pooled, all markets | all market conditions together |
| liquid stock | actively traded stock |
| breadth, % above 50-day | stocks in an uptrend, out of 100 |
| normal day, ADR | its usual daily move |
| per ₹1 risked, R | rupees made per Rs 100 risked |
| footprint, accumulation | signs of steady buying |
| surge (Reactor) | unusually busy today |
| beats random only | better than picking at random, but has not made money |
| stop | exit price if wrong |
| trigger | buy-above price |

## 6. Order of build

1. **A picture gallery first** (route `#viz`): every picked picture above, drawn on real 13 Nov data, each beside the plain form it replaces, so the choice can be seen and judged before screens are assembled. Captures go to the owner.
2. The step bar, then Steps 3 and 4 (the two used to act), then 1, 2 and 5.
3. Then the detailed screens adopt the same pictures where they ask the same questions; none removed.

Two pictures need data that does not exist yet and get a small data build first: the dot pile (the spread of past trade results per kind of setup and market) and the path fan (how past trades moved day by day after the buy).

Done means: a person who has never seen the tool can say, within ten seconds on each step, what the answer is and what to click next; no two steps lead with the same form; no step screen shows two statuses for one stock; every number is checked against its data file by a verifier.
