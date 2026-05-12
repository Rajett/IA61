#!/usr/bin/env python3
"""
Generate plots from Q1 results
"""

import json
import matplotlib.pyplot as plt

with open("q1_results.json") as f:
    data = json.load(f)

points = data["data"]
ant_counts = [p["ant_count"] for p in points]
steps_means = [p["steps_mean"] for p in points]
steps_stds = [p["steps_std"] for p in points]
times_means = [p["time_mean"] for p in points]
times_stds = [p["time_std"] for p in points]

# Plot 1: Steps vs Ant Count
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))

ax1.errorbar(ant_counts, steps_means, yerr=steps_stds, fmt='o-', capsize=5)
ax1.set_xlabel("Number of Ants")
ax1.set_ylabel("Steps to Objective (mean ± std)")
ax1.set_title("Q1: Steps vs Ant Count\n(05_square_four_food_spots)")
ax1.grid(True, alpha=0.3)

ax2.errorbar(ant_counts, times_means, yerr=times_stds, fmt='s-', capsize=5, color='orange')
ax2.set_xlabel("Number of Ants")
ax2.set_ylabel("Execution Time (seconds, mean ± std)")
ax2.set_title("Q1: Time vs Ant Count\n(05_square_four_food_spots)")
ax2.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig("q1_results.png", dpi=150)
print("Saved q1_results.png")
plt.show()
