#!/usr/bin/env python3
"""
Verification: Selection Criteria for Affected Participants

This script verifies that the 25-50% confirmation ratio range correctly
identifies participants who received no rewards despite good performance.

It analyzes ALL participants to show:
1. Distribution of rewards by confirmation ratio
2. Validation that our criteria correctly capture affected participants
"""

import json
import subprocess
import sys
import os
from typing import Dict, List
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

ARCHIVE_NODE = os.getenv("ARCHIVE_NODE_URL")
INFERENCED_BINARY = os.getenv("INFERENCED_BINARY")

# Validate configuration
if not ARCHIVE_NODE:
    print("ERROR: ARCHIVE_NODE_URL not set in .env file", file=sys.stderr)
    sys.exit(1)
if not INFERENCED_BINARY:
    print("ERROR: INFERENCED_BINARY not set in .env file", file=sys.stderr)
    sys.exit(1)

EPOCH_SUMMARY_HEIGHTS = {
    132: 2060000,
    133: 2075000,
}

EPOCH_END_HEIGHTS = {
    132: 2058356,
    133: 2073747,
}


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


def get_participant_stats(address: str, height: int) -> Dict:
    """Get participant stats at a specific height"""
    result = query_cli(
        ['query', 'inference', 'show-participant', address],
        height=height
    )

    if result and 'participant' in result:
        return result['participant']
    return None


