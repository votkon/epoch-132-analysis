#!/usr/bin/env python3
"""
Fetch epoch data from archive node for CPoC compensation analysis.
Queries EpochGroupData to extract confirmation ratios and participant performance.
"""

import json
import subprocess
import sys
import os
from typing import Dict, List
from dataclasses import dataclass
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

# Known epoch end heights (from earlier analysis)
EPOCH_END_HEIGHTS = {
    130: 2027566,  # Calculated: 132 end - 2 * epoch_length
    131: 2042957,  # Calculated: 132 end - epoch_length
    132: 2058357,  # Known from existing analysis
    133: 2073748,  # Calculated: 132 end + epoch_length
    134: 2089139,  # Calculated: 132 end + 2 * epoch_length
    135: 2104530,  # Calculated: 132 end + 3 * epoch_length
}

EPOCH_LENGTH = 15391  # blocks per epoch

@dataclass
class ParticipantData:
    """Participant performance data for an epoch"""
    address: str
    base_weight: int
    confirmation_weight: int
    confirmation_ratio: float

@dataclass
class EpochStats:
    """Statistical summary for an epoch"""
    epoch_id: int
    total_participants: int
    mean_confirmation_ratio: float
    median_confirmation_ratio: float
    std_confirmation_ratio: float
    percent_below_50: float
    percent_in_25_50_range: float
    participants: List[ParticipantData]


def query_cli(cmd_args: List[str], height: int = None) -> Dict:
    """Execute inferenced CLI query"""
    cmd = [INFERENCED_BINARY] + cmd_args
    cmd.extend(['--node', ARCHIVE_NODE, '-o', 'json'])

    if height:
        cmd.extend(['--height', str(height)])

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60, check=True)
        return json.loads(result.stdout)
    except subprocess.CalledProcessError as e:
        print(f"Error executing query: {e}", file=sys.stderr)
        print(f"Command: {' '.join(cmd)}", file=sys.stderr)
        print(f"Stderr: {e.stderr}", file=sys.stderr)
        raise
    except json.JSONDecodeError as e:
        print(f"Error parsing JSON: {e}", file=sys.stderr)
        print(f"Output: {result.stdout if result else 'N/A'}", file=sys.stderr)
        raise


def get_epoch_group_data(epoch_id: int, height: int) -> Dict:
    """Query EpochGroupData at a specific height"""
    print(f"Querying epoch {epoch_id} at height {height:,}...")
    result = query_cli(
        ['query', 'inference', 'show-epoch-group-data', str(epoch_id)],
        height=height
    )
    return result.get('epoch_group_data', {})


def parse_validation_weights(validation_weights: List[Dict]) -> List[ParticipantData]:
    """Parse validation weights into participant data"""
    participants = []

    for vw in validation_weights:
        address = vw.get('member_address', '')
        base_weight = int(vw.get('weight', 0))
        confirmation_weight = int(vw.get('confirmation_weight', base_weight))

        if base_weight <= 0:
            continue

        confirmation_ratio = confirmation_weight / base_weight if base_weight > 0 else 0

        participants.append(ParticipantData(
            address=address,
            base_weight=base_weight,
            confirmation_weight=confirmation_weight,
            confirmation_ratio=confirmation_ratio
        ))

    return participants


