#!/usr/bin/env python3
"""
Generate governance proposal JSON for CPoC compensation with 10 GNK minimum constraint.
"""

import json
from typing import List, Dict

# Minimum payout constraint
MIN_PAYOUT_NGONKA = 10_000_000_000  # 10 GNK

def load_compensation_data(epoch: int) -> List[Dict]:
    """Load compensation data for a specific epoch."""
    with open(f'compensation_epoch_{epoch}.json', 'r') as f:
        data = json.load(f)
    return data['compensation_records']

def apply_minimum_constraint(records: List[Dict]) -> tuple[List[Dict], List[Dict]]:
    """Apply 10 GNK minimum constraint and return (adjusted, raised) lists."""
    adjusted = []
    raised = []

    for record in records:
        amount = record['compensation_amount']
        if amount < MIN_PAYOUT_NGONKA:
            raised.append({
                'address': record['address'],
                'original': amount,
                'adjusted': MIN_PAYOUT_NGONKA,
                'epoch': record['epoch']
            })
            # Create adjusted record
            adjusted_record = record.copy()
            adjusted_record['compensation_amount'] = MIN_PAYOUT_NGONKA
            adjusted.append(adjusted_record)
        else:
            adjusted.append(record)

    return adjusted, raised

def generate_outputs(records: List[Dict]) -> List[Dict]:
    """Generate the outputs array for MsgBatchTransferWithVesting."""
    outputs = []

    for record in records:
        outputs.append({
            "recipient": record['address'],
            "amount": [
                {
                    "denom": "ngonka",
                    "amount": str(record['compensation_amount'])
                }
            ]
        })

    return outputs

def main():
    # Load compensation data for both epochs
    print("Loading compensation data...")
    records_132 = load_compensation_data(132)
    records_133 = load_compensation_data(133)

    # Apply minimum constraint
    print("Applying 10 GNK minimum constraint...")
    adjusted_132, raised_132 = apply_minimum_constraint(records_132)
    adjusted_133, raised_133 = apply_minimum_constraint(records_133)

    # Combine all records
    all_records = adjusted_132 + adjusted_133
    all_raised = raised_132 + raised_133

    # Combine duplicates (participants in both epochs) - sum their amounts
    unique_records = {}
    for record in all_records:
        addr = record['address']
        if addr not in unique_records:
            unique_records[addr] = record.copy()
        else:
            # Participant was in both epochs - sum the amounts
            unique_records[addr]['compensation_amount'] += record['compensation_amount']
            unique_records[addr]['epoch'] = '132+133'

    final_records = list(unique_records.values())
    final_records.sort(key=lambda x: x['compensation_amount'], reverse=True)

    # Calculate totals
    original_total = sum(r['compensation_amount'] for r in records_132) + sum(r['compensation_amount'] for r in records_133)
    adjusted_total = sum(r['compensation_amount'] for r in final_records)

    print(f"\n=== Summary ===")
    print(f"Epoch 132 participants: {len(records_132)}")
    print(f"Epoch 133 participants: {len(records_133)}")
    print(f"Unique participants: {len(final_records)}")
    print(f"Raised to minimum: {len(all_raised)}")
    print(f"Original total: {original_total / 1e9:.9f} GONKA")
    print(f"Adjusted total: {adjusted_total / 1e9:.9f} GONKA")
    print(f"Difference: {(adjusted_total - original_total) / 1e9:.9f} GONKA")

    if all_raised:
        print(f"\n=== Raised to 10 GNK minimum ===")
        for item in all_raised:
            print(f"  {item['address']} (epoch {item['epoch']}): {item['original'] / 1e9:.9f} -> {item['adjusted'] / 1e9:.9f} GONKA")

    # Generate outputs for proposal
    outputs = generate_outputs(final_records)

    # Create proposal JSON
    # NOTE: You need to replace the sender address with the correct authority address
    proposal = {
        "messages": [
            {
                "@type": "/inference.streamvesting.MsgBatchTransferWithVesting",
                "sender": "gonka10d07y265gmmuvt4z0w9aw880jnsr700j2h5m33",  # REPLACE WITH CORRECT AUTHORITY
                "outputs": outputs,
                "vesting_epochs": "180"
            }
        ],
        "metadata": json.dumps({
            "title": "CPoC Bug Compensation for Epochs 132-133",
            "authors": ["Gonka Community"],
            "summary": f"Compensation for {len(final_records)} participants affected by CPoC bug in epochs 132-133",
            "details": f"Total compensation: {adjusted_total / 1e9:.2f} GONKA distributed over 180 epochs vesting period. Full analysis: https://github.com/votkon/epoch-132-analysis",
            "proposal_forum_url": "",
            "vote_option_context": ""
        }),
        "deposit": "10000000000ngonka",  # 10 GONKA deposit
        "title": "CPoC Bug Compensation for Epochs 132-133",
        "summary": f"Compensation for {len(final_records)} participants affected by CPoC bug in epochs 132-133. Total: {adjusted_total / 1e9:.2f} GONKA over 180 epochs vesting.",
        "expedited": False
    }

    # Save proposal
    output_file = 'epochs_132_133_compensation_proposal.json'
    with open(output_file, 'w') as f:
        json.dump(proposal, f, indent=2)

    print(f"\n✓ Proposal saved to: {output_file}")
    print(f"\nTo submit:")
    print(f"  inferenced tx gov submit-proposal {output_file} \\")
    print(f"    --from <your-key> \\")
    print(f"    --chain-id inference \\")
    print(f"    --node http://node1.gonka.ai:8000/chain-rpc/ \\")
    print(f"    --gas auto --gas-adjustment 1.5 \\")
    print(f"    --fees 1000000ngonka")

if __name__ == '__main__':
    main()
