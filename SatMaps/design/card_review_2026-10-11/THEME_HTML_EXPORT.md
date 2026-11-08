# Trading - Metals actual rendered HTML export

Attribution-ID: attr-satmaps-theme-html-export-20261011-001

Extracted from the live SatMaps card at http://localhost:5199/ on 2026-10-11. Displayed market session: 2026-10-09.

- theme_current.html: standalone document with the current rendered card DOM, matched application CSS, one inline SVG, five embedded local fonts, and inert role=button controls. The native details disclosure remains available.
- theme_rendered_source.html: unmodified extracted card subtree for source inspection; it needs the application CSS to display correctly.

Structural validation: exact raw DOM round trip; one card subtree; one SVG; one native details element; eight role=button controls marked aria-disabled and removed from tab order in the standalone export; no script elements; all five local font URLs embedded.

Limitations: browser file:// preview is blocked by policy. Visual layout and disclosure rendering remain unverified. Live updates, React action handlers, and chart hover behavior are not included. The source application was not changed.
