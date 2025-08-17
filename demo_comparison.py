#!/usr/bin/env python3
"""
Demo script showing the simulation result comparison system functionality.
"""
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime, timedelta

from models.base import SimulationResult
from gui.comparison import ResultComparator
from gui.chart_factory import ChartType


def create_sample_results():
    """Create sample simulation results for demonstration."""
    base_time = datetime.now()
    time_data = np.linspace(0, 10, 100)
    
    # Result 1: Logistic growth with low growth rate
    result1 = SimulationResult(
        model_name="LogisticGrowth",
        parameters={'growth_rate': 0.1, 'carrying_capacity': 1000, 'initial_population': 10},
        timestamp=base_time,
        execution_time=1.5,
        data={
            'time': time_data,
            'population': 10 * np.exp(0.1 * time_data) / (1 + (10/1000) * (np.exp(0.1 * time_data) - 1)),
            'growth_rate': np.full_like(time_data, 0.1)
        },
        metadata={'solver': 'ode45'},
        success=True
    )
    
    # Result 2: Logistic growth with high growth rate
    result2 = SimulationResult(
        model_name="LogisticGrowth",
        parameters={'growth_rate': 0.3, 'carrying_capacity': 1000, 'initial_population': 10},
        timestamp=base_time + timedelta(minutes=5),
        execution_time=1.8,
        data={
            'time': time_data,
            'population': 10 * np.exp(0.3 * time_data) / (1 + (10/1000) * (np.exp(0.3 * time_data) - 1)),
            'growth_rate': np.full_like(time_data, 0.3)
        },
        metadata={'solver': 'ode45'},
        success=True
    )
    
    # Result 3: Logistic growth with different carrying capacity
    result3 = SimulationResult(
        model_name="LogisticGrowth",
        parameters={'growth_rate': 0.2, 'carrying_capacity': 500, 'initial_population': 10},
        timestamp=base_time + timedelta(minutes=10),
        execution_time=1.2,
        data={
            'time': time_data,
            'population': 10 * np.exp(0.2 * time_data) / (1 + (10/500) * (np.exp(0.2 * time_data) - 1)),
            'growth_rate': np.full_like(time_data, 0.2)
        },
        metadata={'solver': 'ode45'},
        success=True
    )
    
    return [result1, result2, result3]


def demo_comparison_analysis():
    """Demonstrate comparison analysis functionality."""
    print("=== Simulation Result Comparison Demo ===\n")
    
    # Create sample results
    results = create_sample_results()
    print(f"Created {len(results)} sample simulation results")
    
    # Initialize comparator
    comparator = ResultComparator()
    
    # Perform comparison
    print("\n1. Performing comprehensive comparison...")
    comparison = comparator.compare_results(results)
    
    # Display parameter differences
    print("\n2. Parameter Differences:")
    for param_name, param_info in comparison.parameter_differences.items():
        print(f"   {param_name}:")
        print(f"     Values: {param_info['values']}")
        print(f"     Is constant: {param_info['is_constant']}")
        if 'range' in param_info:
            print(f"     Range: {param_info['range']}")
        print()
    
    # Display statistical comparison
    print("3. Statistical Comparison Summary:")
    for var_name, var_stats in comparison.statistical_comparison.items():
        if var_stats['result_count'] > 0:
            mean_comp = var_stats['mean_comparison']
            print(f"   {var_name}:")
            print(f"     Mean values: {[f'{v:.2f}' for v in mean_comp['values']]}")
            print(f"     Mean range: [{mean_comp['range'][0]:.2f}, {mean_comp['range'][1]:.2f}]")
            print(f"     Coefficient of variation: {mean_comp['coefficient_of_variation']:.4f}")
            print()
    
    # Display performance comparison
    print("4. Performance Comparison:")
    perf = comparison.performance_comparison
    print(f"   Execution times: {[f'{t:.2f}s' for t in perf['execution_time']['values']]}")
    print(f"   Average execution time: {perf['execution_time']['mean']:.2f}s")
    print(f"   Success rate: {perf['success_rate']['success_percentage']:.1f}%")
    print()
    
    # Display similarity metrics
    print("5. Similarity Metrics:")
    sim = comparison.similarity_metrics
    print(f"   Average similarity: {sim['average_similarity']:.4f}")
    print(f"   Parameter similarity: {sim['parameter_similarity']:.4f}")
    print(f"   Similarity range: [{sim['min_similarity']:.4f}, {sim['max_similarity']:.4f}]")
    print()
    
    return comparison, results