def calculate_epoch_stats(epoch_id: int, participants: List[ParticipantData]) -> EpochStats:
    """Calculate statistical summary for an epoch"""
    if not participants:
        return EpochStats(
            epoch_id=epoch_id,
            total_participants=0,
            mean_confirmation_ratio=0.0,
            median_confirmation_ratio=0.0,
            std_confirmation_ratio=0.0,
            percent_below_50=0.0,
            percent_in_25_50_range=0.0,
            participants=[]
        )

    ratios = [p.confirmation_ratio for p in participants]
    ratios_sorted = sorted(ratios)
    n = len(ratios)

    # Mean
    mean_ratio = sum(ratios) / n

    # Median
    if n % 2 == 0:
        median_ratio = (ratios_sorted[n//2 - 1] + ratios_sorted[n//2]) / 2
    else:
        median_ratio = ratios_sorted[n//2]

    # Standard deviation
    variance = sum((r - mean_ratio) ** 2 for r in ratios) / n
    std_ratio = variance ** 0.5

    # Percentage below 50%
    below_50 = sum(1 for r in ratios if r < 0.5)
    percent_below_50 = (below_50 / n) * 100

    # Percentage in 25-50% range
    in_25_50 = sum(1 for r in ratios if 0.25 <= r < 0.5)
    percent_in_25_50 = (in_25_50 / n) * 100

    return EpochStats(
        epoch_id=epoch_id,
        total_participants=n,
        mean_confirmation_ratio=mean_ratio,
        median_confirmation_ratio=median_ratio,
        std_confirmation_ratio=std_ratio,
        percent_below_50=percent_below_50,
        percent_in_25_50_range=percent_in_25_50,
        participants=participants
    )


def fetch_epoch_data(epoch_id: int) -> EpochStats:
    """Fetch and parse all data for a single epoch"""
    print(f"\n{'='*60}")
    print(f"Fetching data for epoch {epoch_id}")
    print(f"{'='*60}")

    # Get end height
    if epoch_id not in EPOCH_END_HEIGHTS:
        raise ValueError(f"Unknown epoch {epoch_id}. Known epochs: {list(EPOCH_END_HEIGHTS.keys())}")

    height = EPOCH_END_HEIGHTS[epoch_id]

    # Query epoch group data
    epoch_group_data = get_epoch_group_data(epoch_id, height)
    validation_weights = epoch_group_data.get('validation_weights', [])

    print(f"Found {len(validation_weights)} participants in epoch {epoch_id}")

    # Parse participants
    participants = parse_validation_weights(validation_weights)

    # Calculate stats
    stats = calculate_epoch_stats(epoch_id, participants)

    print(f"\nEpoch {epoch_id} Statistics:")
    print(f"  Total Participants: {stats.total_participants}")
    print(f"  Mean Confirmation Ratio: {stats.mean_confirmation_ratio:.2%}")
    print(f"  Median Confirmation Ratio: {stats.median_confirmation_ratio:.2%}")
    print(f"  Std Dev: {stats.std_confirmation_ratio:.2%}")
    print(f"  % Below 50%: {stats.percent_below_50:.1f}%")
    print(f"  % in 25-50% range: {stats.percent_in_25_50_range:.1f}%")

    return stats


def save_epoch_data(stats: EpochStats, output_file: str):
    """Save epoch statistics and participant data to JSON file"""
    data = {
        "epoch_id": stats.epoch_id,
        "total_participants": stats.total_participants,
        "mean_confirmation_ratio": stats.mean_confirmation_ratio,
        "median_confirmation_ratio": stats.median_confirmation_ratio,
        "std_confirmation_ratio": stats.std_confirmation_ratio,
        "percent_below_50": stats.percent_below_50,
        "percent_in_25_50_range": stats.percent_in_25_50_range,
        "participants": [
            {
                "address": p.address,
                "base_weight": p.base_weight,
                "confirmation_weight": p.confirmation_weight,
                "confirmation_ratio": p.confirmation_ratio
            }
            for p in stats.participants
        ]
    }

    with open(output_file, 'w') as f:
        json.dump(data, f, indent=2)
    print(f"\nSaved epoch {stats.epoch_id} data to {output_file}")


def main():
    """Main entry point"""
    if len(sys.argv) < 2:
        print("Usage: fetch_epoch_data.py <epoch_id> [epoch_id ...]")
        print("Example: fetch_epoch_data.py 130 131 132 133 134 135")
        sys.exit(1)

    epoch_ids = [int(arg) for arg in sys.argv[1:]]

    all_stats = []
    for epoch_id in epoch_ids:
        try:
            stats = fetch_epoch_data(epoch_id)
            save_epoch_data(stats, f"epoch_{epoch_id}_data.json")
            all_stats.append(stats)
        except Exception as e:
            print(f"Error fetching epoch {epoch_id}: {e}", file=sys.stderr)
            import traceback
            traceback.print_exc()
            continue

    # Print comparative summary
    if len(all_stats) > 1:
        print(f"\n{'='*60}")
        print("COMPARATIVE SUMMARY")
        print(f"{'='*60}")
        print(f"{'Epoch':<8} {'Participants':<15} {'Mean CR':<12} {'% <50%':<12} {'% 25-50%':<12}")
        print(f"{'-'*60}")
        for stats in all_stats:
            print(f"{stats.epoch_id:<8} {stats.total_participants:<15} "
                  f"{stats.mean_confirmation_ratio:<12.2%} "
                  f"{stats.percent_below_50:<12.1f}% "
                  f"{stats.percent_in_25_50_range:<12.1f}%")


if __name__ == "__main__":
    main()
