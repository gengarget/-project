# Example Results

This file summarizes the reference example cases from the PDF and the matching
counts used in the system regression tests.

| Example | Parameters `(n, k, j, s, mode)` | Reference Group Count |
| --- | --- | --- |
| 1 | `(7, 6, 5, 5, ALL)` | 6 |
| 2 | `(8, 6, 5, 5, ALL)` | 12 |
| 3 | `(8, 6, 4, 4, ALL)` | 7 |
| 4 | `(9, 6, 4, 4, ALL)` | 12 |
| 5 | `(8, 6, 6, 5, ONE)` | 4 |
| 6 | `(8, 6, 6, 5, AT_LEAST_T=4)` | 10 |
| 7 | `(9, 6, 5, 4, ONE)` | 3 |
| 8 | `(10, 6, 6, 4, ONE)` | 3 |
| 9 | `(12, 6, 6, 4, ONE)` | 6 |

## Notes

- Example 6 is treated as a valid coverage reference case, but the original PDF
  wording is less precise than the other examples.
- The automated validation cases are stored in `tests/test_pdf_examples.py`.
- These examples are suitable for live classroom demonstrations.
