"""
Simulation result comparison system for analyzing multiple simulation runs.
"""
from typing import Dict, List, Any, Optional, Tuple, Union
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
import pandas as pd
from datetime import datetime
from dataclasses import dataclass
from scipy import stats
import json

from models.base import SimulationResult
from gui.chart_factory import ChartFactory, ChartType

try:
    from engine.result_processor import ProcessedResult
except ImportError:
    ProcessedResult = None


@dataclass
class ComparisonResult:
    """Result of comparing multiple simulation results."""
    results: List[SimulationResult]
    parameter_differences: Dict[str, Any]
    statistical_comparison: Dict[str, Any]
    performance_comparison: Dict[str, Any]
    similarity_metrics: Dict[str, float]
    timestamp: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'result_count': len(self.results),
            'model_names': [r.model_name for r in self.results],
            'parameter_differences': self.parameter_differences,
            'statistical_comparison': self.statistical_comparison,
            'performance_comparison': self.performance_comparison,
            'similarity_metrics': self.similarity_metrics,
            'timestamp': self.timestamp.isoformat()
        }


class ResultComparator:
    """
    System for comparing multiple simulation results with statistical analysis.
    """
    
    def __init__(self):
        """Initialize the result comparator."""
        pass
    
    def compare_results(self, results: List[SimulationResult]) -> ComparisonResult:
        """
        Compare multiple simulation results.
        
        Args:
            results: List of SimulationResult objects to compare
            
        Returns:
            ComparisonResult with detailed analysis
            
        Raises:
            ValueError: If less than 2 results provided
        """
        if len(results) < 2:
            raise ValueError("At least 2 results are required for comparison")
        
        # Analyze parameter differences
        parameter_differences = self._compare_parameters(results)
        
        # Perform statistical comparison
        statistical_comparison = self._compare_statistics(results)
        
        # Compare performance metrics
        performance_comparison = self._compare_performance(results)
        
        # Calculate similarity metrics
        similarity_metrics = self._calculate_similarity_metrics(results)
        
        return ComparisonResult(
            results=results,
            parameter_differences=parameter_differences,
            statistical_comparison=statistical_comparison,
            performance_comparison=performance_comparison,
            similarity_metrics=similarity_metrics,
            timestamp=datetime.now()
        )
    
    def create_overlay_chart(self, results: List[SimulationResult], 
                           chart_type: str = ChartType.LINE,
                           variables: Optional[List[str]] = None,
                           highlight_differences: bool = True) -> Figure:
        """
        Create an overlay chart showing multiple simulation results.
        
        Args:
            results: List of SimulationResult objects to overlay
            chart_type: Type of chart to create
            variables: Variables to include (None for all common variables)
            highlight_differences: Whether to highlight parameter differences
            
        Returns:
            Matplotlib Figure with overlaid results
        """
        if not results:
            raise ValueError("No results provided for overlay")
        
        fig = Figure(figsize=(12, 8))
        
        if chart_type == ChartType.LINE:
            return self._create_overlay_line_chart(fig, results, variables, highlight_differences)
        elif chart_type == ChartType.SCATTER:
            return self._create_overlay_scatter_chart(fig, results, variables, highlight_differences)
        elif chart_type == ChartType.BAR:
            return self._create_overlay_bar_chart(fig, results, variables, highlight_differences)
        else:
            raise ValueError(f"Overlay not supported for chart type: {chart_type}")
    
    def create_difference_chart(self, result1: SimulationResult, 
                              result2: SimulationResult,
                              variables: Optional[List[str]] = None) -> Figure:
        """
        Create a chart showing differences between two simulation results.
        
        Args:
            result1: First simulation result
            result2: Second simulation result
            variables: Variables to compare (None for all common variables)
            
        Returns:
            Matplotlib Figure showing differences
        """
        fig = Figure(figsize=(12, 6))
        ax = fig.add_subplot(111)
        
        # Find common variables
        common_vars = self._find_common_variables([result1, result2])
        if variables:
            common_vars = [var for var in variables if var in common_vars]
        
        # Find time variable
        time_key = ChartFactory._find_time_variable(result1.data)
        if time_key and time_key in common_vars:
            common_vars.remove(time_key)
        
        if not common_vars:
            ax.text(0.5, 0.5, 'No common variables found for comparison',
                   ha='center', va='center', transform=ax.transAxes,
                   fontsize=14, color='gray')
            return fig
        
        # Get time data (use the shorter time series)
        time1 = result1.data.get(time_key, np.arange(len(list(result1.data.values())[0])))
        time2 = result2.data.get(time_key, np.arange(len(list(result2.data.values())[0])))
        
        # Interpolate to common time grid
        min_len = min(len(time1), len(time2))
        common_time = np.linspace(
            max(time1[0], time2[0]), 
            min(time1[-1], time2[-1]), 
            min_len
        )
        
        colors = plt.cm.tab10(np.linspace(0, 1, len(common_vars)))
        
        for i, var in enumerate(common_vars):
            if var in result1.data and var in result2.data:
                # Interpolate both series to common time grid
                data1_interp = np.interp(common_time, time1, result1.data[var])
                data2_interp = np.interp(common_time, time2, result2.data[var])
                
                # Calculate difference
                difference = data1_interp - data2_interp
                
                ax.plot(common_time, difference, 
                       label=f'{var} difference', 
                       color=colors[i], linewidth=2)
        
        ax.axhline(y=0, color='black', linestyle='--', alpha=0.5)
        ax.set_xlabel('Time')
        ax.set_ylabel('Difference (Result 1 - Result 2)')
        ax.set_title(f'Difference Analysis: {result1.model_name} vs {result2.model_name}')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        fig.tight_layout()
        return fig
    
    def create_parameter_comparison_chart(self, results: List[SimulationResult]) -> Figure:
        """
        Create a chart highlighting parameter differences between results.
        
        Args:
            results: List of SimulationResult objects
            
        Returns:
            Matplotlib Figure showing parameter comparison
        """
        fig = Figure(figsize=(12, 8))
        
        # Get parameter differences
        param_diff = self._compare_parameters(results)
        
        # Filter to only parameters that vary
        varying_params = {
            name: info for name, info in param_diff.items() 
            if not info.get('is_constant', True)
        }
        
        if not varying_params:
            ax = fig.add_subplot(111)
            ax.text(0.5, 0.5, 'All parameters are identical across results',
                   ha='center', va='center', transform=ax.transAxes,
                   fontsize=14, color='gray')
            return fig
        
        # Create subplots for each varying parameter
        n_params = len(varying_params)
        n_cols = min(3, n_params)
        n_rows = (n_params + n_cols - 1) // n_cols
        
        for i, (param_name, param_info) in enumerate(varying_params.items()):
            ax = fig.add_subplot(n_rows, n_cols, i + 1)
            
            values = param_info['values']
            labels = [f"Result {j+1}" for j in range(len(values))]
            
            if param_info.get('range') and all(isinstance(v, (int, float)) for v in values):
                # Numeric parameter - create bar chart
                bars = ax.bar(labels, values)
                ax.set_ylabel('Value')
                
                # Color bars based on deviation from mean
                mean_val = np.mean(values)
                for bar, val in zip(bars, values):
                    if val > mean_val:
                        bar.set_color('lightcoral')
                    elif val < mean_val:
                        bar.set_color('lightblue')
                    else:
                        bar.set_color('lightgray')
            else:
                # Categorical parameter - create text display
                for j, (label, value) in enumerate(zip(labels, values)):
                    ax.text(0.1, 0.9 - j * 0.15, f"{label}: {value}",
                           transform=ax.transAxes, fontsize=10)
                ax.set_xlim(0, 1)
                ax.set_ylim(0, 1)
                ax.set_xticks([])
                ax.set_yticks([])
            
            ax.set_title(param_name.replace('_', ' ').title())
            plt.setp(ax.get_xticklabels(), rotation=45, ha='right')
        
        fig.suptitle('Parameter Comparison Across Results')
        fig.tight_layout()
        return fig
    
    def _compare_parameters(self, results: List[SimulationResult]) -> Dict[str, Any]:
        """Compare parameters across results."""
        all_params = {}
        
        # Collect all parameters, handling missing ones
        for result in results:
            for key, value in result.parameters.items():
                if key not in all_params:
                    all_params[key] = []
                all_params[key].append(value)
        
        # Fill in missing parameters with None
        for key in all_params:
            while len(all_params[key]) < len(results):
                all_params[key].append(None)
        
        # Analyze each parameter
        comparison = {}
        for key, values in all_params.items():
            # Filter out None values for unique count
            non_none_values = [v for v in values if v is not None]
            unique_values = list(set(str(v) for v in non_none_values))  # Convert to string for comparison
            
            comparison[key] = {
                'values': values,
                'unique_count': len(unique_values),
                'is_constant': len(unique_values) <= 1,
                'unique_values': unique_values,
                'missing_count': values.count(None)
            }
            
            # Add range for numeric parameters
            if non_none_values and all(isinstance(v, (int, float)) for v in non_none_values):
                comparison[key]['range'] = [min(non_none_values), max(non_none_values)]
                comparison[key]['mean'] = float(np.mean(non_none_values))
                comparison[key]['std'] = float(np.std(non_none_values))
                comparison[key]['coefficient_of_variation'] = (
                    comparison[key]['std'] / comparison[key]['mean'] 
                    if comparison[key]['mean'] != 0 else float('inf')
                )
        
        return comparison
    
    def _compare_statistics(self, results: List[SimulationResult]) -> Dict[str, Any]:
        """Compare statistical properties across results."""
        comparison = {}
        
        # Find common variables
        common_vars = self._find_common_variables(results)
        
        for var in common_vars:
            var_data = []
            for result in results:
                if var in result.data:
                    data = result.data[var]
                    if len(data) > 0:
                        var_data.append({
                            'mean': float(np.mean(data)),
                            'std': float(np.std(data)),
                            'min': float(np.min(data)),
                            'max': float(np.max(data)),
                            'median': float(np.median(data)),
                            'length': len(data)
                        })
            
            if var_data:
                # Calculate statistics across results
                means = [d['mean'] for d in var_data]
                stds = [d['std'] for d in var_data]
                
                comparison[var] = {
                    'result_count': len(var_data),
                    'individual_stats': var_data,
                    'mean_comparison': {
                        'values': means,
                        'range': [min(means), max(means)],
                        'std': float(np.std(means)),
                        'coefficient_of_variation': float(np.std(means) / np.mean(means)) if np.mean(means) != 0 else float('inf')
                    },
                    'std_comparison': {
                        'values': stds,
                        'range': [min(stds), max(stds)],
                        'mean': float(np.mean(stds))
                    }
                }
                
                # Perform statistical tests if we have enough data
                if len(var_data) >= 2:
                    comparison[var]['statistical_tests'] = self._perform_statistical_tests(
                        [result.data[var] for result in results if var in result.data]
                    )
        
        return comparison
    
    def _compare_performance(self, results: List[SimulationResult]) -> Dict[str, Any]:
        """Compare performance metrics across results."""
        execution_times = [r.execution_time for r in results]
        data_sizes = [sum(len(arr) for arr in r.data.values()) for r in results]
        success_rates = [1 if r.success else 0 for r in results]
        
        return {
            'execution_time': {
                'values': execution_times,
                'mean': float(np.mean(execution_times)),
                'std': float(np.std(execution_times)),
                'min': float(np.min(execution_times)),
                'max': float(np.max(execution_times)),
                'range': float(np.max(execution_times) - np.min(execution_times))
            },
            'data_size': {
                'values': data_sizes,
                'mean': float(np.mean(data_sizes)),
                'std': float(np.std(data_sizes)),
                'min': int(np.min(data_sizes)),
                'max': int(np.max(data_sizes)),
                'range': int(np.max(data_sizes) - np.min(data_sizes))
            },
            'success_rate': {
                'total_runs': len(results),
                'successful_runs': sum(success_rates),
                'success_percentage': float(np.mean(success_rates) * 100),
                'failed_runs': len(results) - sum(success_rates)
            }
        }
    
    def _calculate_similarity_metrics(self, results: List[SimulationResult]) -> Dict[str, float]:
        """Calculate similarity metrics between results."""
        if len(results) < 2:
            return {}
        
        metrics = {}
        common_vars = self._find_common_variables(results)
        
        # Remove time variable for similarity calculation
        time_key = ChartFactory._find_time_variable(results[0].data)
        if time_key and time_key in common_vars:
            common_vars.remove(time_key)
        
        if not common_vars:
            return {'error': 'No common variables for similarity calculation'}
        
        # Calculate pairwise similarities
        similarities = []
        for i in range(len(results)):
            for j in range(i + 1, len(results)):
                sim = self._calculate_pairwise_similarity(results[i], results[j], common_vars)
                similarities.append(sim)
        
        if similarities:
            metrics['average_similarity'] = float(np.mean(similarities))
            metrics['min_similarity'] = float(np.min(similarities))
            metrics['max_similarity'] = float(np.max(similarities))
            metrics['similarity_std'] = float(np.std(similarities))
        
        # Calculate parameter similarity
        param_similarity = self._calculate_parameter_similarity(results)
        metrics['parameter_similarity'] = param_similarity
        
        return metrics
    
    def _calculate_pairwise_similarity(self, result1: SimulationResult, 
                                     result2: SimulationResult, 
                                     variables: List[str]) -> float:
        """Calculate similarity between two results."""
        correlations = []
        
        for var in variables:
            if var in result1.data and var in result2.data:
                data1 = result1.data[var]
                data2 = result2.data[var]
                
                # Ensure same length by interpolation or truncation
                min_len = min(len(data1), len(data2))
                if min_len > 1:
                    if len(data1) != len(data2):
                        # Interpolate to same length
                        x1 = np.linspace(0, 1, len(data1))
                        x2 = np.linspace(0, 1, len(data2))
                        x_common = np.linspace(0, 1, min_len)
                        data1 = np.interp(x_common, x1, data1)
                        data2 = np.interp(x_common, x2, data2)
                    
                    # Calculate correlation
                    if np.std(data1) > 0 and np.std(data2) > 0:
                        corr = np.corrcoef(data1, data2)[0, 1]
                        if not np.isnan(corr):
                            correlations.append(abs(corr))  # Use absolute correlation
        
        return float(np.mean(correlations)) if correlations else 0.0
    
    def _calculate_parameter_similarity(self, results: List[SimulationResult]) -> float:
        """Calculate parameter similarity across results."""
        if len(results) < 2:
            return 1.0
        
        # Get all parameter names
        all_param_names = set()
        for result in results:
            all_param_names.update(result.parameters.keys())
        
        if not all_param_names:
            return 1.0
        
        # Calculate similarity for each parameter
        param_similarities = []
        
        for param_name in all_param_names:
            values = []
            for result in results:
                if param_name in result.parameters:
                    values.append(result.parameters[param_name])
                else:
                    values.append(None)  # Missing parameter
            
            # Calculate similarity for this parameter
            if all(v is not None for v in values):
                if all(isinstance(v, (int, float)) for v in values):
                    # Numeric parameter - use coefficient of variation
                    if np.std(values) == 0:
                        param_similarities.append(1.0)  # All identical
                    else:
                        cv = np.std(values) / np.mean(values) if np.mean(values) != 0 else float('inf')
                        # Convert CV to similarity (0 = identical, higher CV = less similar)
                        similarity = 1.0 / (1.0 + cv)
                        param_similarities.append(similarity)
                else:
                    # Categorical parameter - check if all identical
                    unique_values = set(str(v) for v in values)
                    similarity = 1.0 if len(unique_values) == 1 else 0.0
                    param_similarities.append(similarity)
            else:
                # Some parameters missing - low similarity
                param_similarities.append(0.0)
        
        return float(np.mean(param_similarities)) if param_similarities else 0.0
    
    def _find_common_variables(self, results: List[SimulationResult]) -> List[str]:
        """Find variables common to all results."""
        if not results:
            return []
        
        common_vars = set(results[0].data.keys())
        for result in results[1:]:
            common_vars &= set(result.data.keys())
        
        return list(common_vars)
    
    def _perform_statistical_tests(self, data_arrays: List[np.ndarray]) -> Dict[str, Any]:
        """Perform statistical tests on multiple data arrays."""
        tests = {}
        
        if len(data_arrays) < 2:
            return tests
        
        try:
            # Ensure all arrays have the same length for comparison
            min_len = min(len(arr) for arr in data_arrays)
            truncated_arrays = [arr[:min_len] for arr in data_arrays]
            
            # One-way ANOVA test
            if len(truncated_arrays) >= 2:
                f_stat, p_value = stats.f_oneway(*truncated_arrays)
                tests['anova'] = {
                    'f_statistic': float(f_stat),
                    'p_value': float(p_value),
                    'significant': p_value < 0.05
                }
            
            # Pairwise t-tests for first two arrays
            if len(truncated_arrays) >= 2:
                t_stat, p_value = stats.ttest_ind(truncated_arrays[0], truncated_arrays[1])
                tests['t_test'] = {
                    't_statistic': float(t_stat),
                    'p_value': float(p_value),
                    'significant': p_value < 0.05
                }
            
            # Kolmogorov-Smirnov test for distribution comparison
            if len(truncated_arrays) >= 2:
                ks_stat, p_value = stats.ks_2samp(truncated_arrays[0], truncated_arrays[1])
                tests['ks_test'] = {
                    'ks_statistic': float(ks_stat),
                    'p_value': float(p_value),
                    'significant': p_value < 0.05
                }
                
        except Exception as e:
            tests['error'] = str(e)
        
        return tests
    
    def _create_overlay_line_chart(self, fig: Figure, results: List[SimulationResult], 
                                 variables: Optional[List[str]], 
                                 highlight_differences: bool) -> Figure:
        """Create overlay line chart."""
        ax = fig.add_subplot(111)
        
        # Find common variables
        common_vars = self._find_common_variables(results)
        time_key = ChartFactory._find_time_variable(results[0].data)
        
        if time_key and time_key in common_vars:
            common_vars.remove(time_key)
        
        if variables:
            common_vars = [var for var in variables if var in common_vars]
        
        if not common_vars:
            ax.text(0.5, 0.5, 'No common variables found for overlay',
                   ha='center', va='center', transform=ax.transAxes,
                   fontsize=14, color='gray')
            return fig
        
        # Use only first variable for clarity in overlay
        var = common_vars[0]
        
        colors = plt.cm.tab10(np.linspace(0, 1, len(results)))
        line_styles = ['-', '--', '-.', ':'] * (len(results) // 4 + 1)
        
        for i, result in enumerate(results):
            if var in result.data:
                time_data = result.data.get(time_key, np.arange(len(result.data[var])))
                
                # Create label with parameter differences if highlighting
                label = f"{result.model_name} (Run {i+1})"
                if highlight_differences and len(results) > 1:
                    # Add key parameter differences to label
                    param_diff = self._compare_parameters(results)
                    varying_params = [
                        name for name, info in param_diff.items() 
                        if not info.get('is_constant', True)
                    ]
                    if varying_params:
                        key_param = varying_params[0]  # Show first varying parameter
                        param_value = result.parameters.get(key_param, 'N/A')
                        label += f" ({key_param}={param_value})"
                
                ax.plot(time_data, result.data[var], 
                       label=label, color=colors[i], 
                       linestyle=line_styles[i], linewidth=2)
        
        ax.set_xlabel('Time')
        ax.set_ylabel(var.replace('_', ' ').title())
        ax.set_title(f'Overlay Comparison - {var}')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        fig.tight_layout()
        return fig
    
    def _create_overlay_scatter_chart(self, fig: Figure, results: List[SimulationResult], 
                                    variables: Optional[List[str]], 
                                    highlight_differences: bool) -> Figure:
        """Create overlay scatter chart."""
        ax = fig.add_subplot(111)
        
        # Find common variables
        common_vars = self._find_common_variables(results)
        time_key = ChartFactory._find_time_variable(results[0].data)
        
        if time_key and time_key in common_vars:
            common_vars.remove(time_key)
        
        if variables:
            common_vars = [var for var in variables if var in common_vars]
        
        if len(common_vars) < 2:
            ax.text(0.5, 0.5, 'Need at least 2 common variables for scatter overlay',
                   ha='center', va='center', transform=ax.transAxes,
                   fontsize=14, color='gray')
            return fig
        
        x_var, y_var = common_vars[0], common_vars[1]
        colors = plt.cm.tab10(np.linspace(0, 1, len(results)))
        markers = ['o', 's', '^', 'D', 'v', '<', '>', 'p', '*', 'h']
        
        for i, result in enumerate(results):
            if x_var in result.data and y_var in result.data:
                label = f"{result.model_name} (Run {i+1})"
                
                ax.scatter(result.data[x_var], result.data[y_var],
                          label=label, color=colors[i], 
                          marker=markers[i % len(markers)], 
                          alpha=0.6, s=30)
        
        ax.set_xlabel(x_var.replace('_', ' ').title())
        ax.set_ylabel(y_var.replace('_', ' ').title())
        ax.set_title(f'Overlay Comparison - {x_var} vs {y_var}')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        fig.tight_layout()
        return fig
    
    def _create_overlay_bar_chart(self, fig: Figure, results: List[SimulationResult], 
                                variables: Optional[List[str]], 
                                highlight_differences: bool) -> Figure:
        """Create overlay bar chart for final values."""
        ax = fig.add_subplot(111)
        
        # Find common variables
        common_vars = self._find_common_variables(results)
        time_key = ChartFactory._find_time_variable(results[0].data)
        
        if time_key and time_key in common_vars:
            common_vars.remove(time_key)
        
        if variables:
            common_vars = [var for var in variables if var in common_vars]
        
        if not common_vars:
            ax.text(0.5, 0.5, 'No common variables found for overlay',
                   ha='center', va='center', transform=ax.transAxes,
                   fontsize=14, color='gray')
            return fig
        
        # Create grouped bar chart
        n_results = len(results)
        n_vars = len(common_vars)
        bar_width = 0.8 / n_results
        
        colors = plt.cm.tab10(np.linspace(0, 1, n_results))
        
        for i, result in enumerate(results):
            final_values = []
            for var in common_vars:
                if var in result.data and len(result.data[var]) > 0:
                    final_values.append(result.data[var][-1])
                else:
                    final_values.append(0)
            
            x_positions = np.arange(n_vars) + i * bar_width
            label = f"{result.model_name} (Run {i+1})"
            
            ax.bar(x_positions, final_values, bar_width, 
                  label=label, color=colors[i], alpha=0.8)
        
        ax.set_xlabel('Variables')
        ax.set_ylabel('Final Values')
        ax.set_title('Final Value Comparison')
        ax.set_xticks(np.arange(n_vars) + bar_width * (n_results - 1) / 2)
        ax.set_xticklabels([var.replace('_', ' ').title() for var in common_vars])
        ax.legend()
        ax.grid(True, alpha=0.3, axis='y')
        
        fig.tight_layout()
        return fig