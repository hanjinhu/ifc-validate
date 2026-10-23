# Test log: bSI Validation Service API

Append one row per submission. Times are UTC, taken from the request `created` field. Local time is UTC minus 4 hours.
Host: https://dev.validate.buildingsmart.org/api/v1
Plan: [test-plan.md](test-plan.md). Raw results: `outputs/`.

## Submissions

| # | Date and time (UTC) | Plan step | File | Size | Request id | Status | Poll time | Outcomes | Outcome codes (count) | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 2026-06-02 | Baseline | SR0006.ifc | 47 MB | not recorded | COMPLETED | not recorded | 96 (25 saved) | N00010 (14), X00040 (10), P00010 (1) in the saved page | Passed clean at that time. `instance_public_id` null. Script had no pagination. |
| 2 | 2026-10-23 14:01 | 1, 4 | SR0006.ifc | 47,110,917 B | r529364855 | COMPLETED | 170 s | 100 of 100 | N00010 (66), X00040 (28), P00010 (3), E00020 (3) | New errors: IFC431, GRF004, GRF005. Progress 0, 20, 35, 55, 65, 85, 100. |
| 3 | 2026-10-23 14:32 | 2 | broken/ok_minimal.ifc | 923 B | r912811546 | COMPLETED | 22 s | 100 | N00010 (83), X00040 (13), P00010 (3), E00020 (1) | Control file. E00020 GEM052 is a defect in my handwritten file (no geometric subcontext). |
| 4 | 2026-10-23 14:32 | 2 | broken/truncated.ifc | 678 B | r296258237 | COMPLETED | 11 s | 3 | E00001 (1), X00040 (1), P00010 (1) | Status COMPLETED, not FAILED. Message gives line 18 column 40: "Unexpected $end". |
| 5 | 2026-10-23 14:32 | 2 | broken/bad_reference.ifc | 991 B | r679704928 | COMPLETED | 22 s | 100 | N00010 (81), X00040 (13), E00020 (3), E00002 (1), P00010 (2) | E00002 names #999, referencing instance #20 and attribute index 5. `instance_public_id` null. |
| 6 | 2026-10-23 14:33 | 2 | broken/wrong_schema.ifc | 927 B | r63151619 | COMPLETED | 11 s | 3 | E00020 (1), P00010 (2) | IFC101: observed `IFC9X9`, expected one of IFC2X3, IFC4, IFC4X3_ADD2. |
| 7 | 2026-10-23 14:33 | 2 | broken/missing_schema.ifc | 905 B | r446598310 | COMPLETED | 11 s | 1 | E00001 (1) | "Unexpected endsec, Expecting FILE_SCHEMA". Status COMPLETED. |
| 8 | 2026-10-23 14:33 | 2 | broken/missing_required_attr.ifc | 975 B | r830045001 | COMPLETED | 22 s | 100 | N00010 (81), X00040 (13), E00020 (3), E00002 (1), P00010 (2) | E00002 "Attribute not optional" with `feature.attribute` `IfcWall.GlobalId`. `instance_public_id` set. |

Submissions in the last hour at 14:33 UTC: 7 (rows 2 to 8). The limit is 10 per hour. No 429 seen.

## Observations by step

| Step | Observation | Evidence |
|---|---|---|
| 1 | Pagination works: 100 of 100 outcomes captured. Total changed from 96 (June) to 100. Only the `COMPLETED` path was exercised. The `FAILED`, 429 and network retry paths are untested. | Row 2, `outputs/SR0006.summary.json` |
| 2 | Parse and schema errors return COMPLETED with E00001 or E00002 outcomes, never FAILED. | Rows 4, 7 |
| 2 | `instance_public_id` is populated in 2 of 100 SR0006 outcomes, and in the missing attribute case. It is null for the bad reference. No GlobalId, and no structured STEP id. | Rows 2, 5, 8 |
| 2 | N00010 is the majority of outcomes: 66 to 83 of 100. | Rows 2, 3, 5, 8 |
| 2 | Severity is undocumented: N00010 0, X00040 1, P00010 2, E* 3 or 4. | `outputs/SR0006.summary.json` |
| 4 | SR0006 (47 MB) took 170 s. No timeouts. A larger file is still needed. | Row 2 |

## Not yet run

- Step 3: rate limit (11 or more files within one hour). Confirm with Geert first.
- Step 4: file large enough to take over 30 minutes.
- Step 5: model with IfcAlignment and georeferencing.
- A trigger for `FAILED` status.
