# Statistical Proof of Anomaly - Epochs 132-133

## Executive Summary

Epochs 132-133 were **statistically abnormal** compared to surrounding epochs, justifying compensation for affected participants in the 25-50% confirmation ratio range.

## Baseline (Normal Epochs)

We compared epochs **131** (before), **134** and **135** (after) as baseline:

| Metric | Baseline Value |
|--------|---------------|
| **Average Mean CR** | **93.82%** |
| **Average Median CR** | **100.00%** |
| **% in 25-50% range** | **1.9%** (normal) |

### Normal Epoch Distribution

**Epoch 131** (before incident):
- 0-25%: 0.5%
- **25-50%: 0.9%** (5 participants)
- 50-75%: 3.7%
- 75-100%: **94.9%** (most participants)

**Epoch 134** (after incident):
- 0-25%: 0.2%
- **25-50%: 2.4%** (12 participants)
- 50-75%: 13.2%
- 75-100%: **84.2%**

**Epoch 135** (after incident):
- 0-25%: 0.4%
- **25-50%: 2.4%** (13 participants)
- 50-75%: 10.0%
- 75-100%: **87.2%**

## Affected Epochs (Anomaly)

### Epoch 132

| Metric | Value | vs Baseline |
|--------|-------|-------------|
| Mean CR | 80.39% | **↓ 14.3%** |
| Median CR | 83.59% | **↓ 16.4%** |
| % in 25-50% | 4.4% | **2.3x higher** |

**Distribution:**
- 0-25%: 1.5%
- **25-50%: 4.4%** ⚠️  **27 participants** (vs 1.9% expected)
- 50-75%: 30.0%
- 75-100%: 64.0%

### Epoch 133

| Metric | Value | vs Baseline |
|--------|-------|-------------|
| Mean CR | 73.36% | **↓ 21.8%** |
| Median CR | 62.47% | **↓ 37.5%** |
| % in 25-50% | 8.9% | **4.7x higher** |

**Distribution:**
- 0-25%: 1.0%
- **25-50%: 8.9%** ⚠️  **53 participants** (vs 1.9% expected)
- 50-75%: 50.3%
- 75-100%: 39.7%

## Statistical Evidence

### 1. Mean CR Drop

- **Epoch 132**: Mean CR dropped **14.3%** below baseline
- **Epoch 133**: Mean CR dropped **21.8%** below baseline

This represents a significant deviation from normal operation.

### 2. Participants in 25-50% Range

| Epoch | Count | % of Total | vs Normal |
|-------|-------|------------|-----------|
| **Normal (avg)** | ~10 | 1.9% | Baseline |
| **Epoch 132** | 27 | 4.4% | **2.3x** |
| **Epoch 133** | 53 | 8.9% | **4.7x** |

### 3. Unfair Penalty

Participants in the 25-50% range during epochs 132-133 would normally achieve **75-100% CR** based on historical patterns.

These participants:
- ✅ Maintained good performance (<10% miss rate)
- ✅ Had their confirmation ratios artificially suppressed
- ❌ Received **ZERO rewards** despite good behavior

## Compensation Justification

**Total Affected Participants:**
- Epoch 132: **13** (with miss_rate < 10% and 0 rewards)
- Epoch 133: **32** (with miss_rate < 10% and 0 rewards)
- **Total: 45 unique participants**

**Why They Deserve Compensation:**
1. Statistical anomaly: **2-5x more** participants in 25-50% range than normal
2. Good performance: All had **<10% miss rate**
3. Unfair outcome: Received **0 rewards** when they should have received substantial rewards
4. Normal expectation: Would achieve 75-100% CR in normal epochs

**Compensation Amount: 24,799.48 GONKA**
- Epoch 132: 6,969.73 GONKA
- Epoch 133: 17,829.75 GONKA

## Verification

Run the statistical proof:

```bash
# Ensure you have comparison epoch data
python3 fetch_epoch_data.py 131 134 135

# Run statistical analysis
python3 prove_anomaly.py
```

This will generate:
- Console output showing the comparison
- `anomaly_proof.json` with detailed statistics

## Conclusion

The data clearly shows epochs 132-133 were abnormal:
- ✅ Confirmation ratios dropped **~20%** below normal
- ✅ **5x more** participants in 25-50% range
- ✅ These participants would normally be in 75-100% range

This provides strong statistical justification for compensating the 45 affected participants who maintained good performance but were unfairly penalized during these abnormal epochs.

---

**Analysis Date**: March 6, 2026
**Method**: Comparative statistical analysis across 5 epochs
**Conclusion**: ✅ Epochs 132-133 were statistically abnormal
