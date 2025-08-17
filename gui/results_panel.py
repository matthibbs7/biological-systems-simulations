"""
Results display and visualization interface for biological simulation results.
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from typing import Dict, List, Any, Optional, Callable
import numpy as np
from datetime import datetime
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure

from models.base import SimulationResult
from gui.chart_factory import ChartFactory, ChartType
from gui.data_export import DataExporter, ExportFormat, ComparisonExporter
from engine.result_processor import ResultProcessor, ProcessedResult


class ResultNavigationPanel(ttk.Frame):
    """Panel for navigating and selecting simulation results."""
    
    def __init__(self, parent, on_result_selected: Callable[[int], None]):
        super().__init__(parent)
        self.on_result_selected = on_result_selected
        self.results: List[SimulationResult] = []
        self.selected_index = -1
        
        self._setup_ui()
    
    def _setup_ui(self):
        """Set up the navigation UI."""
        # Title
        title_label = ttk.Label(self, text="Simulation Results", 
                               font=("Arial", 12, "bold"))
        title_label.pack(pady=(0, 5))
        
        # Results listbox with scrollbar
        list_frame = ttk.Frame(self)
        list_frame.pack(fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.results_listbox = tk.Listbox(list_frame, yscrollcommand=scrollbar.set,
                                         font=("Arial", 9), height=8)
        self.results_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.results_listbox.yview)
        
        # Bind selection event
        self.results_listbox.bind('<<ListboxSelect>>', self._on_selection_changed)
        
        # Control buttons
        button_frame = ttk.Frame(self)
        button_frame.pack(fill=tk.X, pady=(5, 0))
        
        self.view_button = ttk.Button(button_frame, text="View", 
                                     command=self._view_selected, state='disabled')
        self.view_button.pack(side=tk.LEFT, padx=(0, 5))
        
        self.compare_button = ttk.Button(button_frame, text="Compare", 
                                        command=self._compare_selected, state='disabled')
        self.compare_button.pack(side=tk.LEFT, padx=(0, 5))
        
        self.delete_button = ttk.Button(button_frame, text="Delete", 
                                       command=self._delete_selected, state='disabled')
        self.delete_button.pack(side=tk.RIGHT)
        
        # Result info frame
        info_frame = ttk.LabelFrame(self, text="Result Information", padding=5)
        info_frame.pack(fill=tk.X, pady=(5, 0))
        
        self.info_text = tk.Text(info_frame, height=4, wrap=tk.WORD, 
                                font=("Arial", 8), state=tk.DISABLED)
        self.info_text.pack(fill=tk.X)
    
    def add_result(self, result: SimulationResult):
        """Add a new simulation result."""
        self.results.append(result)
        
        # Create display text
        timestamp_str = result.timestamp.strftime("%H:%M:%S")
        status = "✓" if result.success else "✗"
        display_text = f"{status} {result.model_name} ({timestamp_str})"
        
        self.results_listbox.insert(tk.END, display_text)
        
        # Auto-select the new result
        self.results_listbox.selection_clear(0, tk.END)
        self.results_listbox.selection_set(len(self.results) - 1)
        self.results_listbox.see(len(self.results) - 1)
        self._on_selection_changed()
    
    def clear_results(self):
        """Clear all results."""
        self.results.clear()
        self.results_listbox.delete(0, tk.END)
        self.selected_index = -1
        self._update_buttons()
        self._update_info_display()
    
    def get_selected_results(self) -> List[int]:
        """Get indices of selected results."""
        return list(self.results_listbox.curselection())
    
    def get_all_results(self) -> List[SimulationResult]:
        """Get all stored results."""
        return self.results.copy()
    
    def _on_selection_changed(self, event=None):
        """Handle selection change in the listbox."""
        selection = self.results_listbox.curselection()
        if selection:
            self.selected_index = selection[0]
            self._update_info_display()
        else:
            self.selected_index = -1
        
        self._update_buttons()
    
    def _update_buttons(self):
        """Update button states based on selection."""
        has_selection = self.selected_index >= 0
        has_multiple = len(self.get_selected_results()) > 1
        
        self.view_button.config(state='normal' if has_selection else 'disabled')
        self.compare_button.config(state='normal' if has_multiple else 'disabled')
        self.delete_button.config(state='normal' if has_selection else 'disabled')
    
    def _update_info_display(self):
        """Update the result information display."""
        self.info_text.config(state=tk.NORMAL)
        self.info_text.delete(1.0, tk.END)
        
        if self.selected_index >= 0 and self.selected_index < len(self.results):
            result = self.results[self.selected_index]
            
            info_lines = [
                f"Model: {result.model_name}",
                f"Time: {result.timestamp.strftime('%Y-%m-%d %H:%M:%S')}",
                f"Duration: {result.execution_time:.2f}s",
                f"Status: {'Success' if result.success else 'Failed'}",
                f"Variables: {', '.join(result.data.keys())}",
                f"Data points: {len(next(iter(result.data.values()))) if result.data else 0}"
            ]
            
            if not result.success and result.error_message:
                info_lines.append(f"Error: {result.error_message}")
            
            self.info_text.insert(tk.END, "\n".join(info_lines))
        
        self.info_text.config(state=tk.DISABLED)
    
    def _view_selected(self):
        """View the selected result."""
        if self.selected_index >= 0:
            self.on_result_selected(self.selected_index)
    
    def _compare_selected(self):
        """Compare selected results."""
        selected_indices = self.get_selected_results()
        if len(selected_indices) > 1:
            # Trigger comparison view with multiple results
            self.on_result_selected(-1)  # Special signal for comparison mode
    
    def _delete_selected(self):
        """Delete the selected result."""
        if self.selected_index >= 0:
            result = self.results[self.selected_index]
            if messagebox.askyesno("Delete Result", 
                                 f"Delete result for {result.model_name}?"):
                # Remove from list and listbox
                del self.results[self.selected_index]
                self.results_listbox.delete(self.selected_index)
                
                # Update selection
                if self.results:
                    new_index = min(self.selected_index, len(self.results) - 1)
                    self.results_listbox.selection_set(new_index)
                    self.selected_index = new_index
                else:
                    self.selected_index = -1
                
                self._update_buttons()
                self._update_info_display()


class ChartDisplayPanel(ttk.Frame):
    """Panel for displaying interactive charts."""
    
    def __init__(self, parent):
        super().__init__(parent)
        self.current_result: Optional[SimulationResult] = None
        self.current_figure: Optional[Figure] = None
        self.canvas: Optional[FigureCanvasTkAgg] = None
        self.toolbar: Optional[NavigationToolbar2Tk] = None
        
        self._setup_ui()
    
    def _setup_ui(self):
        """Set up the chart display UI."""
        # Chart controls frame
        controls_frame = ttk.Frame(self)
        controls_frame.pack(side=tk.TOP, fill=tk.X, padx=5, pady=5)
        
        # Chart type selection
        ttk.Label(controls_frame, text="Chart Type:").pack(side=tk.LEFT, padx=(0, 5))
        self.chart_type_var = tk.StringVar(value=ChartType.LINE)
        chart_types = [ChartType.LINE, ChartType.SCATTER, ChartType.BAR, 
                      ChartType.HISTOGRAM, ChartType.PHASE_PORTRAIT, ChartType.HEATMAP]
        self.chart_type_combo = ttk.Combobox(controls_frame, textvariable=self.chart_type_var,
                                           values=chart_types, state="readonly", width=15)
        self.chart_type_combo.pack(side=tk.LEFT, padx=(0, 10))
        self.chart_type_combo.bind('<<ComboboxSelected>>', self._on_chart_type_changed)
        
        # Variable selection frame
        self.var_frame = ttk.LabelFrame(controls_frame, text="Variables")
        self.var_frame.pack(side=tk.LEFT, padx=(10, 0))
        
        # Export button
        self.export_button = ttk.Button(controls_frame, text="Export Chart", 
                                       command=self._export_chart, state='disabled')
        self.export_button.pack(side=tk.RIGHT)
        
        # Chart display area
        self.chart_frame = ttk.Frame(self)
        self.chart_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Placeholder message
        self.placeholder_label = ttk.Label(self.chart_frame, 
                                          text="Select a simulation result to view charts",
                                          font=("Arial", 12), foreground="gray")
        self.placeholder_label.pack(expand=True)
        
        # Variable checkboxes (will be populated dynamically)
        self.var_checkboxes: Dict[str, tk.BooleanVar] = {}
    
    def display_result(self, result: SimulationResult):
        """Display charts for a simulation result."""
        self.current_result = result
        self.placeholder_label.pack_forget()
        
        # Clear existing variable controls
        for widget in self.var_frame.winfo_children():
            widget.destroy()
        self.var_checkboxes.clear()
        
        # Create variable checkboxes
        self._create_variable_controls()
        
        # Set suggested chart type
        suggested_type = ChartFactory.get_suggested_chart_type(result)
        self.chart_type_var.set(suggested_type)
        
        # Create and display chart
        self._update_chart()
        
        # Enable export button
        self.export_button.config(state='normal')
    
    def clear_display(self):
        """Clear the chart display."""
        self.current_result = None
        
        # Clear all widgets in chart frame except placeholder
        for widget in self.chart_frame.winfo_children():
            if widget != self.placeholder_label:
                widget.destroy()
        
        self.canvas = None
        self.toolbar = None
        
        # Clear variable controls
        for widget in self.var_frame.winfo_children():
            widget.destroy()
        self.var_checkboxes.clear()
        
        # Show placeholder
        self.placeholder_label.pack(expand=True)
        
        # Disable export button
        self.export_button.config(state='disabled')
    
    def _create_variable_controls(self):
        """Create controls for toggling variable visibility."""
        if not self.current_result:
            return
        
        # Find time variable to exclude from controls
        time_key = self._find_time_variable()
        
        row = 0
        col = 0
        max_cols = 3
        
        for var_name in self.current_result.data.keys():
            if var_name == time_key:
                continue
            
            var = tk.BooleanVar(value=True)
            checkbox = ttk.Checkbutton(self.var_frame, text=var_name.replace('_', ' ').title(),
                                     variable=var, command=self._on_variable_toggled)
            checkbox.grid(row=row, column=col, sticky=tk.W, padx=2, pady=1)
            
            self.var_checkboxes[var_name] = var
            
            col += 1
            if col >= max_cols:
                col = 0
                row += 1
    
    def _find_time_variable(self) -> Optional[str]:
        """Find the time variable in the current result."""
        if not self.current_result:
            return None
        
        time_candidates = ['time', 't', 'Time', 'T']
        for candidate in time_candidates:
            if candidate in self.current_result.data:
                return candidate
        return None
    
    def _on_chart_type_changed(self, event=None):
        """Handle chart type change."""
        self._update_chart()
    
    def _on_variable_toggled(self):
        """Handle variable visibility toggle."""
        self._update_chart()
    
    def _update_chart(self):
        """Update the chart with current settings."""
        if not self.current_result:
            return
        
        try:
            # Get visible variables
            time_key = self._find_time_variable()
            visible_vars = [var for var, checkbox in self.var_checkboxes.items() 
                           if checkbox.get() and var != time_key]
            
            if not visible_vars:
                # Show message if no variables selected
                self._show_message("No variables selected for display")
                return
            
            # Create new chart
            self.current_figure = ChartFactory.create_chart(
                self.current_result,
                self.chart_type_var.get(),
                visible_vars
            )
            
            # Clear existing chart
            if self.canvas:
                self.canvas.get_tk_widget().destroy()
            if self.toolbar:
                self.toolbar.destroy()
            
            # Create new canvas and toolbar
            self.canvas = FigureCanvasTkAgg(self.current_figure, self.chart_frame)
            self.canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)
            
            self.toolbar = NavigationToolbar2Tk(self.canvas, self.chart_frame)
            self.toolbar.update()
            
            # Connect mouse events for data inspection
            self.canvas.mpl_connect('button_press_event', self._on_mouse_click)
            
        except Exception as e:
            self._show_message(f"Error creating chart: {str(e)}")
    
    def _show_message(self, message: str):
        """Show a message in the chart area."""
        # Clear existing widgets in chart frame
        for widget in self.chart_frame.winfo_children():
            if widget != self.placeholder_label:
                widget.destroy()
        
        self.canvas = None
        self.toolbar = None
        
        message_label = ttk.Label(self.chart_frame, text=message,
                                 font=("Arial", 12), foreground="gray")
        message_label.pack(expand=True)
    
    def _on_mouse_click(self, event):
        """Handle mouse click for data inspection."""
        if event.inaxes and event.button == 1:  # Left click
            # Find nearest data point and show tooltip
            nearest_info = self._find_nearest_point(event.xdata, event.ydata)
            if nearest_info:
                # Could implement tooltip here
                pass
    
    def _find_nearest_point(self, x: float, y: float) -> Optional[str]:
        """Find the nearest data point to the clicked coordinates."""
        if not self.current_result:
            return None
        
        try:
            time_key = self._find_time_variable()
            if not time_key:
                return None
            
            time_data = self.current_result.data[time_key]
            time_idx = np.argmin(np.abs(time_data - x))
            
            # Get values at that time point
            info_parts = [f"Time: {time_data[time_idx]:.4f}"]
            for var_name, checkbox in self.var_checkboxes.items():
                if checkbox.get() and var_name in self.current_result.data:
                    value = self.current_result.data[var_name][time_idx]
                    info_parts.append(f"{var_name}: {value:.4f}")
            
            return " | ".join(info_parts)
            
        except Exception:
            return None
    
    def _export_chart(self):
        """Export the current chart."""
        if not self.current_figure:
            messagebox.showwarning("No Chart", "No chart to export")
            return
        
        # File dialog for export
        filetypes = [
            ("PNG Image", "*.png"),
            ("SVG Image", "*.svg"),
            ("PDF Document", "*.pdf")
        ]
        
        filename = filedialog.asksaveasfilename(
            title="Export Chart",
            defaultextension=".png",
            filetypes=filetypes
        )
        
        if filename:
            try:
                exporter = DataExporter()
                format_type = filename.split('.')[-1].lower()
                
                if exporter.export_chart(self.current_figure, filename, format_type):
                    messagebox.showinfo("Export Complete", f"Chart exported to {filename}")
                else:
                    messagebox.showerror("Export Error", "Failed to export chart")
            
            except Exception as e:
                messagebox.showerror("Export Error", f"Failed to export chart: {str(e)}")


class DataTablePanel(ttk.Frame):
    """Panel for displaying simulation data in tabular format."""
    
    def __init__(self, parent):
        super().__init__(parent)
        self.current_result: Optional[SimulationResult] = None
        
        self._setup_ui()
    
    def _setup_ui(self):
        """Set up the data table UI."""
        # Controls frame
        controls_frame = ttk.Frame(self)
        controls_frame.pack(side=tk.TOP, fill=tk.X, padx=5, pady=5)
        
        # Export button
        self.export_button = ttk.Button(controls_frame, text="Export Data", 
                                       command=self._export_data, state='disabled')
        self.export_button.pack(side=tk.RIGHT)
        
        # Statistics button
        self.stats_button = ttk.Button(controls_frame, text="Show Statistics", 
                                      command=self._show_statistics, state='disabled')
        self.stats_button.pack(side=tk.RIGHT, padx=(0, 5))
        
        # Table frame with scrollbars
        table_frame = ttk.Frame(self)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Create treeview for data display
        self.tree = ttk.Treeview(table_frame)
        
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        h_scrollbar = ttk.Scrollbar(table_frame, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Pack scrollbars and treeview
        v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Placeholder message
        self.placeholder_label = ttk.Label(table_frame, 
                                          text="Select a simulation result to view data",
                                          font=("Arial", 12), foreground="gray")
        self.placeholder_label.pack(expand=True)
    
    def display_result(self, result: SimulationResult):
        """Display data for a simulation result."""
        self.current_result = result
        self.placeholder_label.pack_forget()
        
        # Clear existing data
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Set up columns
        variables = list(result.data.keys())
        self.tree["columns"] = variables
        self.tree["show"] = "headings"
        
        # Configure column headings and widths
        for var in variables:
            self.tree.heading(var, text=var.replace('_', ' ').title())
            self.tree.column(var, width=100, minwidth=80)
        
        # Insert data rows (limit to first 1000 rows for performance)
        data_length = len(next(iter(result.data.values()))) if result.data else 0
        max_rows = min(1000, data_length)
        
        for i in range(max_rows):
            row_data = []
            for var in variables:
                if i < len(result.data[var]):
                    value = result.data[var][i]
                    # Format numbers for display
                    if isinstance(value, (int, float)):
                        row_data.append(f"{value:.6g}")
                    else:
                        row_data.append(str(value))
                else:
                    row_data.append("")
            
            self.tree.insert("", tk.END, values=row_data)
        
        # Show truncation message if needed
        if data_length > max_rows:
            truncation_msg = f"Showing first {max_rows} of {data_length} rows"
            self.tree.insert("", tk.END, values=[truncation_msg] + [""] * (len(variables) - 1))
        
        # Enable buttons
        self.export_button.config(state='normal')
        self.stats_button.config(state='normal')
    
    def clear_display(self):
        """Clear the data table display."""
        self.current_result = None
        
        # Clear tree
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Show placeholder
        self.placeholder_label.pack(expand=True)
        
        # Disable buttons
        self.export_button.config(state='disabled')
        self.stats_button.config(state='disabled')
    
    def _export_data(self):
        """Export the current data."""
        if not self.current_result:
            messagebox.showwarning("No Data", "No data to export")
            return
        
        # File dialog for export
        filetypes = [
            ("CSV files", "*.csv"),
            ("Excel files", "*.xlsx"),
            ("JSON files", "*.json")
        ]
        
        filename = filedialog.asksaveasfilename(
            title="Export Data",
            defaultextension=".csv",
            filetypes=filetypes
        )
        
        if filename:
            try:
                exporter = DataExporter()
                format_type = filename.split('.')[-1].lower()
                if format_type == "xlsx":
                    format_type = ExportFormat.EXCEL
                
                if exporter.export_simulation_data(self.current_result, filename, format_type):
                    messagebox.showinfo("Export Complete", f"Data exported to {filename}")
                else:
                    messagebox.showerror("Export Error", "Failed to export data")
            
            except Exception as e:
                messagebox.showerror("Export Error", f"Failed to export data: {str(e)}")
    
    def _show_statistics(self):
        """Show statistics for the current data."""
        if not self.current_result:
            return
        
        # Create statistics window
        stats_window = tk.Toplevel(self)
        stats_window.title(f"Statistics - {self.current_result.model_name}")
        stats_window.geometry("600x400")
        
        # Create text widget with scrollbar
        text_frame = ttk.Frame(stats_window)
        text_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        scrollbar = ttk.Scrollbar(text_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        stats_text = tk.Text(text_frame, yscrollcommand=scrollbar.set, 
                            font=("Courier", 10), wrap=tk.WORD)
        stats_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=stats_text.yview)
        
        # Calculate and display statistics
        processor = ResultProcessor()
        processed_result = processor.process_result(self.current_result)
        
        stats_text.insert(tk.END, f"Statistics for {self.current_result.model_name}\n")
        stats_text.insert(tk.END, "=" * 50 + "\n\n")
        
        for var_name, stats in processed_result.statistics.items():
            if stats.get('computed', False):
                stats_text.insert(tk.END, f"{var_name.replace('_', ' ').title()}:\n")
                stats_text.insert(tk.END, f"  Count: {stats['count']}\n")
                stats_text.insert(tk.END, f"  Mean: {stats['mean']:.6g}\n")
                stats_text.insert(tk.END, f"  Std Dev: {stats['std']:.6g}\n")
                stats_text.insert(tk.END, f"  Min: {stats['min']:.6g}\n")
                stats_text.insert(tk.END, f"  Max: {stats['max']:.6g}\n")
                stats_text.insert(tk.END, f"  Median: {stats['median']:.6g}\n")
                stats_text.insert(tk.END, f"  Range: {stats['range']:.6g}\n")
                stats_text.insert(tk.END, "\n")
        
        # Add derived metrics if available
        if processed_result.derived_metrics:
            stats_text.insert(tk.END, "Derived Metrics:\n")
            stats_text.insert(tk.END, "-" * 20 + "\n")
            for metric, value in processed_result.derived_metrics.items():
                stats_text.insert(tk.END, f"{metric.replace('_', ' ').title()}: {value}\n")
        
        stats_text.config(state=tk.DISABLED)


class ResultsPanel(ttk.Frame):
    """
    Main results display panel with tabbed interface for charts and data.
    Integrates chart embedding with Matplotlib backend and result navigation.
    """
    
    def __init__(self, parent, on_result_update: Optional[Callable] = None):
        super().__init__(parent)
        self.on_result_update = on_result_update
        self.results: List[SimulationResult] = []
        
        self._setup_ui()
    
    def _setup_ui(self):
        """Set up the main results panel UI."""
        # Create horizontal paned window
        self.paned_window = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        self.paned_window.pack(fill=tk.BOTH, expand=True)
        
        # Left panel - Result navigation
        nav_frame = ttk.Frame(self.paned_window, width=300)
        self.navigation_panel = ResultNavigationPanel(nav_frame, self._on_result_selected)
        self.navigation_panel.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.paned_window.add(nav_frame, weight=1)
        
        # Right panel - Tabbed display
        display_frame = ttk.Frame(self.paned_window)
        self.paned_window.add(display_frame, weight=3)
        
        # Create notebook for tabs
        self.notebook = ttk.Notebook(display_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Charts tab
        charts_frame = ttk.Frame(self.notebook)
        self.chart_panel = ChartDisplayPanel(charts_frame)
        self.chart_panel.pack(fill=tk.BOTH, expand=True)
        self.notebook.add(charts_frame, text="Charts")
        
        # Data tab
        data_frame = ttk.Frame(self.notebook)
        self.data_panel = DataTablePanel(data_frame)
        self.data_panel.pack(fill=tk.BOTH, expand=True)
        self.notebook.add(data_frame, text="Data")
        
        # Comparison tab (initially disabled)
        comparison_frame = ttk.Frame(self.notebook)
        self.comparison_panel = self._create_comparison_panel(comparison_frame)
        self.notebook.add(comparison_frame, text="Comparison", state='disabled')
        
        # Bind tab change event
        self.notebook.bind('<<NotebookTabChanged>>', self._on_tab_changed)
    
    def _create_comparison_panel(self, parent) -> ttk.Frame:
        """Create the comparison panel."""
        panel = ttk.Frame(parent)
        
        # Placeholder for comparison functionality
        placeholder = ttk.Label(panel, text="Comparison functionality will be implemented here",
                               font=("Arial", 12), foreground="gray")
        placeholder.pack(expand=True)
        
        return panel
    
    def add_result(self, result: SimulationResult):
        """Add a new simulation result."""
        self.results.append(result)
        self.navigation_panel.add_result(result)
        
        # Enable comparison tab if we have multiple results
        if len(self.results) > 1:
            self.notebook.tab(2, state='normal')
        
        # Notify parent of update
        if self.on_result_update:
            self.on_result_update()
    
    def clear_results(self):
        """Clear all results."""
        self.results.clear()
        self.navigation_panel.clear_results()
        self.chart_panel.clear_display()
        self.data_panel.clear_display()
        
        # Disable comparison tab
        self.notebook.tab(2, state='disabled')
        
        # Notify parent of update
        if self.on_result_update:
            self.on_result_update()
    
    def get_results(self) -> List[SimulationResult]:
        """Get all stored results."""
        return self.results.copy()
    
    def export_all_results(self):
        """Export all results to files."""
        if not self.results:
            messagebox.showwarning("No Results", "No results to export")
            return
        
        # Directory selection dialog
        output_dir = filedialog.askdirectory(title="Select Export Directory")
        if not output_dir:
            return
        
        try:
            exporter = DataExporter()
            exported_files = exporter.batch_export_data(self.results, output_dir)
            
            if exported_files:
                # Create summary
                summary_file = exporter.create_export_summary(self.results, output_dir)
                
                messagebox.showinfo("Export Complete", 
                                  f"Exported {len(exported_files)} results to {output_dir}\n"
                                  f"Summary: {summary_file}")
            else:
                messagebox.showerror("Export Error", "No files were exported successfully")
        
        except Exception as e:
            messagebox.showerror("Export Error", f"Failed to export results: {str(e)}")
    
    def _on_result_selected(self, index: int):
        """Handle result selection from navigation panel."""
        if index == -1:
            # Special case for comparison mode
            self.notebook.select(2)  # Switch to comparison tab
            return
        
        if 0 <= index < len(self.results):
            result = self.results[index]
            
            # Update displays
            self.chart_panel.display_result(result)
            self.data_panel.display_result(result)
            
            # Switch to charts tab
            self.notebook.select(0)
    
    def _on_tab_changed(self, event):
        """Handle tab change events."""
        selected_tab = self.notebook.select()
        tab_text = self.notebook.tab(selected_tab, "text")
        
        # Could implement tab-specific logic here
        pass
    
    def get_widget(self) -> ttk.Frame:
        """Get the main widget frame."""
        return self