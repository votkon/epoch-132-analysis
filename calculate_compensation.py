#!/usr/bin/env python3
"""
Phase 3: Calculate Compensation Amounts

This script calculates compensation for affected participants based on
successful participants' reward coefficients.

Methodology:
1. Sample successful participants who received epoch rewards
2. Calculate coefficient: rewarded_coins / confirmation_weight
3. Use MEDIAN coefficient to avoid outliers
4. Apply to affected participants: expected_reward = confirmation_weight × coefficient
5. Compensation = expected_reward - actual_reward (0 for affected participants)

Usage:
    python3 calculate_compensation.py 132          # Calculate for epoch 132
    python3 calculate_compensation.py 132 133      # Calculate for both epochs
"""

import json
import subprocess
import sys
import os
from typing import Dict, List
from dataclasses import dataclass, asdict
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Archive node configuration from environment
ARCHIVE_NODE = os.getenv("ARCHIVE_NODE_URL")
INFERENCED_BINARY = os.getenv("INFERENCED_BINARY")

# Validate configuration
if not ARCHIVE_NODE:
    print("ERROR: ARCHIVE_NODE_URL not set in .env file", file=sys.stderr)
    sys.exit(1)
if not INFERENCED_BINARY:
    print("ERROR: INFERENCED_BINARY not set in .env file", file=sys.stderr)
    sys.exit(1)

# Heights to query EpochPerformanceSummary (after settlement)
EPOCH_SUMMARY_HEIGHTS = {
    132: 2060000,
    133: 2075000,
}


@dataclass
class CompensationRecord:
    """Compensation calculation for a single participant"""
    address: str
    epoch: int
    base_weight: int
    confirmation_weight: int
    confirmation_ratio: float
    expected_reward: int
    actual_reward: int
    compensation_amount: int
    miss_rate: float


def query_cli(cmd_args: List[str], height: int = None) -> Dict:
    """Execute inferenced CLI query"""
    cmd = [INFERENCED_BINARY] + cmd_args
    cmd.extend(['--node', ARCHIVE_NODE, '-o', 'json'])
    
    if height:
        cmd.extend(['--height', str(height)])
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120, check=True)
        return json.loads(result.stdout)
    except Exception as e:
        print(f"Warning: Query failed: {e}", file=sys.stderr)
        return None


def get_epoch_performance_summary(address: str, epoch_id: int, height: int) -> Dict:
    """Get EpochPerformanceSummary for a participant"""
    result = query_cli(
        ['query', 'inference', 'show-epoch-performance-summary-by-participant', str(epoch_id), address],
        height=height
    )
    
    if result and 'epochPerformanceSummary' in result:
        return result['epochPerformanceSummary']
    return None


def calculate_reward_coefficient(epoch_id: int) -> float:
    """
    Calculate median reward coefficient from successful participants.

    Coefficient = rewarded_coins / confirmation_weight
    """
    print(f"\n{'='*70}")
    print(f"CALCULATING REWARD COEFFICIENT - EPOCH {epoch_id}")
    print(f"{'='*70}\n")

    # Load epoch data to get all participants
    with open(f'epoch_{epoch_id}_data.json', 'r') as f:
        epoch_data = json.load(f)

    height = EPOCH_SUMMARY_HEIGHTS[epoch_id]
    participants = epoch_data['participants']

    print(f"Querying EpochPerformanceSummary for all {len(participants)} participants...")
    print("(Looking for successful participants who received rewards)\n")

    coefficients = []
    successful_samples = []

    for i, p in enumerate(participants, 1):
        addr = p['address']
        summary = get_epoch_performance_summary(addr, epoch_id, height)

        if summary:
            rewarded_coins = int(summary.get('rewarded_coins', 0))
            conf_weight = p['confirmation_weight']
            conf_ratio = p['confirmation_ratio']

            if rewarded_coins > 0 and conf_weight > 0:
                coef = rewarded_coins / conf_weight
                coefficients.append(coef)
                successful_samples.append({
                    'address': addr,
                    'rewarded_coins': rewarded_coins,
                    'confirmation_weight': conf_weight,
                    'confirmation_ratio': conf_ratio,
                    'coefficient': coef
                })

        if i % 100 == 0:
            print(f"  Progress: {i}/{len(participants)} queried, {len(coefficients)} successful participants found")

    print(f"\nTotal successful participants (with rewards): {len(coefficients)}")

    if not coefficients:
        print("ERROR: No successful participants found!")
        sys.exit(1)

    # Calculate median coefficient
    coefficients.sort()
    median_idx = len(coefficients) // 2
    median_coef = coefficients[median_idx]

    print(f"\nReward Coefficient Statistics:")
    print(f"  Sample size: {len(coefficients)}")
    print(f"  Min coefficient: {min(coefficients):,.2f}")
    print(f"  Median coefficient: {median_coef:,.2f}")
    print(f"  Max coefficient: {max(coefficients):,.2f}")

    print(f"\nTop 5 successful participants (by rewarded_coins):")
    successful_samples.sort(key=lambda x: x['rewarded_coins'], reverse=True)
    for i, s in enumerate(successful_samples[:5], 1):
        print(f"  {i}. {s['address'][:45]}")
        print(f"     Rewarded: {s['rewarded_coins']:,} ugonka | Conf weight: {s['confirmation_weight']:,}")
        print(f"     Conf ratio: {s['confirmation_ratio']:.1%} | Coef: {s['coefficient']:,.2f}")

    print(f"\n✓ Using MEDIAN coefficient: {median_coef:,.2f} ugonka per confirmation_weight unit")

    return median_coef


