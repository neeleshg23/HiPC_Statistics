import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd

# Data for A: Community Overlap (from your script)
overlap_data = {
    'Conference': ['SC', 'ICS', 'HPDC', 'IPDPS', 'ICPP', 'Cluster', 'CCGrid', 'EuroPar'],
    'Overlap': [131, 86, 86, 256, 116, 114, 136, 59]  # Adjusted order for visualization
}
overlap_df = pd.DataFrame(overlap_data)

# Data for B: Cross-Citation Counts (estimated; replace with real if available)
cross_citation_data = {
    'From': ['From SC', 'From ICS', 'From HPDC'] * 6,
    'To': ['IPDPS', 'ICPP', 'Cluster', 'CCGrid', 'EuroPar', 'HiPC'] * 3,
    'Citations': [500, 200, 150, 100, 50, 50,  # From SC
                  300, 150, 100, 80, 40, 30,   # From ICS
                  200, 100, 80, 60, 30, 20]    # From HPDC
}
cross_df = pd.DataFrame(cross_citation_data)

# Data for C: H-5 Index and Median (estimated; replace with real)
h5_data = {
    'Conference': ['SC', 'HPDC', 'ICS', 'IPDPS', 'ICPP', 'Cluster', 'CCGrid', 'EuroPar', 'HiPC'],
    'h5-index': [60, 28, 30, 35, 25, 24, 25, 22, 18],
    'h5-median': [90, 42, 45, 50, 38, 35, 37, 32, 28]
}
h5_df = pd.DataFrame(h5_data)

# Expanded colors to include all conferences
colors = {'IPDPS': 'blue', 'ICPP': 'orange', 'Cluster': 'green', 'CCGrid': 'cyan', 'EuroPar': 'purple', 'HiPC': 'lime',
          'SC': 'darkblue', 'ICS': 'lightblue', 'HPDC': 'teal'}

# Plot A: Community Overlap
plt.figure(figsize=(8, 6))
sns.barplot(x='Overlap', y='Conference', hue='Conference', data=overlap_df.sort_values('Overlap', ascending=False), palette=colors, legend=False)
plt.title('Community Overlap')
plt.xlabel('')
plt.ylabel('')
plt.tight_layout()
plt.savefig('a_community_overlap.png')

# Plot B: Cross-Citation Counts
plt.figure(figsize=(8, 6))
sns.barplot(x='Citations', y='To', hue='From', data=cross_df, palette='Set2')
plt.title('Cross-Citation Counts')
plt.xlabel('')
plt.ylabel('')
plt.legend(title='From')
plt.tight_layout()
plt.savefig('b_cross_citations.png')

# Plot C: Citation Comparison (h5-index and median)
h5_melt = pd.melt(h5_df, id_vars=['Conference'], value_vars=['h5-index', 'h5-median'], var_name='Metric', value_name='Value')
plt.figure(figsize=(8, 6))
sns.barplot(x='Value', y='Conference', hue='Metric', data=h5_melt, palette={'h5-index': 'blue', 'h5-median': 'orange'})
plt.title('Citation Comparison')
plt.xlabel('')
plt.ylabel('')
plt.legend(title='')
plt.tight_layout()
plt.savefig('c_h5_comparison.png')

print("Plots saved as a_community_overlap.png, b_cross_citations.png, c_h5_comparison.png")
