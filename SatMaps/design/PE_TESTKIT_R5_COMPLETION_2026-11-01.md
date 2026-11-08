Attribution-ID: attr-satmaps-pe-testkit-r5-20261101-001

# PE_TESTKIT round 5: partial work

Added an S1 exit-version entry point that calls the existing full exit report for events and matched controls, and added poly_default to the S1 choices. The legacy Spec adapter remains separate and continues to refuse full exit versions. The S1 breakeven override is explicitly refused by the new entry point.

The S2–S5 switches, wrapper replay assessment, historical runs, state-conditioned results, forward candidates, and real-data count checks are not completed. The existing teacher signal path filters intended states before simulation, so it cannot support a valid gate-off versus gate-on comparison without revision. The existing exit-report path also needs a fillability audit for each teacher trigger before its results can be used as sprint evidence.

The requested pytest command encountered access denied on design/agent_briefs/_pyt_codex_tk, including during pytest cleanup. No sprint findings or forward-paper candidates are asserted.
