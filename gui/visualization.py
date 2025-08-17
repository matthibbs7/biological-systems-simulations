"""
Interactive chart generation and visualization system for biological simulation results.
"""
from typing import Dict, List, Any, Optional, Tuple, Union
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
import matplotlib.patches as patches
import pandas as pd
from datetime import datetime
import json
import csv
import io

from models.base import SimulationResult

# Import GUI components only when needed
try:
    import tkinter as tk
    from tkinter import ttk, messagebox, filedialog
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
    from matplotlib.widgets import CheckButtons
    GUI_AVAILABLE = True
except ImportError:
    GUI_AVAILABLE = False

try:
    from engine.result_processor import ProcessedResult
except ImportError:
    ProcessedResult = None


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


if GUI_AVAILABLE:
    class InteractiveChart:
        """
        Interactive chart widget with zoom, pan, and data inspection capabilities.
        """
        
        def __init__(self, parent: tk.Widget, result: SimulationResult):
            """
            Initialize interactive chart.
            
            Args:
                parent: Parent Tkinter widget
                result: SimulationResult to visualize
            """
            self.parent = parent
            self.result = result
            self.visible_variables = set(result.data.keys())
            
            # Create main frame
            self.frame = ttk.Frame(parent)
            
            # Create chart controls frame
            self.controls_frame = ttk.Frame(self.frame)
            self.controls_frame.pack(side=tk.TOP, fill=tk.X, padx=5, pady=5)
            
            # Chart type selection
            ttk.Label(self.controls_frame, text="Chart Type:").pack(side=tk.LEFT, padx=(0, 5))
            self.chart_type_var = tk.StringVar(value=ChartFactory.get_suggested_chart_type(result))
            chart_types = [ChartType.LINE, ChartType.SCATTER, ChartType.BAR, 
                        ChartType.HISTOGRAM, ChartType.PHASE_PORTRAIT, ChartType.HEATMAP]
            self.chart_type_combo = ttk.Combobox(self.controls_frame, textvariable=self.chart_type_var,
                                            values=chart_types, state="readonly", width=15)
            self.chart_type_combo.pack(side=tk.LEFT, padx=(0, 10))
            self.chart_type_combo.bind('<<ComboboxSelected>>', self._on_chart_type_changed)
            
            # Variable visibility controls
            self._create_variable_controls()
            
            # Create matplotlib figure and canvas
            self.figure = ChartFactory.create_chart(result, self.chart_type_var.get())
            self.canvas = FigureCanvasTkAgg(self.figure, self.frame)
            self.canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)
            
            # Create navigation toolbar
            self.toolbar = NavigationToolbar2Tk(self.canvas, self.frame)
            self.toolbar.update()
            
            # Add custom tools
            self._add_custom_tools()
            
            # Connect mouse events for data inspection
            self.canvas.mpl_connect('button_press_event', self._on_mouse_click)
            self.canvas.mpl_connect('motion_notify_event', self._on_mouse_move)
            
            # Status label for data inspection
            self.status_label = ttk.Label(self.frame, text="Ready")
            self.status_label.pack(side=tk.BOTTOM, fill=tk.X, padx=5, pady=2)
    
    def _create_variable_controls(self):
        """Create controls for toggling variable visibility."""
        # Variable visibility frame
        var_frame = ttk.LabelFrame(self.controls_frame, text="Variables")
        var_frame.pack(side=tk.RIGHT, padx=(10, 0))
        
        # Find time variable to exclude from controls
        time_key = ChartFactory._find_time_variable(self.result.data)
        
        self.var_checkboxes = {}
        row = 0
        col = 0
        max_cols = 4
        
        for var_name in self.result.data.keys():
            if var_name == time_key:
                continue
                
            var = tk.BooleanVar(value=True)
            checkbox = ttk.Checkbutton(var_frame, text=var_name.replace('_', ' ').title(),
                                     variable=var, command=self._on_variable_toggled)
            checkbox.grid(row=row, column=col, sticky=tk.W, padx=2, pady=1)
            
            self.var_checkboxes[var_name] = var
            
            col += 1
            if col >= max_cols:
                col = 0
                row += 1
    
    def _add_custom_tools(self):
        """Add custom tools to the toolbar."""
        # Add separator
        self.toolbar._Spacer()
        
        # Add data export button
        export_button = tk.Button(self.toolbar, text="Export", command=self._export_data)
        export_button.pack(side=tk.LEFT, padx=2)
        
        # Add reset view button
        reset_button = tk.Button(self.toolbar, text="Reset View", command=self._reset_view)
        reset_button.pack(side=tk.LEFT, padx=2)
    
    def _on_chart_type_changed(self, event=None):
        """Handle chart type change."""
        self._update_chart()
    
    def _on_variable_toggled(self):
        """Handle variable visibility toggle."""
        # Update visible variables set
        self.visible_variables = {
            var_name for var_name, var in self.var_checkboxes.items() 
            if var.get()
        }
        self._update_chart()
    
    def _update_chart(self):
        """Update the chart with current settings."""
        try:
            # Get visible variables (excluding time)
            time_key = ChartFactory._find_time_variable(self.result.data)
            visible_vars = [var for var in self.visible_variables if var != time_key]
            
            if not visible_vars:
                # Show message if no variables selected
                self.figure.clear()
                ax = self.figure.add_subplot(111)
                ax.text(0.5, 0.5, 'No variables selected for display',
                       ha='center', va='center', transform=ax.transAxes,
                       fontsize=14, color='gray')
                ax.set_xticks([])
                ax.set_yticks([])
            else:
                # Create new chart
                self.figure.clear()
                new_figure = ChartFactory.create_chart(
                    self.result, 
                    self.chart_type_var.get(),
                    visible_vars
                )
                
                # Copy the new figure's content to our figure
                for ax_new in new_figure.get_axes():
                    ax = self.figure.add_subplot(ax_new.get_subplotspec())
                    
                    # Copy all elements from new axis to our axis
                    for line in ax_new.get_lines():
                        ax.plot(line.get_xdata(), line.get_ydata(), 
                               color=line.get_color(), label=line.get_label(),
                               linewidth=line.get_linewidth(), linestyle=line.get_linestyle())
                    
                    for collection in ax_new.collections:
                        if hasattr(collection, 'get_offsets'):  # Scatter plot
                            offsets = collection.get_offsets()
                            if len(offsets) > 0:
                                ax.scatter(offsets[:, 0], offsets[:, 1], 
                                         c=collection.get_facecolors()[0], 
                                         alpha=collection.get_alpha() or 1.0,
                                         s=collection.get_sizes()[0] if len(collection.get_sizes()) > 0 else 20)
                    
                    # Copy patches (bars, etc.)
                    for patch in ax_new.patches:
                        ax.add_patch(patches.Rectangle(
                            (patch.get_x(), patch.get_y()),
                            patch.get_width(), patch.get_height(),
                            facecolor=patch.get_facecolor(),
                            edgecolor=patch.get_edgecolor()
                        ))
                    
                    # Copy labels and title
                    ax.set_xlabel(ax_new.get_xlabel())
                    ax.set_ylabel(ax_new.get_ylabel())
                    ax.set_title(ax_new.get_title())
                    
                    # Copy legend
                    if ax_new.get_legend():
                        ax.legend()
                    
                    # Copy grid
                    ax.grid(ax_new.get_gridlines() != [])
            
            self.figure.tight_layout()
            self.canvas.draw()
            
        except Exception as e:
            # Show error message
            self.figure.clear()
            ax = self.figure.add_subplot(111)
            ax.text(0.5, 0.5, f'Error creating chart:\n{str(e)}',
                   ha='center', va='center', transform=ax.transAxes,
                   fontsize=12, color='red')
            ax.set_xticks([])
            ax.set_yticks([])
            self.canvas.draw()
    
    def _on_mouse_click(self, event):
        """Handle mouse click for data inspection."""
        if event.inaxes and event.button == 1:  # Left click
            # Find nearest data point
            nearest_info = self._find_nearest_point(event.xdata, event.ydata)
            if nearest_info:
                self.status_label.config(text=nearest_info)
    
    def _on_mouse_move(self, event):
        """Handle mouse movement for coordinate display."""
        if event.inaxes:
            self.status_label.config(text=f"x: {event.xdata:.4f}, y: {event.ydata:.4f}")
        else:
            self.status_label.config(text="Ready")
    
    def _find_nearest_point(self, x: float, y: float) -> Optional[str]:
        """Find the nearest data point to the clicked coordinates."""
        try:
            time_key = ChartFactory._find_time_variable(self.result.data)
            if not time_key:
                return None
            
            time_data = self.result.data[time_key]
            
            # Find nearest time point
            time_idx = np.argmin(np.abs(time_data - x))
            
            # Get values at that time point
            info_parts = [f"Time: {time_data[time_idx]:.4f}"]
            for var_name in self.visible_variables:
                if var_name in self.result.data and var_name != time_key:
                    value = self.result.data[var_name][time_idx]
                    info_parts.append(f"{var_name}: {value:.4f}")
            
            return " | ".join(info_parts)
            
        except Exception:
            return None
    
    def _export_data(self):
        """Export chart data to file."""
        try:
            filename = filedialog.asksaveasfilename(
                title="Export Chart Data",
                defaultextension=".png",
                filetypes=[
                    ("PNG Image", "*.png"),
                    ("SVG Image", "*.svg"),
                    ("PDF Document", "*.pdf"),
                    ("CSV Data", "*.csv")
                ]
            )
            
            if filename:
                if filename.lower().endswith('.csv'):
                    # Export data as CSV
                    df = pd.DataFrame(self.result.data)
                    df.to_csv(filename, index=False)
                else:
                    # Export chart as image
                    self.figure.savefig(filename, dpi=300, bbox_inches='tight')
                
                messagebox.showinfo("Export Complete", f"Chart exported to {filename}")
                
        except Exception as e:
            messagebox.showerror("Export Error", f"Failed to export chart: {str(e)}")
    
    def _reset_view(self):
        """Reset chart view to original."""
        for ax in self.figure.get_axes():
            ax.relim()
            ax.autoscale()
        self.canvas.draw()
    
    def get_widget(self) -> ttk.Frame:
        """Get the main widget frame."""
        return self.frame


