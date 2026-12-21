# AGENTS.md: permanent rules for every task in this repo

1. AUTONOMOUS MODE: Do NOT ask for approval or confirmation. Do not stop
   to present plans. Make the best decision yourself, write a one-line
   note about why in DECISIONS.md, and keep going until the task is
   fully done.
2. VERIFY YOURSELF: After every task, run the full test suite, run the
   app/CLI for real, and fix every failure before finishing. Do not
   finish with failing tests.
3. NEVER fabricate benchmark numbers, test results, screenshots or claims.
   Run the code and use real output. If something cannot be run, say so
   in the final report instead of guessing.
4. Quality bar: production-quality code, type hints, docstrings on public
   functions, no dead code, no TODO left behind unless listed in the report.
5. Keep the offline/local promise: no network calls in core logic except
   documented one-time model downloads.
6. Small, clear git commits per logical change.
7. Stay in scope: do not rewrite unrelated files.
8. FINAL REPORT at the end of every task: what was built, test results
   (real output), what is NOT done or still weak, and any decision the
   owner should know about.
9. For anything with a license/size/RAM question (models, datasets),
   check it yourself, pick the safest option, record it in DECISIONS.md
   and proceed.
