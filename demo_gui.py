#!/usr/bin/env python3
"""
GUI Demo for the visualization system.
This shows the interactive chart widgets in action.
"""
import sys
import os
import numpy as np
from datetime import datetime

# Add the project root to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import tkinter as tk
    from tkinter import ttk, messagebox
    GUI_AVAILABLE = True
except ImportError:
    GUI_AVAILABLE = False
    print("❌ Tkinter not available. GUI demo cannot run.")
    sys.exit(1)

from models.base import SimulationResult
from gui.chart_factory import ChartFactory, ChartType

# Import GUI components if available
if GUI_AVAILABLE:
    try:
        # We need to recreate the InteractiveChart class since the original has import issues
        from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
        from matplotlib.figure import Figure
        import matplotlib.pyplot as plt
        
        class SimpleInteractiveChart:
            """Simplified interactive chart for demo purposes."""
            
            def __init__(self, parent, result):
                self.parent = parent
                self.result = result
                
                # Create main frame
                self.frame = ttk.Frame(parent)
                
                # Create controls
                controls_frame = ttk.Frame(self.frame)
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
                
                # Export button
                export_btn = ttk.Button(controls_frame, text="Export Chart", command=self._export_chart)
                export_btn.pack(side=tk.RIGHT, padx=(10, 0))
                
                # Create matplotlib figure and canvas
                self.figure = ChartFactory.create_chart(result, self.chart_type_var.get())
                self.canvas = FigureCanvasTkAgg(self.figure, self.frame)
                self.canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)
                
                # Create navigation toolbar
                self.toolbar = NavigationToolbar2Tk(self.canvas, self.frame)
                self.toolbar.update()
                
                # Status label
                self.status_label = ttk.Label(self.frame, text=f"Model: {result.model_name} | Variables: {len(result.data)}")
                self.status_label.pack(side=tk.BOTTOM, fill=tk.X, padx=5, pady=2)
            
            def _on_chart_type_changed(self, event=None):
                """Handle chart type change."""
                try:
                    # Clear current figure
                    self.figure.clear()
                    
                    # Create new chart
                    new_figure = ChartFactory.create_chart(self.result, self.chart_type_var.get())
                    
                    # Copy new figure content to our figure
                    for ax_new in new_figure.get_axes():
                        ax = self.figure.add_subplot(ax_new.get_subplotspec())
                        
                        # Copy lines
                        for line in ax_new.get_lines():
                            ax.plot(line.get_xdata(), line.get_ydata(), 
                                   color=line.get_color(), label=line.get_label(),
                                   linewidth=line.get_linewidth())
                        
                        # Copy scatter plots
                        for collection in ax_new.collections:
                            if hasattr(collection, 'get_offsets'):
                                offsets = collection.get_offsets()
                                if len(offsets) > 0:
                                    ax.scatter(offsets[:, 0], offsets[:, 1], 
                                             c=collection.get_facecolors()[0] if len(collection.get_facecolors()) > 0 else 'blue',
                                             alpha=collection.get_alpha() or 1.0)
                        
                        # Copy bars
                        for patch in ax_new.patches:
                            from matplotlib.patches import Rectangle
                            ax.add_patch(Rectangle(
                                (patch.get_x(), patch.get_y()),
                                patch.get_width(), patch.get_height(),
                                facecolor=patch.get_facecolor(),
                                edgecolor=patch.get_edgecolor()
                            ))
                        
                        # Copy images (for heatmaps)
                        for image in ax_new.images:
                            ax.imshow(image.get_array(), 
                                     extent=image.get_extent(),
                                     cmap=image.get_cmap(),
                                     aspect=image.get_aspect())
                        
                        # Copy labels and title
                        ax.set_xlabel(ax_new.get_xlabel())
                        ax.set_ylabel(ax_new.get_ylabel())
                        ax.set_title(ax_new.get_title())
                        
                        # Copy legend
                        if ax_new.get_legend():
                            ax.legend()
                        
                        # Copy grid
                        if ax_new.get_gridlines():
                            ax.grid(True)
                    
                    self.figure.tight_layout()
                    self.canvas.draw()
                    
                except Exception as e:
                    messagebox.showerror("Chart Error", f"Error creating chart: {str(e)}")
            
            def _export_chart(self):
                """Export the current chart."""
                from tkinter import filedialog
                from gui.data_export import DataExporter, ExportFormat
                
                filename = filedialog.asksaveasfilename(
                    title="Export Chart",
                    defaultextension=".png",
                    filetypes=[
                        ("PNG Image", "*.png"),
                        ("SVG Image", "*.svg"),
                        ("PDF Document", "*.pdf")
                    ]
                )
                
                if filename:
                    try:
                        exporter = DataExporter()
                        if filename.lower().endswith('.png'):
                            fmt = ExportFormat.PNG
                        elif filename.lower().endswith('.svg'):
                            fmt = ExportFormat.SVG
                        elif filename.lower().endswith('.pdf'):
                            fmt = ExportFormat.PDF
                        else:
                            fmt = ExportFormat.PNG
                        
                        success = exporter.export_chart(self.figure, filename, fmt)
                        
                        if success:
                            messagebox.showinfo("Export Success", f"Chart exported to {filename}")
                        else:
                            messagebox.showerror("Export Error", "Failed to export chart")
                            
                    except Exception as e:
                        messagebox.showerror("Export Error", f"Error exporting chart: {str(e)}")
            
            def get_widget(self):
                """Get the main widget frame."""
                return self.frame
        
    except ImportError as e:
        print(f"❌ Matplotlib GUI components not available: {str(e)}")
        GUI_AVAILABLE = False

