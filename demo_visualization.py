#!/usr/bin/env python3
"""
Demo script to showcase the visualization system functionality.
Run this script to see interactive charts and test export functionality.
"""
import sys
import os
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime
import tempfile

# Add the project root to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from models.base import SimulationResult
from gui.chart_factory import ChartFactory, ChartType
from gui.data_export import DataExporter, ExportFormat

def create_sample_results():
    """Create sample simulation results for demonstration."""
    results = []
    
    # Logistic Growth Model
    time_data = np.linspace(0, 20, 200)
    population_data = 1000 / (1 + 99 * np.exp(-0.5 * time_data))
    growth_rate_data = 0.5 * (1 - population_data / 1000)
    
    logistic_result = SimulationResult(
        model_name="Logistic Growth Model",
        parameters={
            'initial_population': 10,
            'growth_rate': 0.5,
            'carrying_capacity': 1000
        },
        timestamp=datetime.now(),
        execution_time=1.2,
        data={
            'time': time_data,
            'population': population_data,
            'growth_rate': growth_rate_data,
            'carrying_capacity': np.full_like(time_data, 1000)
        },
        metadata={'model_type': 'population_dynamics'},
        success=True
    )
    results.append(logistic_result)
    
    # Predator-Prey Model (Lotka-Volterra)
    time_data = np.linspace(0, 15, 150)
    prey_data = 10 + 5 * np.sin(0.8 * time_data) * np.exp(-0.05 * time_data)
    predator_data = 5 + 3 * np.cos(0.8 * time_data + np.pi/4) * np.exp(-0.05 * time_data)
    
    predator_prey_result = SimulationResult(
        model_name="Lotka-Volterra Model",
        parameters={
            'prey_growth_rate': 0.8,
            'predation_rate': 0.3,
            'predator_efficiency': 0.2,
            'predator_death_rate': 0.5
        },
        timestamp=datetime.now(),
        execution_time=1.8,
        data={
            'time': time_data,
            'prey_population': prey_data,
            'predator_population': predator_data
        },
        metadata={'model_type': 'predator_prey'},
        success=True
    )
    results.append(predator_prey_result)
    
    # SIR Epidemic Model
    time_data = np.linspace(0, 30, 300)
    susceptible_data = 1000 * np.exp(-0.1 * time_data)
    infected_data = 1000 * (1 - np.exp(-0.1 * time_data)) * np.exp(-0.05 * time_data)
    recovered_data = 1000 - susceptible_data - infected_data
    
    sir_result = SimulationResult(
        model_name="SIR Epidemic Model",
        parameters={
            'infection_rate': 0.3,
            'recovery_rate': 0.1,
            'population_size': 1000
        },
        timestamp=datetime.now(),
        execution_time=0.9,
        data={
            'time': time_data,
            'susceptible': susceptible_data,
            'infected': infected_data,
            'recovered': recovered_data
        },
        metadata={'model_type': 'epidemic'},
        success=True
    )
    results.append(sir_result)
    
    return results

def demo_chart_types():
    """Demonstrate different chart types."""
    print("=== Chart Types Demo ===")
    
    results = create_sample_results()
    
    # Demo each chart type
    chart_types = [
        (ChartType.LINE, "Line Chart - Time Series"),
        (ChartType.SCATTER, "Scatter Plot - Variable Relationships"),
        (ChartType.BAR, "Bar Chart - Final Values"),
        (ChartType.HISTOGRAM, "Histogram - Data Distributions"),
        (ChartType.PHASE_PORTRAIT, "Phase Portrait - Dynamic Systems"),
        (ChartType.HEATMAP, "Heatmap - Variable Correlations")
    ]
    
    for i, (chart_type, description) in enumerate(chart_types):
        print(f"\n{i+1}. {description}")
        
        # Use appropriate result for each chart type
        if chart_type == ChartType.PHASE_PORTRAIT:
            result = results[1]  # Predator-prey for phase portrait
        else:
            result = results[0]  # Logistic growth for others
        
        try:
            fig = ChartFactory.create_chart(result, chart_type)
            
            # Show the chart
            plt.figure(fig.number)
            plt.show(block=False)
            
            print(f"   ✓ {chart_type} chart created successfully")
            print(f"   - Model: {result.model_name}")
            print(f"   - Variables: {list(result.data.keys())}")
            
        except Exception as e:
            print(f"   ✗ Error creating {chart_type} chart: {str(e)}")
    
    input("\nPress Enter to continue to export demo...")
    plt.close('all')

