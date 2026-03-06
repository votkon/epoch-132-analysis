#!/usr/bin/env python3
"""
Phase 2: Identify Affected Participants

This script identifies participants who were disproportionately penalized by CPoC
in epochs 132-133 despite maintaining good performance and received NO epoch rewards.

Selection Criteria:
1. Confirmation ratio: 25% ≤ ratio ≤ 50% (harsh CPoC penalty range)
2. Miss rate < 10% (good performance - reliable participants)
3. Received NO epoch rewards (rewarded_coins = 0 in EpochPerformanceSummary)

The script queries two different block heights:
- EPOCH_END_HEIGHTS: Query participant stats (miss rate, inference count) at the last block
  before epoch end to capture performance during the epoch
- EPOCH_SUMMARY_HEIGHTS: Query EpochPerformanceSummary after settlement completes (well into
  the next epoch) to verify if participants received epoch rewards

Only participants who meet ALL three criteria qualify for compensation.

Usage:
    python3 identify_affected.py 132          # Analyze epoch 132 only
    python3 identify_affected.py 132 133      # Analyze both epochs and compare

Output:
    - affected_participants_epoch_<N>.json: Only participants who qualify (no rewards received)
    - analyzed_participants_epoch_<N>.json: All candidates analyzed (including those who got rewards)
    - affected_participants_comparison.json: Cross-epoch comparison (if multiple epochs analyzed)
"""

import json
import subprocess
import sys
import os
from typing import Dict, List, Optional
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

# Query heights for participant stats (before epoch end) and epoch performance summaries (after settlement)
EPOCH_END_HEIGHTS = {
    132: 2058356,  # Epoch 132 ends at 2058357, query participant stats at 2058356
    133: 2073747,  # Epoch 133 ends at 2073748, query participant stats at 2073747
}

# Heights to query EpochPerformanceSummary (after settlement completes)
EPOCH_SUMMARY_HEIGHTS = {
    132: 2060000,  # Query after epoch 132 settlement (settlement happens early in epoch 133)
    133: 2075000,  # Query after epoch 133 settlement (settlement happens early in epoch 134)
}

# Selection criteria
MIN_CONFIRMATION_RATIO = 0.25
MAX_CONFIRMATION_RATIO = 0.50
MAX_MISS_RATE = 0.10


@dataclass
class ParticipantStats:
    """Participant performance statistics"""
    address: str
    epoch: int
    base_weight: int
    confirmation_weight: int
    confirmation_ratio: float

    # Task counts
    inference_count: int
    missed_requests: int
    total_assignments: int
    miss_rate: float

    # Additional stats
    earned_coins: int

    # Qualification
    qualifies: bool
    reason: str


def query_cli(cmd_args: List[str], height: int = None) -> Dict:
    """Execute inferenced CLI query"""
    cmd = [INFERENCED_BINARY] + cmd_args
    cmd.extend(['--node', ARCHIVE_NODE, '-o', 'json'])

    if height:
        cmd.extend(['--height', str(height)])

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120, check=True)
        return json.loads(result.stdout)
    except subprocess.CalledProcessError as e:
        print(f"Error executing query: {e}", file=sys.stderr)
        print(f"Stderr: {e.stderr}", file=sys.stderr)
        raise
    except json.JSONDecodeError as e:
        print(f"Error parsing JSON: {e}", file=sys.stderr)
        raise