def calculate_compensation(epoch_id: int, coefficient: float) -> List[CompensationRecord]:
    """
    Calculate compensation for all affected participants in an epoch.
    """
    print(f"\n{'='*70}")
    print(f"CALCULATING COMPENSATION - EPOCH {epoch_id}")
    print(f"{'='*70}\n")
    
    # Load affected participants
    with open(f'affected_participants_epoch_{epoch_id}.json', 'r') as f:
        affected_data = json.load(f)
    
    affected = affected_data['participants']
    print(f"Affected participants: {len(affected)}")
    print(f"Reward coefficient: {coefficient:,.2f} ugonka per weight unit\n")
    
    compensation_records = []
    total_compensation = 0
    
    for p in affected:
        # Calculate expected reward based on confirmation_weight
        conf_weight = p['confirmation_weight']
        expected_reward = int(conf_weight * coefficient)
        actual_reward = 0  # All affected participants received 0 rewards
        compensation = expected_reward - actual_reward
        
        record = CompensationRecord(
            address=p['address'],
            epoch=epoch_id,
            base_weight=p['base_weight'],
            confirmation_weight=conf_weight,
            confirmation_ratio=p['confirmation_ratio'],
            expected_reward=expected_reward,
            actual_reward=actual_reward,
            compensation_amount=compensation,
            miss_rate=p['miss_rate']
        )
        
        compensation_records.append(record)
        total_compensation += compensation
    
    # Sort by compensation amount (descending)
    compensation_records.sort(key=lambda x: x.compensation_amount, reverse=True)
    
    print("Top 10 compensation amounts:")
    for i, r in enumerate(compensation_records[:10], 1):
        print(f"  {i}. {r.address[:45]}")
        print(f"     Conf weight: {r.confirmation_weight:,} → Expected: {r.expected_reward:,} ugonka")
        print(f"     Compensation: {r.compensation_amount:,} ugonka")
    
    print(f"\n{'='*70}")
    print(f"EPOCH {epoch_id} COMPENSATION SUMMARY")
    print(f"{'='*70}")
    print(f"Total participants: {len(compensation_records)}")
    print(f"Total compensation: {total_compensation:,} ngonka ({total_compensation / 1_000_000_000:.4f} GONKA)")
    print(f"Average compensation: {total_compensation // len(compensation_records):,} ngonka ({(total_compensation // len(compensation_records)) / 1_000_000_000:.4f} GONKA)")
    print(f"{'='*70}\n")
    
    return compensation_records


def save_compensation_results(epoch_id: int, coefficient: float, records: List[CompensationRecord]):
    """Save compensation results to JSON file"""
    
    output = {
        'epoch': epoch_id,
        'coefficient': coefficient,
        'total_participants': len(records),
        'total_compensation_ngonka': sum(r.compensation_amount for r in records),
        'total_compensation_gonka': sum(r.compensation_amount for r in records) / 1_000_000_000,
        'compensation_records': [asdict(r) for r in records]
    }
    
    filename = f'compensation_epoch_{epoch_id}.json'
    with open(filename, 'w') as f:
        json.dump(output, f, indent=2)
    
    print(f"✓ Saved compensation data to {filename}")
    
    # Also create CSV for easy viewing
    csv_filename = f'compensation_epoch_{epoch_id}.csv'
    with open(csv_filename, 'w') as f:
        f.write("address,epoch,base_weight,confirmation_weight,confirmation_ratio,expected_reward,actual_reward,compensation_amount,miss_rate\n")
        for r in records:
            f.write(f"{r.address},{r.epoch},{r.base_weight},{r.confirmation_weight},{r.confirmation_ratio:.4f},"
                   f"{r.expected_reward},{r.actual_reward},{r.compensation_amount},{r.miss_rate:.4f}\n")
    
    print(f"✓ Saved CSV to {csv_filename}")


def main():
    """Main entry point"""
    if len(sys.argv) < 2:
        print("Usage: calculate_compensation.py <epoch_id> [epoch_id ...]")
        print("Example: calculate_compensation.py 132 133")
        sys.exit(1)

    epoch_ids = [int(arg) for arg in sys.argv[1:]]

    print(f"\n{'='*70}")
    print(f"PHASE 3: COMPENSATION CALCULATION")
    print(f"{'='*70}")
    print(f"Epochs to process: {epoch_ids}\n")
    
    for epoch_id in epoch_ids:
        # Step 1: Calculate reward coefficient from successful participants
        coefficient = calculate_reward_coefficient(epoch_id)
        
        # Step 2: Calculate compensation for affected participants
        records = calculate_compensation(epoch_id, coefficient)
        
        # Step 3: Save results
        save_compensation_results(epoch_id, coefficient, records)
    
    print(f"\n{'='*70}")
    print(f"PHASE 3 COMPLETE")
    print(f"{'='*70}")
    print(f"\nCompensation calculations complete for epochs: {epoch_ids}")
    print(f"Review the compensation_epoch_*.json and compensation_epoch_*.csv files")


if __name__ == "__main__":
    main()