def create_sample_results():
    """Create sample simulation results for the GUI demo."""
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
    
    # Predator-Prey Model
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

class VisualizationDemoApp:
    """Main demo application window."""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Biological Simulation Visualization Demo")
        self.root.geometry("1200x800")
        
        # Create sample data
        self.results = create_sample_results()
        self.current_result_index = 0
        
        self.setup_ui()
    
    def setup_ui(self):
        """Set up the user interface."""
        # Main container
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Title
        title_label = ttk.Label(main_frame, text="🧬 Biological Simulation Visualization Demo", 
                               font=('Arial', 16, 'bold'))
        title_label.pack(pady=(0, 10))
        
        # Model selection frame
        selection_frame = ttk.LabelFrame(main_frame, text="Model Selection")
        selection_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Model selection
        ttk.Label(selection_frame, text="Select Model:").pack(side=tk.LEFT, padx=(10, 5))
        
        self.model_var = tk.StringVar()
        model_names = [result.model_name for result in self.results]
        self.model_combo = ttk.Combobox(selection_frame, textvariable=self.model_var,
                                       values=model_names, state="readonly", width=30)
        self.model_combo.pack(side=tk.LEFT, padx=(0, 10))
        self.model_combo.bind('<<ComboboxSelected>>', self._on_model_changed)
        
        # Model info
        self.info_label = ttk.Label(selection_frame, text="")
        self.info_label.pack(side=tk.LEFT, padx=(20, 10))
        
        # Export data button
        export_data_btn = ttk.Button(selection_frame, text="Export Data", command=self._export_data)
        export_data_btn.pack(side=tk.RIGHT, padx=(0, 10))
        
        # Chart container
        chart_frame = ttk.LabelFrame(main_frame, text="Interactive Chart")
        chart_frame.pack(fill=tk.BOTH, expand=True)
        
        # Initialize with first result
        self.model_combo.current(0)
        self._create_chart(chart_frame)
        self._update_info()
    
    def _create_chart(self, parent):
        """Create the interactive chart."""
        if hasattr(self, 'chart'):
            self.chart.get_widget().destroy()
        
        current_result = self.results[self.current_result_index]
        self.chart = SimpleInteractiveChart(parent, current_result)
        self.chart.get_widget().pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
    
    def _on_model_changed(self, event=None):
        """Handle model selection change."""
        selected_model = self.model_var.get()
        
        # Find the corresponding result
        for i, result in enumerate(self.results):
            if result.model_name == selected_model:
                self.current_result_index = i
                break
        
        # Recreate chart with new result
        chart_frame = self.chart.get_widget().master
        self._create_chart(chart_frame)
        self._update_info()
    
    def _update_info(self):
        """Update the model information display."""
        result = self.results[self.current_result_index]
        info_text = f"Variables: {len(result.data)} | Data Points: {len(next(iter(result.data.values())))} | Execution: {result.execution_time:.1f}s"
        self.info_label.config(text=info_text)
    
    def _export_data(self):
        """Export the current model's data."""
        from tkinter import filedialog
        from gui.data_export import DataExporter, ExportFormat
        
        result = self.results[self.current_result_index]
        
        filename = filedialog.asksaveasfilename(
            title="Export Simulation Data",
            defaultextension=".csv",
            filetypes=[
                ("CSV files", "*.csv"),
                ("JSON files", "*.json"),
                ("Excel files", "*.xlsx")
            ]
        )
        
        if filename:
            try:
                exporter = DataExporter()
                
                # Determine format from extension
                if filename.lower().endswith('.csv'):
                    fmt = ExportFormat.CSV
                elif filename.lower().endswith('.json'):
                    fmt = ExportFormat.JSON
                elif filename.lower().endswith('.xlsx'):
                    fmt = ExportFormat.EXCEL
                else:
                    fmt = ExportFormat.CSV
                
                success = exporter.export_simulation_data(result, filename, fmt, include_metadata=True)
                
                if success:
                    messagebox.showinfo("Export Success", f"Data exported to {filename}")
                else:
                    messagebox.showerror("Export Error", "Failed to export data")
                    
            except Exception as e:
                messagebox.showerror("Export Error", f"Error exporting data: {str(e)}")
    
    def run(self):
        """Run the demo application."""
        self.root.mainloop()

def main():
    """Main function to run the GUI demo."""
    if not GUI_AVAILABLE:
        print("❌ GUI components not available. Cannot run GUI demo.")
        print("Try running the non-GUI demo instead: python demo_visualization.py")
        return
    
    try:
        print("🧬 Starting Biological Simulation Visualization GUI Demo...")
        print("\nFeatures to try:")
        print("1. Select different models from the dropdown")
        print("2. Change chart types using the dropdown in the chart area")
        print("3. Use matplotlib toolbar to zoom, pan, and navigate")
        print("4. Export charts using the 'Export Chart' button")
        print("5. Export data using the 'Export Data' button")
        print("\nClose the window to exit the demo.")
        
        app = VisualizationDemoApp()
        app.run()
        
        print("✅ GUI demo completed!")
        
    except Exception as e:
        print(f"❌ GUI demo error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()