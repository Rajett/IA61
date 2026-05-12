#!/usr/bin/env python3
"""
Q2: Vary evaporation rate (0.50 to 0.999) on 05_square_four_food_spots
20 points, 3 runs per point (simplified)
"""

import subprocess
import time
import json

ENV = "envs/05_square_four_food_spots.txt"
STRATEGY = "strategies/smart.py"
ANTS = 100

# Evaporation rates: 20 points from 0.50 to 0.999
evap_rates = [round(0.50 + (0.499 * i / 19), 3) for i in range(20)]

results = {
    "environment": ENV,
    "strategy": STRATEGY,
    "ants": ANTS,
    "data": []
}

print("Q2: Evaporation Rate Experiment")
print(f"Evaporation rates: {evap_rates}")
print("=" * 60)

for evap_rate in evap_rates:
    print(f"\nTesting evaporation={evap_rate}...")
    times = []
    
    for run in range(1, 4):  # 3 runs only (faster)
        cmd = [
            "python", "simulation.py",
            "--env", ENV,
            "--strategy-file", STRATEGY,
            "--ants", str(ANTS),
            "--evaporation", str(evap_rate)
        ]
        
        start = time.time()
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=400)
            elapsed = time.time() - start
            times.append(elapsed)
            print(f"  Run {run}/3: {elapsed:.1f}s")
        except subprocess.TimeoutExpired:
            print(f"  Run {run}/3: TIMEOUT")
    
    if times:
        avg_time = sum(times) / len(times)
        point = {
            "evaporation_rate": evap_rate,
            "avg_time": avg_time,
            "runs": len(times)
        }
        results["data"].append(point)
        print(f"  Average: {avg_time:.1f}s")

with open("q2_results.json", "w") as f:
    json.dump(results, f, indent=2)

print("\n" + "=" * 60)
print("Results saved to q2_results.json")
print("Lower evaporation (closer to 1.0) = longer pheromone trails")
print("Higher evaporation (closer to 0.5) = more exploration")
