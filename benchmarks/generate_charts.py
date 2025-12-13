"""
Generate charts from benchmark results.
Creates individual charts for each database and operation showing simple, medium, and complex query times.
"""

import os
import csv
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path

# Database names and operations
DATABASES = ['PostgreSQL', 'MySQL']
OPERATIONS = ['select']
COMPLEXITY_LEVELS = ['Simple', 'Medium', 'Complex']

# Color scheme for complexity levels
COLORS = {
    'Simple': '#4CAF50',   # Green
    'Medium': '#FF9800',   # Orange
    'Complex': '#F44336'   # Red
}


def load_csv_data(operation):
    """Load benchmark data from CSV file."""
    csv_file = f'results/{operation}_benchmark.csv'
    
    if not os.path.exists(csv_file):
        print(f"Warning: {csv_file} not found!")
        return {}
    
    data = {}
    
    with open(csv_file, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            db_name = row['Database']
            data[db_name] = {
                'simple': float(row['Simple (ms)']),
                'medium': float(row['Medium (ms)']),
                'complex': float(row['Complex (ms)'])
            }
    
    return data


def create_chart(database, operation, data):
    """Create a bar chart for a specific database and operation."""
    if database not in data or not data[database]:
        print(f"No data for {database} - {operation}")
        return
    
    db_data = data[database]
    
    # Prepare data for plotting
    values = [db_data['simple'], db_data['medium'], db_data['complex']]
    
    # Create figure and axis
    fig, ax = plt.subplots(figsize=(10, 6))
    
    # Create bar positions
    x_pos = np.arange(len(COMPLEXITY_LEVELS))
    bar_width = 0.5
    
    # Create bars with different colors
    bars = []
    for i, (level, value) in enumerate(zip(COMPLEXITY_LEVELS, values)):
        bar = ax.bar(x_pos[i], value, bar_width, 
                     label=level, color=COLORS[level], alpha=0.8)
        bars.append(bar)
        
        # Add value labels on top of bars
        ax.text(x_pos[i], value + max(values) * 0.02, f'{value:.2f} ms',
                ha='center', va='bottom', fontweight='bold', fontsize=10)
    
    # Customize chart
    ax.set_xlabel('Complexity Level', fontsize=12, fontweight='bold')
    ax.set_ylabel('Execution Time (ms)', fontsize=12, fontweight='bold')
    ax.set_title(f'{database} - {operation.upper()} Operations', 
                 fontsize=14, fontweight='bold', pad=20)
    ax.set_xticks(x_pos)
    ax.set_xticklabels(COMPLEXITY_LEVELS)
    
    # Add grid for better readability
    ax.grid(axis='y', alpha=0.3, linestyle='--')
    ax.set_axisbelow(True)
    
    # Set y-axis to start from 0
    ax.set_ylim(bottom=0, top=max(values) * 1.15)
    
    # Add legend
    ax.legend(loc='upper left', framealpha=0.9)
    
    # Adjust layout to prevent label cutoff
    plt.tight_layout()
    
    # Save chart
    output_dir = Path('results/charts')
    output_dir.mkdir(parents=True, exist_ok=True)
    
    output_file = output_dir / f'{database.lower()}_{operation}.png'
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"✓ Created: {output_file}")


def create_comparison_chart(operation, all_data):
    """Create a comparison chart showing all databases for one operation."""
    fig, ax = plt.subplots(figsize=(14, 8))
    
    # Prepare data
    x_pos = np.arange(len(DATABASES))
    bar_width = 0.25
    
    # Get max value for y-axis scaling
    max_value = 0
    for db in DATABASES:
        if db in all_data:
            max_value = max(max_value, 
                          all_data[db].get('simple', 0),
                          all_data[db].get('medium', 0),
                          all_data[db].get('complex', 0))
    
    # Create bars for each complexity level
    for i, level in enumerate(['simple', 'medium', 'complex']):
        values = [all_data.get(db, {}).get(level, 0) for db in DATABASES]
        offset = bar_width * (i - 1)
        bars = ax.bar(x_pos + offset, values, bar_width, 
                     label=level.capitalize(), 
                     color=COLORS[level.capitalize()], alpha=0.8)
        
        # Add value labels on bars
        for bar, value in zip(bars, values):
            if value > 0:
                height = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2., height + max_value * 0.02,
                       f'{value:.1f}',
                       ha='center', va='bottom', fontsize=8)
    
    # Customize chart
    ax.set_xlabel('Database', fontsize=12, fontweight='bold')
    ax.set_ylabel('Execution Time (ms)', fontsize=12, fontweight='bold')
    ax.set_title(f'Database Comparison - {operation.upper()} Operations', 
                 fontsize=14, fontweight='bold', pad=20)
    ax.set_xticks(x_pos)
    ax.set_xticklabels(DATABASES, rotation=0)
    
    # Add grid
    ax.grid(axis='y', alpha=0.3, linestyle='--')
    ax.set_axisbelow(True)
    
    # Set y-axis
    ax.set_ylim(bottom=0, top=max_value * 1.15)
    
    # Add legend
    ax.legend(title='Complexity', loc='upper left', framealpha=0.9)
    
    plt.tight_layout()
    
    # Save comparison chart
    output_dir = Path('results/charts')
    output_dir.mkdir(parents=True, exist_ok=True)
    
    output_file = output_dir / f'comparison_{operation}.png'
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"✓ Created comparison: {output_file}")


