# Optional Explainable Scoring Design

Illustrative weights:
- Semantic similarity: 50%
- Core skill coverage: 35%
- Preferred skill coverage: 10%
- Relevant experience/project evidence: 5%

Core skill coverage = matched core skills / total core skills * 100.

Example interpretation:
75-100 Strong Match
60-74 Good Match
40-59 Partial Match
25-39 Borderline / Manual Review
0-24 Limited Match

These are proposed demo thresholds, not a claim about the current code. Validate them on labeled data before real use.
