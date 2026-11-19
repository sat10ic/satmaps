# Learning: the SatMaps tutor (20 Nov 2026)

Attribution-ID: attr-satmaps-cloud-tutor-20261120-142

Say **"quiz me"** or **"teach me"** in a session on this repo. The tutor asks one question at a time, never tells you to buy or sell, and keeps your level on ten subskills in `TUTOR_STATE.md`.

- `skills/socratic-tutor/` is Jane Street's public tutoring skill, unmodified (MIT; source and checksum in `SOURCE.md`). It supplies the method: a short diagnostic before any teaching, levels 0 to 5 that are earned on two or more checks, one question at a time, spaced review that can lower a level, a final mixed assessment.
- `skills/satmaps-tutor/` is ours. It adds the curriculum (ten subskills, each tied to the file that holds its answer keys), the house rules (plain words, numbers re-read from the files every time, no advice) and the drills.
- `drill_cases.json` is 140 real signals of the seven daily patterns, 2011 to 2025, drawn at random with a fixed seed (`tools/research/build_drill_cases.py`). The learner predicts, then the outcome is revealed beside the pattern's long-run numbers.
- `TUTOR_STATE.md` is the saved progress, written at the end of each session.

For the tutor to start by itself on a trigger phrase, the two skill folders must sit in `.claude/skills/` at the repo root. That folder is ignored by git here on purpose, so on a new machine or session copy them once: `cp -r SatMaps/design/learning/skills/* .claude/skills/`. Without that, ask for it by name: "use the SatMaps tutor in design/learning".
