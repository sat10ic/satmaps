# PETRONET actual rendered HTML export

Attribution-ID: attr-satmaps-petronet-html-export-20261011-001

Extracted from the PETRONET dialog in the live SatMaps tool at http://localhost:5199/ on 2026-10-11T18:07:03.115Z. Displayed market session: 2026-10-09.

- petronet_current.html: standalone document with the actual rendered DOM, original application CSS, 29 inline SVG charts and five embedded local fonts. Modal positioning is changed to a scrolling document; React action buttons are disabled. Native details disclosures remain available.
- petronet_rendered_source.html: unmodified extracted dialog markup, for source inspection; requires application styles to display correctly.

Validation: exact raw DOM round trip; extracted markup included; SVG count preserved; embedded fonts; no scripts; selection REJECTED and advisor Pending preserved.

Limitations: browser policy blocked file:// preview. Exported layout and disclosure rendering have not been visually verified. No live updates, chart hover handlers, React actions or model analysis are included. Source application and selection rules were not changed.