def load_epoch_data(epoch_id: int) -> Dict:
    """Load previously fetched epoch data from Phase 1"""
    filename = f"epoch_{epoch_id}_data.json"
    try:
        with open(filename, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Error: {filename} not found. Please run Phase 1 first:", file=sys.stderr)
        print(f"  python3 fetch_epoch_data.py {epoch_id}", file=sys.stderr)
        sys.exit(1)


def get_participant_stats(address: str, epoch_id: int, height: int) -> Optional[Dict]:
    """Query participant stats from archive node"""
    try:
        result = query_cli(
            ['query', 'inference', 'show-participant', address],
            height=height
        )
        return result.get('participant', {})
    except Exception as e:
        print(f"Warning: Failed to query {address[:20]}...: {e}", file=sys.stderr)
        return None


def check_epoch_rewards(address: str, epoch_id: int, summary_height: int) -> int:
    """
    Check if participant received epoch rewards by querying EpochPerformanceSummary.

    Returns:
        rewarded_coins value (0 if no rewards or summary not found)
    """
    try:
        result = query_cli(
            ['query', 'inference', 'show-epoch-performance-summary-by-participant', str(epoch_id), address],
            height=summary_height
        )

        if result and 'epochPerformanceSummary' in result:
            summary = result['epochPerformanceSummary']
            # rewarded_coins field may be absent (treated as 0) or explicitly set
            rewarded_coins = int(summary.get('rewarded_coins', 0))
            return rewarded_coins

        return 0
    except Exception as e:
        print(f"Warning: Failed to query epoch summary for {address[:20]}...: {e}", file=sys.stderr)
        return 0


def analyze_participant(
    participant_data: Dict,
    epoch_id: int,
    height: int,
    summary_height: int
) -> Optional[ParticipantStats]:
    """
    Analyze a single participant to determine if they qualify for compensation.

    Args:
        participant_data: From Phase 1 epoch data (contains weights)
        epoch_id: Epoch number
        height: Block height to query participant stats
        summary_height: Block height to query epoch performance summary

    Returns:
        ParticipantStats if participant data retrieved, None otherwise
    """
    address = participant_data['address']
    base_weight = participant_data['base_weight']
    confirmation_weight = participant_data['confirmation_weight']
    confirmation_ratio = participant_data['confirmation_ratio']

    # Query participant stats for miss rate
    participant = get_participant_stats(address, epoch_id, height)
    if not participant:
        return None

    # Extract stats
    stats = participant.get('current_epoch_stats', {})
    inference_count = int(stats.get('inference_count', 0))
    missed_requests = int(stats.get('missed_requests', 0))
    earned_coins = int(stats.get('earned_coins', 0))

    # Calculate miss rate
    total_assignments = inference_count + missed_requests
    if total_assignments > 0:
        miss_rate = missed_requests / total_assignments
    else:
        miss_rate = 0.0

    # Check if participant received epoch rewards
    rewarded_coins = check_epoch_rewards(address, epoch_id, summary_height)

    # Determine qualification
    qualifies = False
    reason = ""

    if confirmation_ratio < MIN_CONFIRMATION_RATIO:
        reason = f"Confirmation ratio too low ({confirmation_ratio:.1%} < {MIN_CONFIRMATION_RATIO:.0%})"
    elif confirmation_ratio > MAX_CONFIRMATION_RATIO:
        reason = f"Confirmation ratio too high ({confirmation_ratio:.1%} > {MAX_CONFIRMATION_RATIO:.0%})"
    elif miss_rate >= MAX_MISS_RATE:
        reason = f"Miss rate too high ({miss_rate:.1%} >= {MAX_MISS_RATE:.0%})"
    elif rewarded_coins > 0:
        reason = f"Received epoch rewards ({rewarded_coins:,} ugonka)"
    else:
        qualifies = True
        reason = f"Qualifies: miss_rate={miss_rate:.1%}, conf_ratio={confirmation_ratio:.1%}, no epoch rewards"

    return ParticipantStats(
        address=address,
        epoch=epoch_id,
        base_weight=base_weight,
        confirmation_weight=confirmation_weight,
        confirmation_ratio=confirmation_ratio,
        inference_count=inference_count,
        missed_requests=missed_requests,
        total_assignments=total_assignments,
        miss_rate=miss_rate,
        earned_coins=earned_coins,
        qualifies=qualifies,
        reason=reason
    )


def identify_affected_participants(epoch_id: int) -> List[ParticipantStats]:
    """
    Identify all affected participants in a given epoch.

    Returns list of all analyzed participants (both qualifying and non-qualifying)
    """
    print(f"\n{'='*70}")
    print(f"PHASE 2: IDENTIFYING AFFECTED PARTICIPANTS - EPOCH {epoch_id}")
    print(f"{'='*70}\n")

    # Load Phase 1 data
    print(f"Loading Phase 1 data for epoch {epoch_id}...")
    epoch_data = load_epoch_data(epoch_id)
    participants = epoch_data['participants']

    print(f"Total participants: {len(participants)}")
    print(f"Expected affected: ~{epoch_data['percent_in_25_50_range']:.1f}% "
          f"(~{int(len(participants) * epoch_data['percent_in_25_50_range'] / 100)} participants)\n")

    # Filter to candidates in 25-50% range
    candidates = [
        p for p in participants
        if MIN_CONFIRMATION_RATIO <= p['confirmation_ratio'] <= MAX_CONFIRMATION_RATIO
    ]

    print(f"Candidates with confirmation ratio {MIN_CONFIRMATION_RATIO:.0%}-{MAX_CONFIRMATION_RATIO:.0%}: {len(candidates)}")
    print(f"Now querying miss rates for each candidate...\n")

    # Query stats for each candidate
    height = EPOCH_END_HEIGHTS[epoch_id]
    summary_height = EPOCH_SUMMARY_HEIGHTS[epoch_id]
    analyzed_participants = []
    affected_count = 0

    for i, candidate in enumerate(candidates, 1):
        stats = analyze_participant(candidate, epoch_id, height, summary_height)

        if stats:
            analyzed_participants.append(stats)

            if stats.qualifies:
                affected_count += 1
                print(f"  ✓ [{i}/{len(candidates)}] QUALIFIES: {stats.address[:45]}")
                print(f"      Miss rate: {stats.miss_rate:.2%} | Conf ratio: {stats.confirmation_ratio:.2%}")
            else:
                print(f"  ✗ [{i}/{len(candidates)}] {stats.address[:45]}")
                print(f"      {stats.reason}")
        else:
            print(f"  ? [{i}/{len(candidates)}] Failed to query participant")

        # Progress update every 10 participants
        if i % 10 == 0:
            print(f"\n  Progress: {i}/{len(candidates)} candidates analyzed, {affected_count} qualified so far\n")

    print(f"\n{'='*70}")
    print(f"EPOCH {epoch_id} SUMMARY")
    print(f"{'='*70}")
    print(f"Total candidates (in 25-50% CR range): {len(candidates)}")
    print(f"Successfully queried: {len(analyzed_participants)}")
    print(f"Qualified for compensation: {affected_count}")
    print(f"Qualification rate: {affected_count/len(candidates)*100:.1f}% of candidates")
    print(f"{'='*70}\n")

    return analyzed_participants


def save_results(epoch_id: int, all_participants: List[ParticipantStats]):
    """Save analysis results to JSON files"""

    # Filter qualified participants
    affected = [p for p in all_participants if p.qualifies]

    # Convert to dicts
    all_data = [asdict(p) for p in all_participants]
    affected_data = [asdict(p) for p in affected]

    # Save all analyzed participants
    all_filename = f"analyzed_participants_epoch_{epoch_id}.json"
    with open(all_filename, 'w') as f:
        json.dump({
            'epoch': epoch_id,
            'total_analyzed': len(all_participants),
            'total_affected': len(affected),
            'criteria': {
                'min_confirmation_ratio': MIN_CONFIRMATION_RATIO,
                'max_confirmation_ratio': MAX_CONFIRMATION_RATIO,
                'max_miss_rate': MAX_MISS_RATE
            },
            'participants': all_data
        }, f, indent=2)
    print(f"✓ Saved all analyzed participants to {all_filename}")

    # Save affected participants only
    affected_filename = f"affected_participants_epoch_{epoch_id}.json"
    with open(affected_filename, 'w') as f:
        json.dump({
            'epoch': epoch_id,
            'total_affected': len(affected),
            'criteria': {
                'min_confirmation_ratio': MIN_CONFIRMATION_RATIO,
                'max_confirmation_ratio': MAX_CONFIRMATION_RATIO,
                'max_miss_rate': MAX_MISS_RATE
            },
            'participants': affected_data
        }, f, indent=2)
    print(f"✓ Saved affected participants to {affected_filename}")

    # Print summary stats
    if affected:
        print(f"\n{'='*70}")
        print(f"AFFECTED PARTICIPANTS SUMMARY - EPOCH {epoch_id}")
        print(f"{'='*70}\n")

        avg_miss_rate = sum(p.miss_rate for p in affected) / len(affected)
        avg_conf_ratio = sum(p.confirmation_ratio for p in affected) / len(affected)
        total_base_weight = sum(p.base_weight for p in affected)
        total_conf_weight = sum(p.confirmation_weight for p in affected)

        print(f"Count: {len(affected)}")
        print(f"Average miss rate: {avg_miss_rate:.2%}")
        print(f"Average confirmation ratio: {avg_conf_ratio:.2%}")
        print(f"Total base weight: {total_base_weight:,}")
        print(f"Total confirmation weight: {total_conf_weight:,}")
        print(f"Weight reduction: {(1 - total_conf_weight/total_base_weight):.2%}")

        print(f"\nTop 5 Most Penalized (by base weight):")
        sorted_affected = sorted(affected, key=lambda x: x.base_weight, reverse=True)
        for i, p in enumerate(sorted_affected[:5], 1):
            print(f"  {i}. {p.address[:45]}")
            print(f"     Base weight: {p.base_weight:,} | Conf weight: {p.confirmation_weight:,} ({p.confirmation_ratio:.1%})")
            print(f"     Miss rate: {p.miss_rate:.2%} | Lost weight: {p.base_weight - p.confirmation_weight:,}")


def compare_epochs(epoch_132_participants: List[ParticipantStats],
                  epoch_133_participants: List[ParticipantStats]):
    """Compare affected participants across both epochs"""

    print(f"\n{'='*70}")
    print(f"CROSS-EPOCH COMPARISON")
    print(f"{'='*70}\n")

    affected_132 = [p for p in epoch_132_participants if p.qualifies]
    affected_133 = [p for p in epoch_133_participants if p.qualifies]

    addresses_132 = {p.address for p in affected_132}
    addresses_133 = {p.address for p in affected_133}

    # Find overlaps
    both_epochs = addresses_132 & addresses_133
    only_132 = addresses_132 - addresses_133
    only_133 = addresses_133 - addresses_132

    print(f"Epoch 132 affected: {len(affected_132)}")
    print(f"Epoch 133 affected: {len(affected_133)}")
    print(f"Affected in BOTH epochs: {len(both_epochs)}")
    print(f"Affected ONLY in epoch 132: {len(only_132)}")
    print(f"Affected ONLY in epoch 133: {len(only_133)}")

    print(f"\nParticipants affected in BOTH epochs:")
    for addr in sorted(both_epochs)[:10]:
        print(f"  - {addr}")
    if len(both_epochs) > 10:
        print(f"  ... and {len(both_epochs) - 10} more")

    # Save comparison
    comparison_data = {
        'epoch_132_affected_count': len(affected_132),
        'epoch_133_affected_count': len(affected_133),
        'both_epochs_count': len(both_epochs),
        'only_epoch_132_count': len(only_132),
        'only_epoch_133_count': len(only_133),
        'both_epochs_addresses': sorted(both_epochs),
        'only_epoch_132_addresses': sorted(only_132),
        'only_epoch_133_addresses': sorted(only_133)
    }

    with open('affected_participants_comparison.json', 'w') as f:
        json.dump(comparison_data, f, indent=2)
    print(f"\n✓ Saved comparison to affected_participants_comparison.json")


def main():
    """Main entry point"""
    if len(sys.argv) < 2:
        print("Usage: identify_affected.py <epoch_id> [epoch_id ...]")
        print("Example: identify_affected.py 132 133")
        sys.exit(1)

    epoch_ids = [int(arg) for arg in sys.argv[1:]]

    # Validate epochs
    for epoch_id in epoch_ids:
        if epoch_id not in EPOCH_END_HEIGHTS:
            print(f"Error: Epoch {epoch_id} not supported. Supported epochs: {list(EPOCH_END_HEIGHTS.keys())}")
            sys.exit(1)

    # Analyze each epoch
    results = {}
    for epoch_id in epoch_ids:
        try:
            participants = identify_affected_participants(epoch_id)
            save_results(epoch_id, participants)
            results[epoch_id] = participants
        except Exception as e:
            print(f"Error analyzing epoch {epoch_id}: {e}", file=sys.stderr)
            import traceback
            traceback.print_exc()
            continue

    # Compare epochs if both were analyzed
    if 132 in results and 133 in results:
        compare_epochs(results[132], results[133])

    print(f"\n{'='*70}")
    print(f"PHASE 2 COMPLETE")
    print(f"{'='*70}")
    print(f"\nNext step: Run Phase 3 to calculate compensation amounts")
    print(f"  python3 calculate_compensation.py")


if __name__ == "__main__":
    main()