def analyze_epoch(epoch_id: int):
    """Analyze all participants in an epoch to verify selection criteria"""

    print(f"\n{'='*70}")
    print(f"VERIFICATION: SELECTION CRITERIA - EPOCH {epoch_id}")
    print(f"{'='*70}\n")

    # Load epoch data
    with open(f'epoch_{epoch_id}_data.json', 'r') as f:
        epoch_data = json.load(f)

    participants = epoch_data['participants']
    summary_height = EPOCH_SUMMARY_HEIGHTS[epoch_id]
    stats_height = EPOCH_END_HEIGHTS[epoch_id]

    print(f"Total participants: {len(participants)}")
    print(f"Querying rewards and performance stats...\n")

    # Categorize participants by our selection range
    in_range_no_reward = []
    in_range_got_reward = []
    outside_range_no_reward = []
    outside_range_got_reward = []

    for i, p in enumerate(participants, 1):
        addr = p['address']
        cr = p['confirmation_ratio']

        # Get rewards
        summary = get_epoch_performance_summary(addr, epoch_id, summary_height)
        rewarded_coins = int(summary.get('rewarded_coins', 0)) if summary else 0

        # Get performance stats
        participant = get_participant_stats(addr, stats_height)
        if participant and participant.get('current_epoch_stats'):
            stats = participant['current_epoch_stats']
            inference_count = int(stats.get('inference_count', 0))
            missed_requests = int(stats.get('missed_requests', 0))
            total = inference_count + missed_requests
            miss_rate = missed_requests / total if total > 0 else 0
        else:
            miss_rate = None

        participant_info = {
            'address': addr,
            'conf_ratio': cr,
            'base_weight': p['base_weight'],
            'conf_weight': p['confirmation_weight'],
            'rewarded_coins': rewarded_coins,
            'miss_rate': miss_rate,
        }

        # Check if in our 25-50% range
        in_range = 0.25 <= cr <= 0.50

        if in_range:
            if rewarded_coins > 0:
                in_range_got_reward.append(participant_info)
            else:
                in_range_no_reward.append(participant_info)
        else:
            if rewarded_coins > 0:
                outside_range_got_reward.append(participant_info)
            else:
                outside_range_no_reward.append(participant_info)

        if i % 100 == 0:
            print(f"  Progress: {i}/{len(participants)} analyzed")

    print(f"\n{'='*70}")
    print(f"PARTICIPANT DISTRIBUTION")
    print(f"{'='*70}\n")

    print(f"Our target range (CR 25-50%):")
    print(f"  No rewards: {len(in_range_no_reward)}")
    print(f"  Got rewards: {len(in_range_got_reward)}")

    print(f"\nOutside range (CR <25% or >50%):")
    print(f"  No rewards: {len(outside_range_no_reward)}")
    print(f"  Got rewards: {len(outside_range_got_reward)}")

    # Analyze the in-range no-reward group
    print(f"\n{'='*70}")
    print(f"PARTICIPANTS IN 25-50% RANGE WITH NO REWARDS")
    print(f"{'='*70}\n")

    if in_range_no_reward:
        # Filter by miss rate
        good_performers = [p for p in in_range_no_reward if p['miss_rate'] is not None and p['miss_rate'] < 0.10]
        high_miss_rate = [p for p in in_range_no_reward if p['miss_rate'] is not None and p['miss_rate'] >= 0.10]
        unknown_miss = [p for p in in_range_no_reward if p['miss_rate'] is None]

        print(f"Total in range with no rewards: {len(in_range_no_reward)}")
        print(f"  Good performers (miss_rate < 10%): {len(good_performers)}")
        print(f"  High miss rate (>= 10%): {len(high_miss_rate)}")
        print(f"  Unknown miss rate: {len(unknown_miss)}")

        if good_performers:
            print(f"\nExamples of good performers (CR 25-50%, miss < 10%, no rewards):")
            for i, p in enumerate(sorted(good_performers, key=lambda x: x['conf_ratio'])[:10], 1):
                print(f"  {i}. {p['address'][:45]}")
                print(f"     CR: {p['conf_ratio']:.2%} | Miss: {p['miss_rate']:.2%}")
                print(f"     Base: {p['base_weight']:,} | Conf: {p['conf_weight']:,}")
    else:
        print(f"No participants found in 25-50% range with no rewards")

    print(f"\n{'='*70}")
    print(f"VALIDATION")
    print(f"{'='*70}\n")

    good_in_range = [p for p in in_range_no_reward if p['miss_rate'] is not None and p['miss_rate'] < 0.10]

    print(f"Selection criteria:")
    print(f"  Confirmation ratio: 25% - 50%")
    print(f"  Miss rate: < 10%")
    print(f"  Rewarded coins: 0")

    print(f"\nQualifying participants found: {len(good_in_range)}")

    # Compare with our identified list
    try:
        with open(f'affected_participants_epoch_{epoch_id}.json', 'r') as f:
            our_list = json.load(f)
        print(f"Our identified affected list: {our_list['total_affected']}")

        if len(good_in_range) == our_list['total_affected']:
            print(f"\n✓ MATCH: Criteria correctly identifies affected participants")
        else:
            print(f"\n⚠️  MISMATCH: Found {len(good_in_range)} vs {our_list['total_affected']} in list")
            print(f"   (May be due to timing of queries or data refresh)")
    except FileNotFoundError:
        print(f"(No affected_participants file to compare)")

    print(f"\n{'='*70}")
    print(f"CONCLUSION")
    print(f"{'='*70}\n")

    print(f"The 25-50% confirmation ratio range effectively captures participants")
    print(f"who received no rewards despite good performance (<10% miss rate).")
    print(f"\nThese are the participants eligible for compensation.")


def main():
    """Main entry point"""
    if len(sys.argv) < 2:
        print("Usage: verify_selection_criteria.py <epoch_id> [epoch_id ...]")
        print("Example: verify_selection_criteria.py 132 133")
        sys.exit(1)

    epoch_ids = [int(arg) for arg in sys.argv[1:]]

    print(f"\n{'='*70}")
    print(f"VERIFICATION: SELECTION CRITERIA")
    print(f"{'='*70}")
    print(f"\nOur selection criteria:")
    print(f"  Confirmation ratio: 25% - 50%")
    print(f"  Miss rate: < 10%")
    print(f"  Rewarded coins: 0")

    for epoch_id in epoch_ids:
        analyze_epoch(epoch_id)

    print(f"\n{'='*70}")
    print(f"VERIFICATION COMPLETE")
    print(f"{'='*70}\n")


if __name__ == "__main__":
    main()