class MultiSeriesChart:
    """
    Chart widget for displaying multiple simulation results with toggle visibility.
    """
    
    def __init__(self, parent: tk.Widget, results: List[SimulationResult]):
        """
        Initialize multi-series chart.
        
        Args:
            parent: Parent Tkinter widget
            results: List of SimulationResult objects to display
        """
        self.parent = parent
        self.results = results
        self.visible_results = set(range(len(results)))
        
        # Create main frame
        self.frame = ttk.Frame(parent)
        
        # Create controls frame
        self.controls_frame = ttk.Frame(self.frame)
        self.controls_frame.pack(side=tk.TOP, fill=tk.X, padx=5, pady=5)
        
        # Chart type selection
        ttk.Label(self.controls_frame, text="Chart Type:").pack(side=tk.LEFT, padx=(0, 5))
        self.chart_type_var = tk.StringVar(value=ChartType.LINE)
        chart_types = [ChartType.LINE, ChartType.SCATTER, ChartType.BAR]
        self.chart_type_combo = ttk.Combobox(self.controls_frame, textvariable=self.chart_type_var,
                                           values=chart_types, state="readonly", width=15)
        self.chart_type_combo.pack(side=tk.LEFT, padx=(0, 10))
        self.chart_type_combo.bind('<<ComboboxSelected>>', self._on_chart_type_changed)
        
        # Result visibility controls
        self._create_result_controls()
        
        # Create matplotlib figure and canvas
        self.figure = Figure(figsize=(12, 8))
        self._update_chart()
        
        self.canvas = FigureCanvasTkAgg(self.figure, self.frame)
        self.canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        
        # Create navigation toolbar
        self.toolbar = NavigationToolbar2Tk(self.canvas, self.frame)
        self.toolbar.update()
    
    def _create_result_controls(self):
        """Create controls for toggling result visibility."""
        results_frame = ttk.LabelFrame(self.controls_frame, text="Results")
        results_frame.pack(side=tk.RIGHT, padx=(10, 0))
        
        self.result_checkboxes = {}
        
        for i, result in enumerate(self.results):
            var = tk.BooleanVar(value=True)
            label = f"{result.model_name} ({result.timestamp.strftime('%H:%M:%S')})"
            checkbox = ttk.Checkbutton(results_frame, text=label,
                                     variable=var, command=self._on_result_toggled)
            checkbox.pack(anchor=tk.W, padx=2, pady=1)
            
            self.result_checkboxes[i] = var
    
    def _on_chart_type_changed(self, event=None):
        """Handle chart type change."""
        self._update_chart()
    
    def _on_result_toggled(self):
        """Handle result visibility toggle."""
        self.visible_results = {
            i for i, var in self.result_checkboxes.items() 
            if var.get()
        }
        self._update_chart()
    
    def _update_chart(self):
        """Update the chart with current settings."""
        try:
            self.figure.clear()
            ax = self.figure.add_subplot(111)
            
            if not self.visible_results:
                ax.text(0.5, 0.5, 'No results selected for display',
                       ha='center', va='center', transform=ax.transAxes,
                       fontsize=14, color='gray')
                ax.set_xticks([])
                ax.set_yticks([])
            else:
                colors = plt.cm.tab10(np.linspace(0, 1, len(self.visible_results)))
                
                for i, result_idx in enumerate(self.visible_results):
                    result = self.results[result_idx]
                    color = colors[i]
                    
                    # Find time and first data variable
                    time_key = ChartFactory._find_time_variable(result.data)
                    if not time_key:
                        continue
                    
                    time_data = result.data[time_key]
                    data_vars = [key for key in result.data.keys() if key != time_key]
                    
                    if self.chart_type_var.get() == ChartType.LINE:
                        # Plot first variable for each result
                        if data_vars:
                            var = data_vars[0]
                            label = f"{result.model_name} - {var}"
                            ax.plot(time_data, result.data[var], 
                                   label=label, color=color, linewidth=2)
                    
                    elif self.chart_type_var.get() == ChartType.SCATTER:
                        # Scatter plot of first two variables
                        if len(data_vars) >= 2:
                            x_var, y_var = data_vars[0], data_vars[1]
                            label = f"{result.model_name}"
                            ax.scatter(result.data[x_var], result.data[y_var],
                                     label=label, color=color, alpha=0.6)
                
                ax.legend()
                ax.grid(True, alpha=0.3)
                
                # Set labels based on chart type
                if self.chart_type_var.get() == ChartType.LINE:
                    ax.set_xlabel('Time')
                    ax.set_ylabel('Value')
                    ax.set_title('Multi-Series Comparison - Time Series')
                elif self.chart_type_var.get() == ChartType.SCATTER:
                    if self.visible_results:
                        first_result = self.results[list(self.visible_results)[0]]
                        time_key = ChartFactory._find_time_variable(first_result.data)
                        data_vars = [key for key in first_result.data.keys() if key != time_key]
                        if len(data_vars) >= 2:
                            ax.set_xlabel(data_vars[0].replace('_', ' ').title())
                            ax.set_ylabel(data_vars[1].replace('_', ' ').title())
                    ax.set_title('Multi-Series Comparison - Scatter Plot')
            
            self.figure.tight_layout()
            self.canvas.draw()
            
        except Exception as e:
            self.figure.clear()
            ax = self.figure.add_subplot(111)
            ax.text(0.5, 0.5, f'Error creating chart:\n{str(e)}',
                   ha='center', va='center', transform=ax.transAxes,
                   fontsize=12, color='red')
            ax.set_xticks([])
            ax.set_yticks([])
            self.canvas.draw()
    
    def get_widget(self) -> ttk.Frame:
        """Get the main widget frame."""
        return self.frame