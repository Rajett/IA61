#!/usr/bin/env python3
"""
Q1 Simplified: Test 04_obstacle_env with different ant counts
to see if more ants help improve 67% score
"""

import subprocess
import time

ENV = "envs/04_obstacle_env.txt"
STRATEGY = "strategies/smart.py"

ant_counts = [50, 75, 100, 125, 150]  # Test different ant counts
runs_per_count = 3  # Faster: 3 runs instead of 10

print("Testing 04_obstacle_env with different ant counts...")
print("=" * 60)

for ant_count in ant_counts:
    scores = []
    times = []
    
    for run in range(1, runs_per_count + 1):
        cmd = [
            "python", "simulation.py",
            "--env", ENV,
            "--strategy-file", STRATEGY,
            "--ants", str(ant_count)
        ]
        
        start = time.time()
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        elapsed = time.time() - start
        
        # Parse score from last line (usually shows percentage)
        output_lines = result.stdout.strip().split('\n')
        for line in reversed(output_lines):
            if '%' in line or 'collected' in line.lower():
                print(f"  Run {run}: {line}")
                break
        
        times.append(elapsed)
    
    print(f"Ant count {ant_count}: avg time {sum(times)/len(times):.1f}s")
    print()

print("=" * 60)
print("If 04_obstacle improves significantly with more ants,")
print("this suggests population size affects obstacle navigation.")