def demo_visualization():
    """Demonstrate comparison visualization functionality."""
    print("=== Comparison Visualization Demo ===\n")
    
    # Create sample results
    results = create_sample_results()
    comparator = ResultComparator()
    
    # Create overlay charts
    print("1. Creating overlay line chart...")
    overlay_fig = comparator.create_overlay_chart(results, ChartType.LINE, highlight_differences=True)
    overlay_fig.savefig('comparison_overlay_line.png', dpi=150, bbox_inches='tight')
    print("   Saved as 'comparison_overlay_line.png'")
    
    print("2. Creating overlay scatter chart...")
    scatter_fig = comparator.create_overlay_chart(results, ChartType.SCATTER)
    scatter_fig.savefig('comparison_overlay_scatter.png', dpi=150, bbox_inches='tight')
    print("   Saved as 'comparison_overlay_scatter.png'")
    
    print("3. Creating overlay bar chart...")
    bar_fig = comparator.create_overlay_chart(results, ChartType.BAR)
    bar_fig.savefig('comparison_overlay_bar.png', dpi=150, bbox_inches='tight')
    print("   Saved as 'comparison_overlay_bar.png'")
    
    # Create difference chart
    print("4. Creating difference chart...")
    diff_fig = comparator.create_difference_chart(results[0], results[1])
    diff_fig.savefig('comparison_difference.png', dpi=150, bbox_inches='tight')
    print("   Saved as 'comparison_difference.png'")
    
    # Create parameter comparison chart
    print("5. Creating parameter comparison chart...")
    param_fig = comparator.create_parameter_comparison_chart(results)
    param_fig.savefig('comparison_parameters.png', dpi=150, bbox_inches='tight')
    print("   Saved as 'comparison_parameters.png'")
    
    print("\nAll comparison charts have been generated!")


def demo_edge_cases():
    """Demonstrate handling of edge cases."""
    print("=== Edge Case Handling Demo ===\n")
    
    comparator = ResultComparator()
    
    # Test with insufficient results
    print("1. Testing with insufficient results...")
    try:
        comparator.compare_results([])
        print("   ERROR: Should have raised ValueError")
    except ValueError as e:
        print(f"   ✓ Correctly handled: {e}")
    
    # Test with results having no common variables
    print("\n2. Testing with no common variables...")
    result_a = SimulationResult(
        model_name="ModelA", parameters={}, timestamp=datetime.now(),
        execution_time=1.0, data={'var_a': np.array([1, 2, 3])},
        metadata={}, success=True
    )
    result_b = SimulationResult(
        model_name="ModelB", parameters={}, timestamp=datetime.now(),
        execution_time=1.0, data={'var_b': np.array([4, 5, 6])},
        metadata={}, success=True
    )
    
    comparison = comparator.compare_results([result_a, result_b])
    print(f"   ✓ Comparison completed with {len(comparison.statistical_comparison)} common variables")
    
    # Test difference chart with no common variables
    diff_fig = comparator.create_difference_chart(result_a, result_b)
    print("   ✓ Difference chart created (should show 'no common variables' message)")
    
    # Test with NaN values
    print("\n3. Testing with NaN values...")
    nan_data = np.array([1.0, 2.0, np.nan, 4.0, 5.0])
    result_nan = SimulationResult(
        model_name="NaNModel", parameters={'param': 1.0}, timestamp=datetime.now(),
        execution_time=1.0, data={'time': np.arange(5), 'value': nan_data},
        metadata={}, success=True
    )
    
    normal_result = create_sample_results()[0]
    comparison = comparator.compare_results([normal_result, result_nan])
    print("   ✓ Comparison with NaN values handled gracefully")
    
    print("\nAll edge cases handled successfully!")


if __name__ == "__main__":
    # Run all demos
    comparison, results = demo_comparison_analysis()
    print("\n" + "="*50 + "\n")
    demo_visualization()
    print("\n" + "="*50 + "\n")
    demo_edge_cases()
    
    print(f"\n=== Demo Complete ===")
    print(f"Comparison system successfully demonstrated!")
    print(f"- Analyzed {len(results)} simulation results")
    print(f"- Generated {len(comparison.parameter_differences)} parameter comparisons")
    print(f"- Created multiple visualization types")
    print(f"- Handled edge cases gracefully")