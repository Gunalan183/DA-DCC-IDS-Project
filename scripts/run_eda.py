"""
Run Exploratory Data Analysis
Generates visualizations and summary reports for the TON_IoT dataset.
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import json

from backend.ml.dataset_loader import TONIoTDatasetLoader

# Settings
plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette("husl")
OUTPUT_DIR = Path("reports/eda")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

def main():
    print("\n" + "="*70)
    print("TON_IoT Dataset - Exploratory Data Analysis")
    print("="*70)
    
    # Load dataset
    print("\n[1/6] Loading dataset...")
    loader = TONIoTDatasetLoader("train_test_network.csv")
    df = loader.load_data()
    print(f"✓ Loaded {len(df):,} rows × {df.shape[1]} columns")
    
    # Validate and map classes
    print("\n[2/6] Validating dataset...")
    validation = loader.validate_dataset()
    loader.map_classes()
    known_df, unknown_df = loader.split_known_unknown()
    print(f"✓ Known samples: {len(known_df):,}")
    print(f"✓ Unknown samples: {len(unknown_df):,}")
    
    # Generate visualizations
    print("\n[3/6] Generating attack distribution chart...")
    fig, axes = plt.subplots(1, 2, figsize=(16, 6))
    
    type_counts = df['type'].value_counts().sort_values(ascending=False)
    
    # Bar plot
    type_counts.plot(kind='bar', ax=axes[0], color='steelblue')
    axes[0].set_title('Attack Type Distribution', fontsize=14, fontweight='bold')
    axes[0].set_xlabel('Attack Type', fontsize=12)
    axes[0].set_ylabel('Count', fontsize=12)
    axes[0].tick_params(axis='x', rotation=45)
    axes[0].grid(axis='y', alpha=0.3)
    
    # Pie chart
    type_counts.plot(kind='pie', ax=axes[1], autopct='%1.1f%%', startangle=90)
    axes[1].set_title('Attack Type Distribution (%)', fontsize=14, fontweight='bold')
    axes[1].set_ylabel('')
    
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / 'attack_type_distribution.png', dpi=300, bbox_inches='tight')
    plt.close()
    print(f"✓ Saved: {OUTPUT_DIR}/attack_type_distribution.png")
    
    # Known vs Unknown visualization
    print("\n[4/6] Generating known vs unknown chart...")
    fig, ax = plt.subplots(figsize=(10, 6))
    
    categories = ['Known Classes\n(Training)', 'Unknown Classes\n(Open-Set Testing)']
    counts = [len(known_df), len(unknown_df)]
    colors = ['#2ecc71', '#e74c3c']
    
    bars = ax.bar(categories, counts, color=colors, alpha=0.7, edgecolor='black')
    ax.set_title('Known vs Unknown Class Distribution', fontsize=16, fontweight='bold')
    ax.set_ylabel('Number of Samples', fontsize=12)
    ax.grid(axis='y', alpha=0.3)
    
    for bar, count in zip(bars, counts):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
                f'{count:,}\n({count/len(df)*100:.1f}%)',
                ha='center', va='bottom', fontsize=12, fontweight='bold')
    
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / 'known_vs_unknown.png', dpi=300, bbox_inches='tight')
    plt.close()
    print(f"✓ Saved: {OUTPUT_DIR}/known_vs_unknown.png")
    
    # Correlation heatmap
    print("\n[5/6] Generating correlation heatmap...")
    numeric_features = df.select_dtypes(include=[np.number]).columns.tolist()
    # Exclude target columns
    numeric_features = [f for f in numeric_features if f not in ['label', 'attack_class']]
    
    correlation_matrix = df[numeric_features].corr()
    
    plt.figure(figsize=(12, 10))
    sns.heatmap(correlation_matrix, annot=False, cmap='coolwarm', center=0, 
                square=True, linewidths=0.5, cbar_kws={"shrink": 0.8})
    plt.title('Feature Correlation Heatmap', fontsize=14, fontweight='bold')
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / 'correlation_heatmap.png', dpi=300, bbox_inches='tight')
    plt.close()
    print(f"✓ Saved: {OUTPUT_DIR}/correlation_heatmap.png")
    
    # Generate summary report
    print("\n[6/6] Generating summary report...")
    summary = loader.get_summary_statistics()
    class_dist = loader.get_class_distribution()
    
    report = {
        "dataset_summary": summary,
        "class_distribution": class_dist,
        "known_classes": {
            "count": len(known_df),
            "percentage": f"{len(known_df)/len(df)*100:.2f}%",
            "classes": list(loader.KNOWN_CLASSES.keys())
        },
        "unknown_classes": {
            "count": len(unknown_df),
            "percentage": f"{len(unknown_df)/len(df)*100:.2f}%",
            "classes": list(loader.UNKNOWN_CLASSES.keys())
        },
        "feature_info": {
            "total_features": len(loader.get_feature_columns()),
            "numeric_features": len(numeric_features),
            "categorical_features": len(loader.get_feature_columns()) - len(numeric_features)
        }
    }
    
    # Save report as JSON
    with open(OUTPUT_DIR / 'dataset_summary.json', 'w') as f:
        json.dump(report, f, indent=2)
    
    print(f"✓ Saved: {OUTPUT_DIR}/dataset_summary.json")
    
    # Print summary
    print("\n" + "="*70)
    print("EDA Summary")
    print("="*70)
    print(f"Total Samples:        {summary['total_samples']:,}")
    print(f"Total Features:       {summary['total_features']}")
    print(f"Numeric Features:     {summary['numeric_features']}")
    print(f"Categorical Features: {summary['categorical_features']}")
    print(f"Missing Values:       {summary['missing_values_total']}")
    print(f"Duplicate Rows:       {summary['duplicate_rows']:,}")
    print(f"Memory Usage:         {summary['memory_usage_mb']:.2f} MB")
    print(f"\nKnown Classes:        {len(known_df):,} ({len(known_df)/len(df)*100:.1f}%)")
    print(f"Unknown Classes:      {len(unknown_df):,} ({len(unknown_df)/len(df)*100:.1f}%)")
    print("\n" + "="*70)
    print("✓ EDA Complete! Check the 'reports/eda/' directory for visualizations.")
    print("="*70 + "\n")

if __name__ == "__main__":
    main()
