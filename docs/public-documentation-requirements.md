# Public documentation requirements

Statements that must appear in the public documentation of any release. Each entry says what must be documented and
where the evidence is. Registered by the owner.

| Id | Registered | Requirement | Evidence |
|---|---|---|---|
| **PD-1** | LABS-1.074 (item 18) | **The compatibility gate's boundary.** The gate verifies the **library-managed schema** (the types, roles, attributes and functions the recorded library modules declare) and refuses a database whose recorded modules, versions or capabilities it cannot support. It **cannot detect arbitrary external modifications that are not recorded**: a schema change made outside the library with no module record is not detected (when no extension is recorded, the gate trusts the records), and data is never verified by the gate. The schema export's replay attribution is the check for that case | [compatibility-boundary.md](stage-e/di33-compatibility-prerequisites/compatibility-boundary.md) ("Limits (stated)"); `tests/test_compatibility_gate.py` (the documented-limit test) |