def demo_data_export():
    """Demonstrate data export functionality."""
    print("\n=== Data Export Demo ===")
    
    results = create_sample_results()
    exporter = DataExporter()
    
    # Create temporary directory for exports
    temp_dir = tempfile.mkdtemp()
    print(f"Export directory: {temp_dir}")
    
    # Test different export formats
    export_formats = [
        (ExportFormat.CSV, "CSV - Comma Separated Values"),
        (ExportFormat.JSON, "JSON - JavaScript Object Notation"),
        (ExportFormat.EXCEL, "Excel - Spreadsheet Format")
    ]
    
    print("\n1. Single Result Export:")
    result = results[0]
    
    for fmt, description in export_formats:
        extension = fmt if fmt != ExportFormat.EXCEL else 'xlsx'
        filepath = os.path.join(temp_dir, f"logistic_growth.{extension}")
        
        try:
            success = exporter.export_simulation_data(
                result, filepath, fmt, include_metadata=True
            )
            
            if success:
                file_size = os.path.getsize(filepath) / 1024  # KB
                print(f"   ✓ {description}: {filepath} ({file_size:.1f} KB)")
            else:
                print(f"   ✗ Failed to export {description}")
                
        except Exception as e:
            print(f"   ✗ Error exporting {description}: {str(e)}")
    
    print("\n2. Batch Export:")
    try:
        exported_files = exporter.batch_export_data(
            results, temp_dir, ExportFormat.CSV, 
            filename_template="{model_name}_{index}"
        )
        
        print(f"   ✓ Batch exported {len(exported_files)} files:")
        for filepath in exported_files:
            filename = os.path.basename(filepath)
            file_size = os.path.getsize(filepath) / 1024
            print(f"     - {filename} ({file_size:.1f} KB)")
            
    except Exception as e:
        print(f"   ✗ Batch export error: {str(e)}")
    
    print("\n3. Export Summary:")
    try:
        summary_path = exporter.create_export_summary(results, temp_dir)
        print(f"   ✓ Summary created: {os.path.basename(summary_path)}")
        
        # Show summary content
        import json
        with open(summary_path, 'r') as f:
            summary = json.load(f)
            print(f"     - Total results: {summary['total_results']}")
            print(f"     - Export timestamp: {summary['export_timestamp']}")
            
    except Exception as e:
        print(f"   ✗ Summary creation error: {str(e)}")
    
    print(f"\n📁 All exported files are in: {temp_dir}")
    return temp_dir

def demo_chart_export():
    """Demonstrate chart export functionality."""
    print("\n=== Chart Export Demo ===")
    
    results = create_sample_results()
    exporter = DataExporter()
    
    # Create temporary directory for chart exports
    temp_dir = tempfile.mkdtemp()
    print(f"Chart export directory: {temp_dir}")
    
    # Export charts in different formats
    image_formats = [
        (ExportFormat.PNG, "PNG - Portable Network Graphics"),
        (ExportFormat.SVG, "SVG - Scalable Vector Graphics"),
        (ExportFormat.PDF, "PDF - Portable Document Format")
    ]
    
    result = results[0]  # Use logistic growth
    
    print(f"\nExporting charts for: {result.model_name}")
    
    for fmt, description in image_formats:
        try:
            # Create chart
            fig = ChartFactory.create_chart(result, ChartType.LINE)
            
            # Export chart
            filepath = os.path.join(temp_dir, f"logistic_growth_chart.{fmt}")
            success = exporter.export_chart(fig, filepath, fmt, dpi=300)
            
            if success:
                file_size = os.path.getsize(filepath) / 1024  # KB
                print(f"   ✓ {description}: {os.path.basename(filepath)} ({file_size:.1f} KB)")
            else:
                print(f"   ✗ Failed to export {description}")
            
            plt.close(fig)
            
        except Exception as e:
            print(f"   ✗ Error exporting {description}: {str(e)}")
    
    # Batch export multiple chart types
    print(f"\nBatch exporting different chart types:")
    
    chart_types = [ChartType.LINE, ChartType.BAR, ChartType.HISTOGRAM]
    figures_to_export = []
    
    for chart_type in chart_types:
        try:
            fig = ChartFactory.create_chart(result, chart_type)
            filename = f"logistic_{chart_type}_chart"
            figures_to_export.append((fig, filename))
        except Exception as e:
            print(f"   ✗ Error creating {chart_type} chart: {str(e)}")
    
    try:
        exported_charts = exporter.batch_export_charts(
            figures_to_export, temp_dir, ExportFormat.PNG, dpi=200
        )
        
        print(f"   ✓ Batch exported {len(exported_charts)} charts:")
        for filepath in exported_charts:
            filename = os.path.basename(filepath)
            file_size = os.path.getsize(filepath) / 1024
            print(f"     - {filename} ({file_size:.1f} KB)")
            
    except Exception as e:
        print(f"   ✗ Batch chart export error: {str(e)}")
    
    # Close any remaining figures
    for fig, _ in figures_to_export:
        plt.close(fig)
    
    print(f"\n📁 All chart files are in: {temp_dir}")
    return temp_dir

