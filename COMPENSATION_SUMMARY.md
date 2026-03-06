# CPoC Bug Compensation Analysis - Final Summary

## Overview

This analysis identifies participants who were unfairly penalized by the Confirmation PoC (CPoC) bug in epochs 132-133 and calculates appropriate compensation amounts.

## Selection Criteria

Affected participants meet ALL of the following criteria:

1. **Confirmation ratio: 25% ≤ ratio ≤ 50%** - Within the harsh penalty range
2. **Miss rate < 10%** - Demonstrated good performance and reliability
3. **Received NO epoch rewards** (rewarded_coins = 0 in EpochPerformanceSummary)

## Results Summary

### Epoch 132
- **Affected participants:** 13
- **Total compensation:** 6,969.73 GONKA
- **Average per participant:** 536.13 GONKA
- **Reward coefficient:** 52,796,590.93 ngonka per confirmation_weight unit

**Top 5 Compensations:**
1. gonka1hec2h63xkf9qf7gn07uwucveuhjfrqks8f4dmh: 1,825.92 GONKA
2. gonka1apw5tzk6a3l9hdpdx5q9v2leehvz5rvvw44x8s: 1,759.60 GONKA
3. gonka14ued4vcdeluj9v9vmsmteap7vtg7t50640hvmf: 1,602.96 GONKA
4. gonka1lmh6fy92ac2wldnpugg3t3xhp8lnqzgq0j0efg: 627.22 GONKA
5. gonka1dydrqvyaa0s8puwmk9e5d5x5hchrm883eckngj: 175.02 GONKA

### Epoch 133
- **Affected participants:** 32
- **Total compensation:** 17,829.75 GONKA
- **Average per participant:** 557.18 GONKA
- **Reward coefficient:** 51,143,508.48 ngonka per confirmation_weight unit

**Top 5 Compensations:**
1. gonka1r3h2aumyr3cjma50w9rkhmfp7ewqnzxyysxqxf: 4,843.49 GONKA
2. gonka1apw5tzk6a3l9hdpdx5q9v2leehvz5rvvw44x8s: 2,496.16 GONKA
3. gonka14ued4vcdeluj9v9vmsmteap7vtg7t50640hvmf: 2,013.93 GONKA
4. gonka1p22v6ncqsys9fh85gdmkakpe24x2zqfyp60z5q: 1,090.02 GONKA
5. gonka178p3vw9zxs885l4a29g3sep0v9uplfq4pzvmrq: 1,060.82 GONKA

### Cross-Epoch Analysis
- **Participants affected in BOTH epochs:** 2
  - gonka14ued4vcdeluj9v9vmsmteap7vtg7t50640hvmf
  - gonka1apw5tzk6a3l9hdpdx5q9v2leehvz5rvvw44x8s
- **Affected ONLY in epoch 132:** 11
- **Affected ONLY in epoch 133:** 30

## Grand Total

**TOTAL COMPENSATION REQUIRED: 24,799.48 GONKA (~25K GONKA)**

## Methodology

### Phase 1: Statistical Anomaly Detection
- Analyzed confirmation ratio distribution across epochs
- Identified epochs 132-133 as anomalous with excessive CPoC penalties
- Established baseline ranges for normal vs. penalized participants

### Phase 2: Identify Affected Participants
- Queried participant performance stats at block heights before epoch end
- Queried EpochPerformanceSummary after settlement to verify reward status
- Applied selection criteria to filter qualifying participants

### Phase 3: Calculate Compensation
1. Sampled successful participants who received epoch rewards
2. Calculated reward coefficient: `rewarded_coins / confirmation_weight`
3. Used **MEDIAN** coefficient (not mean) to avoid outlier bias
4. Applied to affected participants: `expected_reward = confirmation_weight × coefficient`
5. Compensation = `expected_reward - actual_reward` (0 for all affected)

## Technical Details

- **Token denomination:** 1 GONKA = 1,000,000,000 ngonka (9 decimals)
- **Archive node:** Configured via `ARCHIVE_NODE_URL` in `.env` file
- **Epoch 132 query heights:**
  - Performance stats: 2,058,356 (before epoch end)
  - Reward summaries: 2,060,000 (after settlement)
- **Epoch 133 query heights:**
  - Performance stats: 2,073,747 (before epoch end)
  - Reward summaries: 2,075,000 (after settlement)

## Output Files

### JSON Files (detailed data)
- `compensation_epoch_132.json` - Full compensation records for epoch 132
- `compensation_epoch_133.json` - Full compensation records for epoch 133

### CSV Files (spreadsheet-friendly)
- `compensation_epoch_132.csv` - Epoch 132 compensation in CSV format
- `compensation_epoch_133.csv` - Epoch 133 compensation in CSV format

### Analysis Files
- `affected_participants_epoch_132.json` - All qualified participants epoch 132
- `affected_participants_epoch_133.json` - All qualified participants epoch 133
- `analyzed_participants_epoch_132.json` - All candidates analyzed (including rejected)
- `analyzed_participants_epoch_133.json` - All candidates analyzed (including rejected)
- `affected_participants_comparison.json` - Cross-epoch comparison

## Scripts

1. `fetch_epoch_data.py` - Phase 1: Fetch epoch data and analyze distributions
2. `identify_affected.py` - Phase 2: Identify affected participants
3. `calculate_compensation.py` - Phase 3: Calculate compensation amounts

## Validation

- All affected participants verified to have `rewarded_coins = 0` in EpochPerformanceSummary
- Coefficient calculated from **513 successful participants** (epoch 132) and **485** (epoch 133)
- Median coefficient used to ensure fair, representative reward calculation
- All participants had miss_rate < 10% (average 0.66% for epoch 132, 0.00% for epoch 133)

---

**Analysis Date:** March 5, 2026
**Total Unique Affected Participants:** 43 (13 + 32 - 2 duplicates)
**Recommended Total Compensation Pool:** 24,799.48 GONKA
