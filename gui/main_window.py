"""
Main application window for the Biological Simulation UI.
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from typing import Dict, Any, Optional, Callable
import json
import os

from models.base import ModelRegistry, BiologicalModel
from models.population_dynamics import LogisticGrowthModel, LotkaVolterraModel, SIRModel
from models.enzyme_kinetics import MichaelisMentenModel, CompetitiveInhibitionModel, AllostericModel


class ModelCatalogPanel(ttk.Frame):
    """Panel for displaying and selecting biological simulation models."""
    
    def __init__(self, parent, model_registry: ModelRegistry, on_model_selected: Callable[[str], None]):
        super().__init__(parent)
        self.model_registry = model_registry
        self.on_model_selected = on_model_selected
        self.selected_model = None
        
        self._setup_ui()
        self._populate_models()
    
    def _setup_ui(self):
        """Set up the model catalog user interface."""
        # Title
        title_label = ttk.Label(self, text="Biological Simulation Models", 
                               font=("Arial", 14, "bold"))
        title_label.pack(pady=(0, 10))
        
        # Model list frame
        list_frame = ttk.Frame(self)
        list_frame.pack(fill=tk.BOTH, expand=True)
        
        # Model listbox with scrollbar
        list_container = ttk.Frame(list_frame)
        list_container.pack(fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(list_container)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.model_listbox = tk.Listbox(list_container, yscrollcommand=scrollbar.set,
                                       font=("Arial", 10), height=8)
        self.model_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.model_listbox.yview)
        
        # Bind selection event
        self.model_listbox.bind('<<ListboxSelect>>', self._on_model_selection)
        
        # Model description frame
        desc_frame = ttk.LabelFrame(self, text="Model Description", padding=10)
        desc_frame.pack(fill=tk.BOTH, expand=True, pady=(10, 0))
        
        # Description text widget with scrollbar
        desc_container = ttk.Frame(desc_frame)
        desc_container.pack(fill=tk.BOTH, expand=True)
        
        desc_scrollbar = ttk.Scrollbar(desc_container)
        desc_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.description_text = tk.Text(desc_container, wrap=tk.WORD, height=6,
                                       yscrollcommand=desc_scrollbar.set,
                                       font=("Arial", 9), state=tk.DISABLED)
        self.description_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        desc_scrollbar.config(command=self.description_text.yview)
        
        # Select button
        self.select_button = ttk.Button(self, text="Select Model", 
                                       command=self._select_model, state=tk.DISABLED)
        self.select_button.pack(pady=(10, 0))
    
    def _populate_models(self):
        """Populate the model list with available models."""
        models = self.model_registry.get_available_models()
        for model_name in sorted(models):
            self.model_listbox.insert(tk.END, model_name)
    
    def _on_model_selection(self, event):
        """Handle model selection in the listbox."""
        selection = self.model_listbox.curselection()
        if selection:
            model_name = self.model_listbox.get(selection[0])
            self._display_model_info(model_name)
            self.selected_model = model_name
            self.select_button.config(state=tk.NORMAL)
        else:
            self.selected_model = None
            self.select_button.config(state=tk.DISABLED)
    
    def _display_model_info(self, model_name: str):
        """Display information about the selected model."""
        try:
            model_info = self.model_registry.get_model_info(model_name)
            
            # Enable text widget for editing
            self.description_text.config(state=tk.NORMAL)
            self.description_text.delete(1.0, tk.END)
            
            # Add model description
            description = model_info['description']
            self.description_text.insert(tk.END, description + "\n\n")
            
            # Add parameter information
            self.description_text.insert(tk.END, "Parameters:\n", "bold")
            for param in model_info['parameters']:
                param_text = f"• {param['name']}: {param['description']}\n"
                if param['min_value'] is not None or param['max_value'] is not None:
                    range_text = f"  Range: "
                    if param['min_value'] is not None:
                        range_text += f"{param['min_value']} ≤ "
                    range_text += f"value"
                    if param['max_value'] is not None:
                        range_text += f" ≤ {param['max_value']}"
                    param_text += range_text + "\n"
                param_text += f"  Default: {param['default_value']}\n\n"
                self.description_text.insert(tk.END, param_text)
            
            # Configure text formatting
            self.description_text.tag_configure("bold", font=("Arial", 9, "bold"))
            
            # Disable text widget
            self.description_text.config(state=tk.DISABLED)
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load model information: {str(e)}")
    
    def _select_model(self):
        """Handle model selection button click."""
        if self.selected_model:
            self.on_model_selected(self.selected_model)
    
    def get_selected_model(self) -> Optional[str]:
        """Get the currently selected model name."""
        return self.selected_model


class MainWindow:
    """Main application window for the Biological Simulation UI."""
    
    def __init__(self):
        self.root = tk.Tk()
        self.model_registry = ModelRegistry()
        self.current_model = None
        self.application_state = {
            'selected_model': None,
            'parameters': {},
            'simulation_results': [],
            'window_geometry': None
        }
        
        self._setup_window()
        self._register_models()
        self._setup_ui()
        self._setup_menu()
        self._setup_window_lifecycle()
    
    def _setup_window(self):
        """Set up the main window properties."""
        self.root.title("Biological Simulation UI")
        self.root.geometry("1200x800")
        self.root.minsize(800, 600)
        
        # Center the window on screen
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f"{width}x{height}+{x}+{y}")
        
        # Configure style
        style = ttk.Style()
        style.theme_use('clam')  # Use a modern theme
    
    def _register_models(self):
        """Register all available biological models."""
        models = [
            LogisticGrowthModel,
            LotkaVolterraModel,
            SIRModel,
            MichaelisMentenModel,
            CompetitiveInhibitionModel,
            AllostericModel
        ]
        
        for model_class in models:
            try:
                self.model_registry.register_model(model_class)
            except Exception as e:
                messagebox.showerror("Model Registration Error", 
                                   f"Failed to register {model_class.__name__}: {str(e)}")
    
    def _setup_ui(self):
        """Set up the main user interface."""
        # Create main container with padding
        main_container = ttk.Frame(self.root, padding="10")
        main_container.pack(fill=tk.BOTH, expand=True)
        
        # Create paned window for resizable layout
        self.paned_window = ttk.PanedWindow(main_container, orient=tk.HORIZONTAL)
        self.paned_window.pack(fill=tk.BOTH, expand=True)
        
        # Left panel - Model catalog
        left_panel = ttk.Frame(self.paned_window, width=400)
        self.model_catalog = ModelCatalogPanel(left_panel, self.model_registry, 
                                             self._on_model_selected)
        self.model_catalog.pack(fill=tk.BOTH, expand=True, padx=(0, 5))
        self.paned_window.add(left_panel, weight=1)
        
        # Right panel - Will contain parameter input, simulation control, and results
        right_panel = ttk.Frame(self.paned_window)
        self.paned_window.add(right_panel, weight=2)
        
        # Placeholder for right panel content
        self.right_panel_content = ttk.Frame(right_panel)
        self.right_panel_content.pack(fill=tk.BOTH, expand=True)
        
        # Welcome message
        welcome_frame = ttk.Frame(self.right_panel_content)
        welcome_frame.pack(expand=True)
        
        welcome_label = ttk.Label(welcome_frame, 
                                 text="Welcome to Biological Simulation UI",
                                 font=("Arial", 16, "bold"))
        welcome_label.pack(pady=20)
        
        instruction_label = ttk.Label(welcome_frame,
                                    text="Select a biological model from the catalog to begin",
                                    font=("Arial", 12))
        instruction_label.pack()
        
        # Status bar
        self.status_bar = ttk.Frame(main_container)
        self.status_bar.pack(fill=tk.X, pady=(10, 0))
        
        self.status_label = ttk.Label(self.status_bar, text="Ready", relief=tk.SUNKEN)
        self.status_label.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # Model info in status bar
        self.model_status_label = ttk.Label(self.status_bar, text="No model selected", 
                                          relief=tk.SUNKEN)
        self.model_status_label.pack(side=tk.RIGHT, padx=(10, 0))
    
    def _setup_menu(self):
        """Set up the application menu bar."""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="New Session", command=self._new_session)
        file_menu.add_separator()
        file_menu.add_command(label="Save Configuration...", command=self._save_configuration)
        file_menu.add_command(label="Load Configuration...", command=self._load_configuration)
        file_menu.add_separator()
        file_menu.add_command(label="Export Results...", command=self._export_results, state=tk.DISABLED)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self._on_closing)
        
        # Edit menu
        edit_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Edit", menu=edit_menu)
        edit_menu.add_command(label="Clear Results", command=self._clear_results, state=tk.DISABLED)
        edit_menu.add_command(label="Reset Parameters", command=self._reset_parameters, state=tk.DISABLED)
        
        # View menu
        view_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="View", menu=view_menu)
        view_menu.add_command(label="Model Catalog", command=self._show_model_catalog)
        view_menu.add_command(label="Refresh Models", command=self._refresh_models)
        
        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="About", command=self._show_about)
        help_menu.add_command(label="User Guide", command=self._show_user_guide)
        
        # Store menu references for later access
        self.file_menu = file_menu
        self.edit_menu = edit_menu
    
    def _setup_window_lifecycle(self):
        """Set up window lifecycle event handlers."""
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)
        
        # Save window state on configure events
        self.root.bind('<Configure>', self._on_window_configure)
    
    def _on_model_selected(self, model_name: str):
        """Handle model selection from the catalog."""
        try:
            self.current_model = self.model_registry.get_model(model_name)
            self.application_state['selected_model'] = model_name
            
            # Update status bar
            self.model_status_label.config(text=f"Model: {model_name}")
            self.status_label.config(text=f"Selected model: {model_name}")
            
            # Enable menu items
            self.edit_menu.entryconfig("Reset Parameters", state=tk.NORMAL)
            
            # Clear right panel and create parameter input interface
            for widget in self.right_panel_content.winfo_children():
                widget.destroy()
            
            # Create parameter input interface
            self._create_parameter_interface()
            
        except Exception as e:
            messagebox.showerror("Model Selection Error", 
                               f"Failed to select model {model_name}: {str(e)}")
    
    def _create_parameter_interface(self):
        """Create the parameter input interface for the selected model."""
        if not self.current_model:
            return
        
        # Import parameter widgets and manager
        from gui.parameter_widgets import ParameterInputPanel
        from gui.simulation_control import SimulationControlPanel
        from gui.results_panel import ResultsPanel
        from utils.parameter_manager import ParameterManager
        
        # Create parameter manager for this model
        model_name = self.current_model.get_name()
        # Sanitize model name for directory path
        sanitized_name = model_name.lower().replace(' ', '_').replace('-', '_').strip('_')
        # Remove any invalid characters for file paths
        import re
        sanitized_name = re.sub(r'[^\w\-_]', '', sanitized_name)
        config_dir = f"configs/{sanitized_name}"
        
        try:
            self.parameter_manager = ParameterManager(config_dir)
        except Exception as e:
            # Fallback to default config directory if model-specific one fails
            self.parameter_manager = ParameterManager("configs/default")
            self.status_label.config(text=f"Warning: Using default config directory for {model_name}")
        
        # Get model parameters
        parameters = self.current_model.get_parameters()
        
        # Create vertical paned window for parameter input and results
        self.vertical_paned = ttk.PanedWindow(self.right_panel_content, orient=tk.VERTICAL)
        self.vertical_paned.pack(fill=tk.BOTH, expand=True)
        
        # Top section - Parameter input and simulation control
        top_frame = ttk.Frame(self.vertical_paned)
        self.vertical_paned.add(top_frame, weight=1)
        
        # Create parameter input panel
        self.parameter_input_panel = ParameterInputPanel(
            top_frame,
            parameters,
            validation_callback=self._on_parameter_validation,
            parameter_manager=self.parameter_manager
        )
        
        # Create simulation control panel
        self.simulation_control_panel = SimulationControlPanel(
            top_frame,
            on_simulation_complete=self._on_simulation_complete,
            on_simulation_error=self._on_simulation_error
        )
        
        # Bottom section - Results display
        results_frame = ttk.Frame(self.vertical_paned)
        self.results_panel = ResultsPanel(results_frame, on_result_update=self._on_results_updated)
        self.results_panel.pack(fill=tk.BOTH, expand=True)
        self.vertical_paned.add(results_frame, weight=2)
        
        # Load any existing results into the results panel
        for result in self.application_state.get('simulation_results', []):
            self.results_panel.add_result(result)
        
        # Set initial model and parameters for simulation control
        current_params = self.application_state.get('parameters', {})
        self.simulation_control_panel.set_model_and_parameters(self.current_model, current_params)
        
        # Load any existing parameter values from application state
        if 'parameters' in self.application_state and self.application_state['parameters']:
            self.parameter_input_panel.set_parameter_values(self.application_state['parameters'])
    
    def _on_parameter_validation(self, param_name: str, validation_result):
        """Handle parameter validation results."""
        # Update application state with current parameter values
        if hasattr(self, 'parameter_input_panel'):
            self.application_state['parameters'] = self.parameter_input_panel.get_parameter_values()
            
            # Update simulation control panel with new parameters
            if hasattr(self, 'simulation_control_panel'):
                self.simulation_control_panel.set_model_and_parameters(
                    self.current_model, self.application_state['parameters']
                )
        
        # Update status based on validation
        if validation_result.is_valid:
            if validation_result.warnings:
                self.status_label.config(text=f"Parameter {param_name}: valid with warnings")
            else:
                self.status_label.config(text=f"Parameter {param_name}: valid")
        else:
            self.status_label.config(text=f"Parameter {param_name}: validation error")
    
    def _on_simulation_complete(self, result):
        """Handle simulation completion."""
        # Add result to application state
        self.application_state['simulation_results'].append(result)
        
        # Add result to results panel if it exists
        if hasattr(self, 'results_panel'):
            self.results_panel.add_result(result)
        
        # Enable menu items
        self.edit_menu.entryconfig("Clear Results", state=tk.NORMAL)
        self.file_menu.entryconfig("Export Results...", state=tk.NORMAL)
        
        # Update status
        self.status_label.config(text=f"Simulation completed: {result.model_name}")
        
        # Show completion message
        messagebox.showinfo("Simulation Complete", 
                          f"Simulation of {result.model_name} completed successfully!\n"
                          f"Execution time: {result.execution_time:.2f} seconds")
    
    def _on_simulation_error(self, error):
        """Handle simulation errors."""
        # Update status
        self.status_label.config(text=f"Simulation error: {str(error)}")
        
        # Show error message
        messagebox.showerror("Simulation Error", 
                           f"Simulation failed with error:\n{str(error)}")
    
    def _on_results_updated(self):
        """Handle updates to the results panel."""
        # Update menu states based on whether we have results
        has_results = hasattr(self, 'results_panel') and len(self.results_panel.get_results()) > 0
        
        self.edit_menu.entryconfig("Clear Results", state=tk.NORMAL if has_results else tk.DISABLED)
        self.file_menu.entryconfig("Export Results...", state=tk.NORMAL if has_results else tk.DISABLED)
    
    def _new_session(self):
        """Start a new session, clearing all data."""
        if messagebox.askyesno("New Session", "This will clear all current data. Continue?"):
            self.current_model = None
            self.application_state = {
                'selected_model': None,
                'parameters': {},
                'simulation_results': [],
                'window_geometry': self.application_state.get('window_geometry')
            }
            
            # Reset UI
            self.model_catalog.model_listbox.selection_clear(0, tk.END)
            self.model_catalog.selected_model = None
            self.model_catalog.select_button.config(state=tk.DISABLED)
            self.model_catalog.description_text.config(state=tk.NORMAL)
            self.model_catalog.description_text.delete(1.0, tk.END)
            self.model_catalog.description_text.config(state=tk.DISABLED)
            
            # Reset simulation control panel if it exists
            if hasattr(self, 'simulation_control_panel'):
                self.simulation_control_panel._reset_simulation()
                delattr(self, 'simulation_control_panel')
            
            # Reset parameter input panel if it exists
            if hasattr(self, 'parameter_input_panel'):
                delattr(self, 'parameter_input_panel')
            
            # Reset results panel if it exists
            if hasattr(self, 'results_panel'):
                self.results_panel.clear_results()
                delattr(self, 'results_panel')
            
            # Reset vertical paned window if it exists
            if hasattr(self, 'vertical_paned'):
                delattr(self, 'vertical_paned')
            
            # Reset right panel
            for widget in self.right_panel_content.winfo_children():
                widget.destroy()
            
            welcome_frame = ttk.Frame(self.right_panel_content)
            welcome_frame.pack(expand=True)
            
            welcome_label = ttk.Label(welcome_frame, 
                                     text="Welcome to Biological Simulation UI",
                                     font=("Arial", 16, "bold"))
            welcome_label.pack(pady=20)
            
            instruction_label = ttk.Label(welcome_frame,
                                        text="Select a biological model from the catalog to begin",
                                        font=("Arial", 12))
            instruction_label.pack()
            
            # Reset status bar
            self.status_label.config(text="Ready")
            self.model_status_label.config(text="No model selected")
            
            # Disable menu items
            self.edit_menu.entryconfig("Reset Parameters", state=tk.DISABLED)
            self.edit_menu.entryconfig("Clear Results", state=tk.DISABLED)
            self.file_menu.entryconfig("Export Results...", state=tk.DISABLED)
    
    def _save_configuration(self):
        """Save current configuration to file."""
        if not self.current_model:
            messagebox.showwarning("No Configuration", "No model selected to save configuration.")
            return
        
        # Use parameter input panel's save functionality if available
        if hasattr(self, 'parameter_input_panel'):
            self.parameter_input_panel._save_configuration()
            return
        
        # Fallback to file dialog for backward compatibility
        filename = filedialog.asksaveasfilename(
            title="Save Configuration",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if filename:
            try:
                import datetime
                config = {
                    'model_name': self.application_state['selected_model'],
                    'parameters': self.application_state['parameters'],
                    'timestamp': str(datetime.datetime.now())
                }
                
                with open(filename, 'w') as f:
                    json.dump(config, f, indent=2)
                
                self.status_label.config(text=f"Configuration saved to {filename}")
                messagebox.showinfo("Configuration Saved", f"Configuration saved successfully to {filename}")
                
            except Exception as e:
                messagebox.showerror("Save Error", f"Failed to save configuration: {str(e)}")
    
    def _load_configuration(self):
        """Load configuration from file."""
        # Use parameter input panel's load functionality if available
        if hasattr(self, 'parameter_input_panel'):
            self.parameter_input_panel._load_configuration()
            return
        
        # Fallback to file dialog for backward compatibility
        filename = filedialog.askopenfilename(
            title="Load Configuration",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if filename:
            try:
                with open(filename, 'r') as f:
                    config = json.load(f)
                
                model_name = config.get('model_name')
                if model_name and self.model_registry.is_registered(model_name):
                    # Select the model
                    self._on_model_selected(model_name)
                    
                    # Load parameters
                    if 'parameters' in config and hasattr(self, 'parameter_input_panel'):
                        self.parameter_input_panel.set_parameter_values(config['parameters'])
                    
                    self.application_state['parameters'] = config.get('parameters', {})
                    
                    self.status_label.config(text=f"Configuration loaded from {filename}")
                    messagebox.showinfo("Configuration Loaded", 
                                      f"Configuration loaded successfully from {filename}")
                else:
                    messagebox.showerror("Load Error", 
                                       f"Model '{model_name}' not found in registry")
                
            except Exception as e:
                messagebox.showerror("Load Error", f"Failed to load configuration: {str(e)}")
    
    def _export_results(self):
        """Export simulation results."""
        if hasattr(self, 'results_panel') and self.results_panel.get_results():
            self.results_panel.export_all_results()
        else:
            messagebox.showwarning("No Results", "No simulation results to export")
    
    def _clear_results(self):
        """Clear all simulation results."""
        if messagebox.askyesno("Clear Results", "This will clear all simulation results. Continue?"):
            self.application_state['simulation_results'] = []
            
            # Clear results panel if it exists
            if hasattr(self, 'results_panel'):
                self.results_panel.clear_results()
            
            self.edit_menu.entryconfig("Clear Results", state=tk.DISABLED)
            self.file_menu.entryconfig("Export Results...", state=tk.DISABLED)
            self.status_label.config(text="Results cleared")
    
    def _reset_parameters(self):
        """Reset parameters to default values."""
        if self.current_model and hasattr(self, 'parameter_input_panel'):
            if messagebox.askyesno("Reset Parameters", "Reset all parameters to default values?"):
                self.parameter_input_panel._reset_to_defaults()
                self.application_state['parameters'] = {}
                self.status_label.config(text="Parameters reset to defaults")
    
    def _show_model_catalog(self):
        """Show the model catalog (focus on left panel)."""
        # This could scroll to or highlight the model catalog
        self.status_label.config(text="Model catalog is displayed on the left panel")
    
    def _refresh_models(self):
        """Refresh the model registry and catalog."""
        try:
            # Clear and re-register models
            self.model_registry.clear_registry()
            self._register_models()
            
            # Refresh the catalog display
            self.model_catalog.model_listbox.delete(0, tk.END)
            self.model_catalog._populate_models()
            
            self.status_label.config(text="Model catalog refreshed")
            messagebox.showinfo("Refresh Complete", "Model catalog has been refreshed")
            
        except Exception as e:
            messagebox.showerror("Refresh Error", f"Failed to refresh models: {str(e)}")
    
    def _show_about(self):
        """Show about dialog."""
        about_text = """Biological Simulation UI
