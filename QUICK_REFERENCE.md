# Quick Reference - CPoC Compensation Analysis

## Entry Points for Verification

### 1. Just Want the Final Numbers?
```bash
cat COMPENSATION_SUMMARY.md
```

### 2. Want to See Who Gets Compensated?
```bash
# Epoch 132 (13 participants)
cat affected_participants_epoch_132.json | jq -r '.participants[].address'

# Epoch 133 (32 participants)  
cat affected_participants_epoch_133.json | jq -r '.participants[].address'
```

### 3. Want to See Compensation Amounts?
```bash
# View as CSV (open in Excel/Google Sheets)
open compensation_epoch_132.csv
open compensation_epoch_133.csv

# Or view in terminal
cat compensation_epoch_132.csv
cat compensation_epoch_133.csv
```

### 4. Want to Verify One Participant?
```bash
# Example: Check gonka14ued4vcdeluj9v9vmsmteap7vtg7t50640hvmf
ADDR="gonka14ued4vcdeluj9v9vmsmteap7vtg7t50640hvmf"
INFERENCED="/Users/fixtwin/gonka/gonka/inferenced"
ARCHIVE_NODE="$ARCHIVE_NODE_URL"  # From .env file

# Did they receive rewards? (should be 0 or absent)
$INFERENCED query inference show-epoch-performance-summary-by-participant \
  132 $ADDR --node $ARCHIVE_NODE --height 2060000 -o json | \
  jq '.epochPerformanceSummary.rewarded_coins // "NO REWARDS RECEIVED"'
```

### 5. Want to Re-run Everything?
```bash
# First time setup
pip install -r requirements.txt
cp .env.example .env
# Edit .env if needed

# Run analysis
python3 fetch_epoch_data.py 132 133
python3 identify_affected.py 132 133
python3 calculate_compensation.py 132 133
```

## Key Numbers to Remember

| Metric | Value |
|--------|-------|
| **Total Compensation** | **24,799.48 GONKA** |
| Epoch 132 | 6,969.73 GONKA |
| Epoch 133 | 17,829.75 GONKA |
| Total Participants | 43 unique (13 + 32 - 2 duplicates) |
| Conversion | 1 GONKA = 1,000,000,000 ngonka |

## Selection Criteria (ALL must be true)

1. ✅ Confirmation ratio: **25% ≤ CR ≤ 50%**
2. ✅ Miss rate: **< 10%**  
3. ✅ Epoch rewards: **rewarded_coins = 0**

## File Quick Reference

| I want to... | File to check |
|--------------|---------------|
| See final summary | `COMPENSATION_SUMMARY.md` |
| See compensation amounts | `compensation_epoch_*.csv` |
| See affected participants | `affected_participants_epoch_*.json` |
| See raw epoch data | `epoch_*_data.json` |
| Re-run the analysis | `fetch_epoch_data.py`, `identify_affected.py`, `calculate_compensation.py` |

## One-Line Checks

```bash
# Total compensation needed
cat compensation_epoch_132.json compensation_epoch_133.json | \
  jq -s 'map(.total_compensation_gonka) | add'

# Count affected participants per epoch
jq '.total_affected' affected_participants_epoch_132.json
jq '.total_affected' affected_participants_epoch_133.json

# List top 5 compensations epoch 133
jq -r '.compensation_records[:5] | .[] | "\(.address): \(.compensation_amount / 1000000000) GONKA"' \
  compensation_epoch_133.json
```

## Most Important Validation Step

Spot-check 3 random participants to verify they:
1. Have CR in 25-50% range
2. Have miss_rate < 10%
3. Received NO rewards (rewarded_coins = 0)

Example:
```bash
# Pick a random affected participant
ADDR=$(jq -r '.participants[0].address' affected_participants_epoch_132.json)

# Verify no rewards
inferenced query inference show-epoch-performance-summary-by-participant \
  132 $ADDR --node $ARCHIVE_NODE --height 2060000 -o json | \
  jq '.epochPerformanceSummary.rewarded_coins // "VERIFIED: NO REWARDS"'
```

---
**For detailed methodology, see README.md and COMPENSATION_SUMMARY.md**