def demo_comparison_export():
    """Demonstrate comparison export functionality."""
    print("\n=== Comparison Export Demo ===")
    
    from gui.data_export import ComparisonExporter
    
    results = create_sample_results()
    comparison_exporter = ComparisonExporter()
    
    temp_dir = tempfile.mkdtemp()
    print(f"Comparison export directory: {temp_dir}")
    
    print(f"\nComparing {len(results)} simulation results:")
    for i, result in enumerate(results):
        print(f"   {i+1}. {result.model_name} ({result.execution_time:.1f}s)")
    
    # Export comparison table
    try:
        filepath = os.path.join(temp_dir, "results_comparison.csv")
        success = comparison_exporter.export_comparison_table(
            results, filepath, format_type=ExportFormat.CSV
        )
        
        if success:
            file_size = os.path.getsize(filepath) / 1024
            print(f"   ✓ Comparison table: {os.path.basename(filepath)} ({file_size:.1f} KB)")
        else:
            print(f"   ✗ Failed to export comparison table")
            
    except Exception as e:
        print(f"   ✗ Comparison export error: {str(e)}")
    
    # Export parameter comparison
    try:
        filepath = os.path.join(temp_dir, "parameter_comparison.xlsx")
        success = comparison_exporter.export_parameter_comparison(
            results, filepath, format_type=ExportFormat.EXCEL
        )
        
        if success:
            file_size = os.path.getsize(filepath) / 1024
            print(f"   ✓ Parameter comparison: {os.path.basename(filepath)} ({file_size:.1f} KB)")
        else:
            print(f"   ✗ Failed to export parameter comparison")
            
    except Exception as e:
        print(f"   ✗ Parameter comparison error: {str(e)}")
    
    print(f"\n📁 All comparison files are in: {temp_dir}")
    return temp_dir

def main():
    """Main demo function."""
    print("🧬 Biological Simulation Visualization Demo")
    print("=" * 50)
    
    try:
        # Check if matplotlib backend supports display
        import matplotlib
        print(f"Matplotlib backend: {matplotlib.get_backend()}")
        
        # Run demos
        demo_chart_types()
        
        data_dir = demo_data_export()
        chart_dir = demo_chart_export()
        comparison_dir = demo_comparison_export()
        
        print("\n" + "=" * 50)
        print("🎉 Demo completed successfully!")
        print("\nGenerated files:")
        print(f"📊 Data exports: {data_dir}")
        print(f"📈 Chart exports: {chart_dir}")
        print(f"📋 Comparison exports: {comparison_dir}")
        
        print("\nYou can now:")
        print("1. Open the exported CSV/Excel files to see the data")
        print("2. View the exported PNG/SVG/PDF charts")
        print("3. Check the comparison tables")
        print("4. Review the export summary JSON files")
        
    except ImportError as e:
        print(f"❌ Import error: {str(e)}")
        print("Make sure all required packages are installed:")
        print("pip install numpy matplotlib pandas openpyxl")
        
    except Exception as e:
        print(f"❌ Demo error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()