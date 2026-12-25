# Audit Report Template (Phase 2)

Format the Phase 2 output strictly according to the template below.

## Formatting Rules

1. **Order findings by severity:** `CRITICAL` → `HIGH` → `MEDIUM` → `LOW`.
2. **Exact locations:** Every finding MUST include `File: <relative-path>:<line>` or `File: <relative-path>:<start>-<end>`.
3. **Summary counts:** Must match the exact number of findings listed in each severity bucket.
4. **Total count:** Must equal `CRITICAL + HIGH + MEDIUM + LOW`.
5. **Mandatory pause:** Always end with the exact confirmation prompt before modifying any files.

---

## Template

```markdown
================================
ARCHITECTURE AUDIT REPORT
================================
Project: <project-directory-name>
Stack:   <Language> + <Framework> (<DB/ORM>)
Files:   <N> analyzed | ~<LOC> lines of code

## Summary
CRITICAL: <N> | HIGH: <N> | MEDIUM: <N> | LOW: <N>

## Findings

### [CRITICAL] <Anti-Pattern Name>
- **File:** `<path/to/file>:<line-or-range>`
- **Description:** <Concrete factual description of what the code does wrong.>
- **Impact:** <Security, architectural, or operational impact.>
- **Recommendation:** <Actionable MVC/security refactoring step.>

### [HIGH] <Anti-Pattern Name>
- **File:** `<path/to/file>:<line-or-range>`
- **Description:** <...>
- **Impact:** <...>
- **Recommendation:** <...>

### [MEDIUM] <Anti-Pattern Name>
- **File:** `<path/to/file>:<line-or-range>`
- **Description:** <...>
- **Impact:** <...>
- **Recommendation:** <...>

### [LOW] <Anti-Pattern Name>
- **File:** `<path/to/file>:<line-or-range>`
- **Description:** <...>
- **Impact:** <...>
- **Recommendation:** <...>

================================
Total: <N> findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```