Version 1.0

A user interface for running complex biological process simulations.

Features:
• Population dynamics models
• Enzyme kinetics models
• Interactive parameter configuration
• Real-time visualization
• Result comparison and analysis

Built with Python and Tkinter"""
        
        messagebox.showinfo("About", about_text)
    
    def _show_user_guide(self):
        """Show user guide."""
        guide_text = """Quick Start Guide:

1. Select a biological model from the catalog on the left
2. Configure model parameters (next task)
3. Run the simulation (next task)
4. View and analyze results (next task)

Model Categories:
• Population Dynamics: Logistic growth, predator-prey, epidemics
• Enzyme Kinetics: Michaelis-Menten, inhibition, allosteric

For detailed help, refer to the model descriptions in the catalog."""
        
        messagebox.showinfo("User Guide", guide_text)
    
    def _on_window_configure(self, event):
        """Handle window configuration changes."""
        if event.widget == self.root:
            # Save window geometry
            self.application_state['window_geometry'] = self.root.geometry()
    
    def _on_closing(self):
        """Handle window closing event."""
        # Check for running simulations
        if hasattr(self, 'simulation_control_panel') and self.simulation_control_panel.is_simulation_running:
            if messagebox.askyesno("Exit", "A simulation is currently running. Cancel and exit?"):
                self.simulation_control_panel._cancel_simulation()
                # Give a moment for cancellation
                self.root.after(500, self._force_close)
            return
        
        # Save application state if needed
        if self.application_state['simulation_results']:
            if messagebox.askyesno("Exit", "You have unsaved simulation results. Exit anyway?"):
                self.root.destroy()
        else:
            self.root.destroy()
    
    def _force_close(self):
        """Force close the application after simulation cancellation."""
        self.root.destroy()
    
    def run(self):
        """Start the application main loop."""
        self.root.mainloop()
    
    def get_application_state(self) -> Dict[str, Any]:
        """Get the current application state."""
        return self.application_state.copy()
    
    def set_status(self, message: str):
        """Set the status bar message."""
        self.status_label.config(text=message)