def create_all_operations_chart(database, all_operations_data):
    """Create a chart showing all operations for one database."""
    fig, ax = plt.subplots(figsize=(14, 8))
    
    # Prepare data
    operations_present = [op for op in OPERATIONS if op in all_operations_data]
    x_pos = np.arange(len(operations_present))
    bar_width = 0.25
    
    # Get max value for y-axis scaling
    max_value = 0
    for op in operations_present:
        if database in all_operations_data[op]:
            max_value = max(max_value,
                          all_operations_data[op][database].get('simple', 0),
                          all_operations_data[op][database].get('medium', 0),
                          all_operations_data[op][database].get('complex', 0))
    
    # Create bars for each complexity level
    for i, level in enumerate(['simple', 'medium', 'complex']):
        values = []
        for op in operations_present:
            if database in all_operations_data[op]:
                values.append(all_operations_data[op][database].get(level, 0))
            else:
                values.append(0)
        
        offset = bar_width * (i - 1)
        bars = ax.bar(x_pos + offset, values, bar_width,
                     label=level.capitalize(),
                     color=COLORS[level.capitalize()], alpha=0.8)
        
        # Add value labels
        for bar, value in zip(bars, values):
            if value > 0:
                height = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2., height + max_value * 0.02,
                       f'{value:.1f}',
                       ha='center', va='bottom', fontsize=8)
    
    # Customize chart
    ax.set_xlabel('Operation', fontsize=12, fontweight='bold')
    ax.set_ylabel('Execution Time (ms)', fontsize=12, fontweight='bold')
    ax.set_title(f'{database} - All Operations Comparison',
                 fontsize=14, fontweight='bold', pad=20)
    ax.set_xticks(x_pos)
    ax.set_xticklabels([op.upper() for op in operations_present], rotation=0)
    
    # Add grid
    ax.grid(axis='y', alpha=0.3, linestyle='--')
    ax.set_axisbelow(True)
    
    # Set y-axis
    ax.set_ylim(bottom=0, top=max_value * 1.15)
    
    # Add legend
    ax.legend(title='Complexity', loc='upper left', framealpha=0.9)
    
    plt.tight_layout()
    
    # Save chart
    output_dir = Path('results/charts')
    output_dir.mkdir(parents=True, exist_ok=True)
    
    output_file = output_dir / f'{database.lower()}_all_operations.png'
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"✓ Created all operations: {output_file}")


def main():
    """Main function to generate all charts."""
    print("=" * 60)
    print("GENERATING BENCHMARK CHARTS")
    print("=" * 60)
    
    # Load all data
    all_operations_data = {}
    for operation in OPERATIONS:
        data = load_csv_data(operation)
        if data:
            all_operations_data[operation] = data
            print(f"\n✓ Loaded data for {operation.upper()}")
    
    if not all_operations_data:
        print("\nError: No data files found! Please run benchmarks first.")
        return
    
    print("\n" + "=" * 60)
    print("Creating individual charts (Database + Operation)...")
    print("=" * 60)
    
    # Create individual charts for each database and operation
    chart_count = 0
    for operation in OPERATIONS:
        if operation in all_operations_data:
            data = all_operations_data[operation]
            print(f"\n{operation.upper()}:")
            for database in DATABASES:
                if database in data:
                    create_chart(database, operation, data)
                    chart_count += 1
    
    print("\n" + "=" * 60)
    print("Creating comparison charts (all databases per operation)...")
    print("=" * 60)
    
    # Create comparison charts for each operation
    for operation in OPERATIONS:
        if operation in all_operations_data:
            print(f"\n{operation.upper()}:")
            create_comparison_chart(operation, all_operations_data[operation])
    
    print("\n" + "=" * 60)
    print("Creating all-operations charts (all operations per database)...")
    print("=" * 60)
    
    # Create all-operations charts for each database
    for database in DATABASES:
        print(f"\n{database}:")
        create_all_operations_chart(database, all_operations_data)
    
    print("\n" + "=" * 60)
    print(f"CHART GENERATION COMPLETED")
    print(f"Total charts created: {chart_count + len(OPERATIONS) + len(DATABASES)}")
    print("=" * 60)
    print(f"\nCharts saved to: results/charts/")
    print("\nChart types generated:")
    print("  1. Individual charts: [database]_[operation].png (16 charts)")
    print("  2. Comparison charts: comparison_[operation].png (4 charts)")
    print("  3. All-operations charts: [database]_all_operations.png (4 charts)")


if __name__ == "__main__":
    main()