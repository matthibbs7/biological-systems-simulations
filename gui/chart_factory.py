"""
Chart factory for creating different types of charts from simulation results.
This module contains the core chart generation logic without GUI dependencies.
"""
from typing import Dict, List, Any, Optional
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
import matplotlib.patches as patches

from models.base import SimulationResult


class ChartType:
    """Enumeration of supported chart types."""
    LINE = "line"
    SCATTER = "scatter"
    BAR = "bar"
    HISTOGRAM = "histogram"
    PHASE_PORTRAIT = "phase_portrait"
    HEATMAP = "heatmap"


class ChartFactory:
    """
    Factory class for creating different types of charts based on simulation results.
    """
    
    @staticmethod
    def create_chart(result: SimulationResult, 
                    chart_type: str = ChartType.LINE,
                    variables: Optional[List[str]] = None,
                    **kwargs) -> Figure:
        """
        Create a chart for simulation results.
        
        Args:
            result: SimulationResult to visualize
            chart_type: Type of chart to create
            variables: List of variables to plot (None for all)
            **kwargs: Additional chart-specific parameters
            
        Returns:
            Matplotlib Figure object
        """
        if chart_type == ChartType.LINE:
            return ChartFactory._create_line_chart(result, variables, **kwargs)
        elif chart_type == ChartType.SCATTER:
            return ChartFactory._create_scatter_chart(result, variables, **kwargs)
        elif chart_type == ChartType.BAR:
            return ChartFactory._create_bar_chart(result, variables, **kwargs)
        elif chart_type == ChartType.HISTOGRAM:
            return ChartFactory._create_histogram_chart(result, variables, **kwargs)
        elif chart_type == ChartType.PHASE_PORTRAIT:
            return ChartFactory._create_phase_portrait(result, variables, **kwargs)
        elif chart_type == ChartType.HEATMAP:
            return ChartFactory._create_heatmap_chart(result, variables, **kwargs)
        else:
            raise ValueError(f"Unsupported chart type: {chart_type}")
    
    @staticmethod
    def _create_line_chart(result: SimulationResult, 
                          variables: Optional[List[str]] = None,
                          **kwargs) -> Figure:
        """Create a line chart for time series data."""
        fig = Figure(figsize=(10, 6))
        ax = fig.add_subplot(111)
        
        # Get time data
        time_key = ChartFactory._find_time_variable(result.data)
        if not time_key:
            raise ValueError("No time variable found in simulation data")
        
        time_data = result.data[time_key]
        
        # Determine variables to plot
        if variables is None:
            variables = [key for key in result.data.keys() if key != time_key]
        
        # Plot each variable
        colors = plt.cm.tab10(np.linspace(0, 1, len(variables)))
        for i, var in enumerate(variables):
            if var in result.data:
                ax.plot(time_data, result.data[var], 
                       label=var.replace('_', ' ').title(),
                       color=colors[i], linewidth=2)
        
        ax.set_xlabel('Time')
        ax.set_ylabel('Value')
        ax.set_title(f'{result.model_name} - Time Series')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        fig.tight_layout()
        return fig
    
    @staticmethod
    def _create_scatter_chart(result: SimulationResult, 
                             variables: Optional[List[str]] = None,
                             **kwargs) -> Figure:
        """Create a scatter plot for variable relationships."""
        fig = Figure(figsize=(8, 6))
        ax = fig.add_subplot(111)
        
        if variables is None or len(variables) < 2:
            # Default to first two non-time variables
            time_key = ChartFactory._find_time_variable(result.data)
            available_vars = [key for key in result.data.keys() if key != time_key]
            if len(available_vars) < 2:
                raise ValueError("Need at least 2 variables for scatter plot")
            variables = available_vars[:2]
        
        x_var, y_var = variables[0], variables[1]
        x_data = result.data[x_var]
        y_data = result.data[y_var]
        
        ax.scatter(x_data, y_data, alpha=0.6, s=20)
        ax.set_xlabel(x_var.replace('_', ' ').title())
        ax.set_ylabel(y_var.replace('_', ' ').title())
        ax.set_title(f'{result.model_name} - {x_var} vs {y_var}')
        ax.grid(True, alpha=0.3)
        
        fig.tight_layout()
        return fig
    
    @staticmethod
    def _create_bar_chart(result: SimulationResult, 
                         variables: Optional[List[str]] = None,
                         **kwargs) -> Figure:
        """Create a bar chart for final values comparison."""
        fig = Figure(figsize=(10, 6))
        ax = fig.add_subplot(111)
        
        # Get final values for each variable
        time_key = ChartFactory._find_time_variable(result.data)
        if variables is None:
            variables = [key for key in result.data.keys() if key != time_key]
        
        final_values = []
        labels = []
        for var in variables:
            if var in result.data and len(result.data[var]) > 0:
                final_values.append(result.data[var][-1])
                labels.append(var.replace('_', ' ').title())
        
        bars = ax.bar(labels, final_values)
        ax.set_ylabel('Final Value')
        ax.set_title(f'{result.model_name} - Final Values')
        
        # Add value labels on bars
        for bar, value in zip(bars, final_values):
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height,
                   f'{value:.2f}', ha='center', va='bottom')
        
        plt.setp(ax.get_xticklabels(), rotation=45, ha='right')
        fig.tight_layout()
        return fig
    
    @staticmethod
    def _create_histogram_chart(result: SimulationResult, 
                               variables: Optional[List[str]] = None,
                               **kwargs) -> Figure:
        """Create histograms for data distribution."""
        fig = Figure(figsize=(12, 8))
        
        time_key = ChartFactory._find_time_variable(result.data)
        if variables is None:
            variables = [key for key in result.data.keys() if key != time_key]
        
        n_vars = len(variables)
        n_cols = min(3, n_vars)
        n_rows = (n_vars + n_cols - 1) // n_cols
        
        for i, var in enumerate(variables):
            if var in result.data:
                ax = fig.add_subplot(n_rows, n_cols, i + 1)
                data = result.data[var]
                ax.hist(data, bins=30, alpha=0.7, edgecolor='black')
                ax.set_xlabel(var.replace('_', ' ').title())
                ax.set_ylabel('Frequency')
                ax.set_title(f'Distribution of {var}')
                ax.grid(True, alpha=0.3)
        
        fig.suptitle(f'{result.model_name} - Data Distributions')
        fig.tight_layout()
        return fig
    
    @staticmethod
    def _create_phase_portrait(result: SimulationResult, 
                              variables: Optional[List[str]] = None,
                              **kwargs) -> Figure:
        """Create a phase portrait for dynamic systems."""
        fig = Figure(figsize=(8, 8))
        ax = fig.add_subplot(111)
        
        if variables is None or len(variables) < 2:
            # Try to find suitable variables for phase portrait
            time_key = ChartFactory._find_time_variable(result.data)
            available_vars = [key for key in result.data.keys() if key != time_key]
            if len(available_vars) < 2:
                raise ValueError("Need at least 2 variables for phase portrait")
            variables = available_vars[:2]
        
        x_var, y_var = variables[0], variables[1]
        x_data = result.data[x_var]
        y_data = result.data[y_var]
        
        # Plot trajectory
        ax.plot(x_data, y_data, 'b-', alpha=0.7, linewidth=1)
        
        # Mark start and end points
        ax.plot(x_data[0], y_data[0], 'go', markersize=8, label='Start')
        ax.plot(x_data[-1], y_data[-1], 'ro', markersize=8, label='End')
        
        # Add direction arrows
        n_arrows = min(10, len(x_data) // 10)
        if n_arrows > 0:
            indices = np.linspace(0, len(x_data) - 2, n_arrows, dtype=int)
            for idx in indices:
                dx = x_data[idx + 1] - x_data[idx]
                dy = y_data[idx + 1] - y_data[idx]
                ax.arrow(x_data[idx], y_data[idx], dx, dy,
                        head_width=0.02 * (ax.get_xlim()[1] - ax.get_xlim()[0]),
                        head_length=0.02 * (ax.get_ylim()[1] - ax.get_ylim()[0]),
                        fc='red', ec='red', alpha=0.6)
        
        ax.set_xlabel(x_var.replace('_', ' ').title())
        ax.set_ylabel(y_var.replace('_', ' ').title())
        ax.set_title(f'{result.model_name} - Phase Portrait')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        fig.tight_layout()
        return fig
    
    @staticmethod
    def _create_heatmap_chart(result: SimulationResult, 
                             variables: Optional[List[str]] = None,
                             **kwargs) -> Figure:
        """Create a heatmap for correlation analysis."""
        fig = Figure(figsize=(10, 8))
        ax = fig.add_subplot(111)
        
        time_key = ChartFactory._find_time_variable(result.data)
        if variables is None:
            variables = [key for key in result.data.keys() if key != time_key]
        
        # Create correlation matrix
        data_matrix = np.array([result.data[var] for var in variables if var in result.data])
        correlation_matrix = np.corrcoef(data_matrix)
        
        # Create heatmap
        im = ax.imshow(correlation_matrix, cmap='coolwarm', aspect='auto', vmin=-1, vmax=1)
        
        # Set ticks and labels
        ax.set_xticks(range(len(variables)))
        ax.set_yticks(range(len(variables)))
        ax.set_xticklabels([var.replace('_', ' ').title() for var in variables])
        ax.set_yticklabels([var.replace('_', ' ').title() for var in variables])
        
        # Rotate x labels
        plt.setp(ax.get_xticklabels(), rotation=45, ha='right')
        
        # Add correlation values as text
        for i in range(len(variables)):
            for j in range(len(variables)):
                text = ax.text(j, i, f'{correlation_matrix[i, j]:.2f}',
                             ha='center', va='center', color='black')
        
        ax.set_title(f'{result.model_name} - Variable Correlations')
        fig.colorbar(im, ax=ax, label='Correlation Coefficient')
        
        fig.tight_layout()
        return fig
    
    @staticmethod
    def _find_time_variable(data: Dict[str, np.ndarray]) -> Optional[str]:
        """Find the time variable in simulation data."""
        time_candidates = ['time', 't', 'Time', 'T']
        for candidate in time_candidates:
            if candidate in data:
                return candidate
        return None
    
    @staticmethod
    def get_suggested_chart_type(result: SimulationResult) -> str:
        """Suggest the best chart type based on the simulation result."""
        model_name = result.model_name.lower()
        
        # Model-specific suggestions
        if 'phase' in model_name or 'lotka' in model_name or 'predator' in model_name:
            return ChartType.PHASE_PORTRAIT
        elif 'distribution' in model_name or 'histogram' in model_name:
            return ChartType.HISTOGRAM
        elif len(result.data) <= 3:  # Few variables
            return ChartType.LINE
        else:
            return ChartType.LINE  # Default to line chart