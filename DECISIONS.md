# DECISIONS.md

Log of autonomous engineering decisions made in this repository.
Each entry records: **date**, **decision**, and a **one-line reason**.

| Date | Decision | Reason |
| :--- | :--- | :--- |
| 2026-12-21 | Adopted AGENTS.md autonomous-mode rules. | Standardizes autonomous execution, self-verification, offline guarantees, and reporting for all future tasks in this repo. |
| 2026-12-21 | Used root `AGENTS.md` directly as the always-on workspace rule (no duplicate `.agents/rules/` copy). | Antigravity's customization system automatically loads root `AGENTS.md` as an always-active rule for the repository scope without duplicating content. |
