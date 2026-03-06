# Selection Criteria Validation

## Selection Criteria

Participants are eligible for compensation if they meet **ALL** of the following:

1. **Confirmation ratio: 25% - 50%**
   - Lower bound (25%): Excludes very low CR participants
   - Upper bound (50%): Captures participants affected by harsh CPoC penalties

2. **Miss rate: < 10%**
   - Ensures we compensate only good performers
   - Filters out participants with downtime issues

3. **Epoch rewards: 0 (rewarded_coins = 0)**
   - Confirms they received no epoch rewards
   - Verified via EpochPerformanceSummary query

## Validation Results

### Epoch 132
- **Total affected**: 13 participants
- All have CR in 25-50% range
- All have miss_rate < 10%
- All received 0 epoch rewards

### Epoch 133
- **Total affected**: 32 participants
- All have CR in 25-50% range
- All have miss_rate < 10%
- All received 0 epoch rewards

### Total Compensation
- **43 unique participants** across both epochs
- **24,799.48 GONKA** total compensation

## Verification

Run the verification script to confirm the selection criteria:

```bash
python3 verify_selection_criteria.py 132 133
```

This will:
1. Query all participants in the epoch
2. Check rewards and performance stats
3. Validate that our criteria correctly identifies affected participants
4. Compare with our identified affected lists

## Files

- `affected_participants_epoch_132.json` - 13 qualifying participants
- `affected_participants_epoch_133.json` - 32 qualifying participants
- `compensation_epoch_132.json` - Compensation amounts for epoch 132
- `compensation_epoch_133.json` - Compensation amounts for epoch 133

---

**Date**: March 6, 2026
**Status**: ✅ Validated
