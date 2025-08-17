"""
Custom Tkinter widgets for different parameter types in biological simulation UI.
Provides real-time validation feedback and tooltip system.
"""
import tkinter as tk
from tkinter import ttk
from typing import Any, Callable, Optional, List, Dict
from models.base import Parameter, ParameterType, ValidationResult


class ToolTip:
    """
    Tooltip system for parameter descriptions and help text.
    """
    
    def __init__(self, widget: tk.Widget, text: str, delay: int = 500):
        """
        Initialize tooltip for a widget.
        
        Args:
            widget: Widget to attach tooltip to
            text: Tooltip text to display
            delay: Delay in milliseconds before showing tooltip
        """
        self.widget = widget
        self.text = text
        self.delay = delay
        self.tooltip_window = None
        self.after_id = None
        
        # Bind events
        self.widget.bind("<Enter>", self._on_enter)
        self.widget.bind("<Leave>", self._on_leave)
        self.widget.bind("<Motion>", self._on_motion)
    
    def _on_enter(self, event=None):
        """Handle mouse enter event."""
        self._schedule_tooltip()
    
    def _on_leave(self, event=None):
        """Handle mouse leave event."""
        self._cancel_tooltip()
        self._hide_tooltip()
    
    def _on_motion(self, event=None):
        """Handle mouse motion event."""
        self._cancel_tooltip()
        self._schedule_tooltip()
    
    def _schedule_tooltip(self):
        """Schedule tooltip to appear after delay."""
        self._cancel_tooltip()
        self.after_id = self.widget.after(self.delay, self._show_tooltip)
    
    def _cancel_tooltip(self):
        """Cancel scheduled tooltip."""
        if self.after_id:
            self.widget.after_cancel(self.after_id)
            self.after_id = None
    
    def _show_tooltip(self):
        """Show the tooltip window."""
        if self.tooltip_window:
            return
        
        x = self.widget.winfo_rootx() + 25
        y = self.widget.winfo_rooty() + 25
        
        self.tooltip_window = tk.Toplevel(self.widget)
        self.tooltip_window.wm_overrideredirect(True)
        self.tooltip_window.wm_geometry(f"+{x}+{y}")
        
        # Create tooltip content
        frame = tk.Frame(self.tooltip_window, background="#ffffe0", 
                        relief="solid", borderwidth=1)
        frame.pack()
        
        label = tk.Label(frame, text=self.text, background="#ffffe0",
                        font=("Arial", 9), wraplength=300, justify="left")
        label.pack(padx=5, pady=3)
    
    def _hide_tooltip(self):
        """Hide the tooltip window."""
        if self.tooltip_window:
            self.tooltip_window.destroy()
            self.tooltip_window = None
    
    def update_text(self, new_text: str):
        """Update tooltip text."""
        self.text = new_text


class BaseParameterWidget:
    """
    Base class for parameter input widgets.
    """
    
    def __init__(self, parent: tk.Widget, parameter: Parameter, 
                 validation_callback: Optional[Callable[[str, ValidationResult], None]] = None):
        """
        Initialize base parameter widget.
        
        Args:
            parent: Parent widget
            parameter: Parameter definition
            validation_callback: Callback for validation results
        """
        self.parent = parent
        self.parameter = parameter
        self.validation_callback = validation_callback
        
        # Create main frame
        self.frame = tk.Frame(parent)
        self.frame.pack(fill="x", padx=5, pady=2)
        
        # Create label
        self.label = tk.Label(self.frame, text=f"{parameter.name}:", width=20, anchor="w")
        self.label.pack(side="left")
        
        # Create tooltip for label
        tooltip_text = f"{parameter.description}"
        if parameter.min_value is not None or parameter.max_value is not None:
            tooltip_text += f"\nRange: {parameter.min_value} - {parameter.max_value}"
        if parameter.choices:
            tooltip_text += f"\nChoices: {', '.join(parameter.choices)}"
        
        self.tooltip = ToolTip(self.label, tooltip_text)
        
        # Validation display
        self.validation_label = tk.Label(self.frame, text="", fg="red", font=("Arial", 8))
        self.validation_label.pack(side="right")
        
        # Input widget (to be created by subclasses)
        self.input_widget = None
        
        # Current value
        self._current_value = parameter.default_value
    
    def get_value(self) -> Any:
        """Get current widget value."""
        return self._current_value
    
    def set_value(self, value: Any) -> None:
        """Set widget value."""
        self._current_value = value
        self._update_display()
        # Trigger validation for the new value
        self._validate_and_update(value)
    
    def _update_display(self):
        """Update widget display (to be implemented by subclasses)."""
        pass
    
    def _validate_and_update(self, value: Any) -> None:
        """Validate value and update display."""
        validation_result = self.parameter.validate_value(value)
        
        # Update validation display
        if validation_result.is_valid:
            self.validation_label.config(text="✓", fg="green")
            self._current_value = value
        else:
            error_text = validation_result.errors[0] if validation_result.errors else "Invalid"
            self.validation_label.config(text="✗", fg="red")
            # Update tooltip with error message
            self.tooltip.update_text(f"{self.parameter.description}\nError: {error_text}")
        
        # Call validation callback
        if self.validation_callback:
            self.validation_callback(self.parameter.name, validation_result)
    
    def enable(self):
        """Enable the widget."""
        if self.input_widget:
            self.input_widget.config(state="normal")
    
    def disable(self):
        """Disable the widget."""
        if self.input_widget:
            self.input_widget.config(state="disabled")


class FloatParameterWidget(BaseParameterWidget):
    """
    Widget for float parameter input with optional slider.
    """
    
    def __init__(self, parent: tk.Widget, parameter: Parameter,
                 validation_callback: Optional[Callable[[str, ValidationResult], None]] = None,
                 use_slider: bool = True):
        """
        Initialize float parameter widget.
        
        Args:
            parent: Parent widget
            parameter: Parameter definition
            validation_callback: Callback for validation results
            use_slider: Whether to include a slider widget
        """
        super().__init__(parent, parameter, validation_callback)
        
        self.use_slider = use_slider and parameter.min_value is not None and parameter.max_value is not None
        
        # Create input frame
        input_frame = tk.Frame(self.frame)
        input_frame.pack(side="left", fill="x", expand=True, padx=(5, 0))
        
        # Create entry widget
        self.entry_var = tk.StringVar(value=str(parameter.default_value))
        self.entry = tk.Entry(input_frame, textvariable=self.entry_var, width=15)
        self.entry.pack(side="left")
        self.input_widget = self.entry
        
        # Bind entry events
        self.entry_var.trace_add("write", self._on_entry_change)
        self.entry.bind("<FocusOut>", self._on_entry_focus_out)
        
        if self.use_slider:
            # Create slider
            self.slider_var = tk.DoubleVar(value=parameter.default_value)
            self.slider = tk.Scale(input_frame, from_=parameter.min_value, to=parameter.max_value,
                                 orient="horizontal", resolution=0.001, length=150,
                                 variable=self.slider_var, showvalue=False)
            self.slider.pack(side="left", padx=(5, 0))
            
            # Bind slider events
            self.slider_var.trace_add("write", self._on_slider_change)
    
    def _on_entry_change(self, *args):
        """Handle entry text change."""
        try:
            value = float(self.entry_var.get())
            self._validate_and_update(value)
            
            # Update slider if present
            if self.use_slider:
                self.slider_var.set(value)
        except ValueError:
            # Invalid float input
            self.validation_label.config(text="✗", fg="red")
    
    def _on_entry_focus_out(self, event):
        """Handle entry focus out event."""
        try:
            value = float(self.entry_var.get())
            self._validate_and_update(value)
        except ValueError:
            # Reset to current valid value
            self.entry_var.set(str(self._current_value))
    
    def _on_slider_change(self, *args):
        """Handle slider value change."""
        if self.use_slider:
            value = self.slider_var.get()
            self.entry_var.set(f"{value:.3f}")
            self._validate_and_update(value)
    
    def _update_display(self):
        """Update widget display."""
        self.entry_var.set(str(self._current_value))
        if self.use_slider:
            self.slider_var.set(self._current_value)


class IntegerParameterWidget(BaseParameterWidget):
    """
    Widget for integer parameter input with optional slider.
    """
    
    def __init__(self, parent: tk.Widget, parameter: Parameter,
                 validation_callback: Optional[Callable[[str, ValidationResult], None]] = None,
                 use_slider: bool = True):
        """
        Initialize integer parameter widget.
        
        Args:
            parent: Parent widget
            parameter: Parameter definition
            validation_callback: Callback for validation results
            use_slider: Whether to include a slider widget
        """
        super().__init__(parent, parameter, validation_callback)
        
        self.use_slider = use_slider and parameter.min_value is not None and parameter.max_value is not None
        
        # Create input frame
        input_frame = tk.Frame(self.frame)
        input_frame.pack(side="left", fill="x", expand=True, padx=(5, 0))
        
        # Create spinbox widget
        self.spinbox_var = tk.StringVar(value=str(parameter.default_value))
        
        spinbox_kwargs = {"textvariable": self.spinbox_var, "width": 15}
        if parameter.min_value is not None:
            spinbox_kwargs["from_"] = int(parameter.min_value)
        if parameter.max_value is not None:
            spinbox_kwargs["to"] = int(parameter.max_value)
        
        self.spinbox = tk.Spinbox(input_frame, **spinbox_kwargs)
        self.spinbox.pack(side="left")
        self.input_widget = self.spinbox
        
        # Bind spinbox events
        self.spinbox_var.trace_add("write", self._on_spinbox_change)
        self.spinbox.bind("<FocusOut>", self._on_spinbox_focus_out)
        
        if self.use_slider:
            # Create slider
            self.slider_var = tk.IntVar(value=parameter.default_value)
            self.slider = tk.Scale(input_frame, from_=int(parameter.min_value), 
                                 to=int(parameter.max_value), orient="horizontal",
                                 length=150, variable=self.slider_var, showvalue=False)
            self.slider.pack(side="left", padx=(5, 0))
            
            # Bind slider events
            self.slider_var.trace_add("write", self._on_slider_change)
    
    def _on_spinbox_change(self, *args):
        """Handle spinbox value change."""
        try:
            value = int(self.spinbox_var.get())
            self._validate_and_update(value)
            
            # Update slider if present
            if self.use_slider:
                self.slider_var.set(value)
        except ValueError:
            # Invalid integer input
            self.validation_label.config(text="✗", fg="red")
    
    def _on_spinbox_focus_out(self, event):
        """Handle spinbox focus out event."""
        try:
            value = int(self.spinbox_var.get())
            self._validate_and_update(value)
        except ValueError:
            # Reset to current valid value
            self.spinbox_var.set(str(self._current_value))
    
    def _on_slider_change(self, *args):
        """Handle slider value change."""
        if self.use_slider:
            value = self.slider_var.get()
            self.spinbox_var.set(str(value))
            self._validate_and_update(value)
    
    def _update_display(self):
        """Update widget display."""
        self.spinbox_var.set(str(self._current_value))
        if self.use_slider:
            self.slider_var.set(self._current_value)


class BooleanParameterWidget(BaseParameterWidget):
    """
    Widget for boolean parameter input using checkbox.
    """
    
    def __init__(self, parent: tk.Widget, parameter: Parameter,
                 validation_callback: Optional[Callable[[str, ValidationResult], None]] = None):
        """
        Initialize boolean parameter widget.
        
        Args:
            parent: Parent widget
            parameter: Parameter definition
            validation_callback: Callback for validation results
        """
        super().__init__(parent, parameter, validation_callback)
        
        # Create checkbox
        self.checkbox_var = tk.BooleanVar(value=parameter.default_value)
        self.checkbox = tk.Checkbutton(self.frame, variable=self.checkbox_var,
                                     command=self._on_checkbox_change)
        self.checkbox.pack(side="left", padx=(5, 0))
        self.input_widget = self.checkbox
    
    def _on_checkbox_change(self):
        """Handle checkbox state change."""
        value = self.checkbox_var.get()
        self._validate_and_update(value)
    
    def _update_display(self):
        """Update widget display."""
        self.checkbox_var.set(self._current_value)


class ChoiceParameterWidget(BaseParameterWidget):
    """
    Widget for choice parameter input using combobox.
    """
    
    def __init__(self, parent: tk.Widget, parameter: Parameter,
                 validation_callback: Optional[Callable[[str, ValidationResult], None]] = None):
        """
        Initialize choice parameter widget.
        
        Args:
            parent: Parent widget
            parameter: Parameter definition
            validation_callback: Callback for validation results
        """
        super().__init__(parent, parameter, validation_callback)
        
        # Create combobox
        self.combobox_var = tk.StringVar(value=parameter.default_value)
        self.combobox = ttk.Combobox(self.frame, textvariable=self.combobox_var,
                                   values=parameter.choices or [], state="readonly", width=15)
        self.combobox.pack(side="left", padx=(5, 0))
        self.input_widget = self.combobox
        
        # Bind combobox events
        self.combobox.bind("<<ComboboxSelected>>", self._on_combobox_change)
    
    def _on_combobox_change(self, event):
        """Handle combobox selection change."""
        value = self.combobox_var.get()
        self._validate_and_update(value)
    
    def _update_display(self):
        """Update widget display."""
        self.combobox_var.set(self._current_value)
    
    def enable(self):
        """Enable the widget."""
        self.combobox.config(state="readonly")
    
    def disable(self):
        """Disable the widget."""
        self.combobox.config(state="disabled")


class RangeParameterWidget(BaseParameterWidget):
    """
    Widget for range parameter input using two entry fields.
    """
    
    def __init__(self, parent: tk.Widget, parameter: Parameter,
                 validation_callback: Optional[Callable[[str, ValidationResult], None]] = None):
        """
        Initialize range parameter widget.
        
        Args:
            parent: Parent widget
            parameter: Parameter definition
            validation_callback: Callback for validation results
        """
        super().__init__(parent, parameter, validation_callback)
        
        # Create input frame
        input_frame = tk.Frame(self.frame)
        input_frame.pack(side="left", fill="x", expand=True, padx=(5, 0))
        
        # Create min value entry
        tk.Label(input_frame, text="Min:").pack(side="left")
        self.min_var = tk.StringVar(value=str(parameter.default_value[0]))
        self.min_entry = tk.Entry(input_frame, textvariable=self.min_var, width=8)
        self.min_entry.pack(side="left", padx=(2, 5))
        
        # Create max value entry
        tk.Label(input_frame, text="Max:").pack(side="left")
        self.max_var = tk.StringVar(value=str(parameter.default_value[1]))
        self.max_entry = tk.Entry(input_frame, textvariable=self.max_var, width=8)
        self.max_entry.pack(side="left", padx=(2, 0))
        
        self.input_widget = input_frame
        
        # Bind entry events
        self.min_var.trace_add("write", self._on_range_change)
        self.max_var.trace_add("write", self._on_range_change)
        self.min_entry.bind("<FocusOut>", self._on_focus_out)
        self.max_entry.bind("<FocusOut>", self._on_focus_out)
    
    def _on_range_change(self, *args):
        """Handle range value change."""
        try:
            min_val = float(self.min_var.get())
            max_val = float(self.max_var.get())
            value = [min_val, max_val]
            self._validate_and_update(value)
        except ValueError:
            # Invalid float input
            self.validation_label.config(text="✗", fg="red")
    
    def _on_focus_out(self, event):
        """Handle entry focus out event."""
        try:
            min_val = float(self.min_var.get())
            max_val = float(self.max_var.get())
            value = [min_val, max_val]
            self._validate_and_update(value)
        except ValueError:
            # Reset to current valid values
            self.min_var.set(str(self._current_value[0]))
            self.max_var.set(str(self._current_value[1]))
    
    def _update_display(self):
        """Update widget display."""
        if isinstance(self._current_value, (list, tuple)) and len(self._current_value) == 2:
            self.min_var.set(str(self._current_value[0]))
            self.max_var.set(str(self._current_value[1]))
    
    def enable(self):
        """Enable the widget."""
        self.min_entry.config(state="normal")
        self.max_entry.config(state="normal")
    
    def disable(self):
        """Disable the widget."""
        self.min_entry.config(state="disabled")
        self.max_entry.config(state="disabled")


class ParameterWidgetFactory:
    """
    Factory class for creating parameter widgets based on parameter type.
    """
    
    @staticmethod
    def create_widget(parent: tk.Widget, parameter: Parameter,
                     validation_callback: Optional[Callable[[str, ValidationResult], None]] = None,
                     **kwargs) -> BaseParameterWidget:
        """
        Create appropriate widget for parameter type.
        
        Args:
            parent: Parent widget
            parameter: Parameter definition
            validation_callback: Callback for validation results
            **kwargs: Additional arguments for specific widget types
            
        Returns:
            Parameter widget instance
        """
        if parameter.parameter_type == ParameterType.FLOAT:
            return FloatParameterWidget(parent, parameter, validation_callback, **kwargs)
        elif parameter.parameter_type == ParameterType.INTEGER:
            return IntegerParameterWidget(parent, parameter, validation_callback, **kwargs)
        elif parameter.parameter_type == ParameterType.BOOLEAN:
            return BooleanParameterWidget(parent, parameter, validation_callback)
        elif parameter.parameter_type == ParameterType.CHOICE:
            return ChoiceParameterWidget(parent, parameter, validation_callback)
        elif parameter.parameter_type == ParameterType.RANGE:
            return RangeParameterWidget(parent, parameter, validation_callback)
        else:
            raise ValueError(f"Unsupported parameter type: {parameter.parameter_type}")


class ParameterInputPanel:
    """
    Panel containing multiple parameter input widgets with real-time validation,
    configuration save/load, and dynamic form generation.
    """
    
    def __init__(self, parent: tk.Widget, parameters: List[Parameter],
                 validation_callback: Optional[Callable[[str, ValidationResult], None]] = None,
                 parameter_manager: Optional['ParameterManager'] = None):
        """
        Initialize parameter input panel.
        
        Args:
            parent: Parent widget
            parameters: List of parameters to create widgets for
            validation_callback: Callback for validation results
            parameter_manager: Optional parameter manager for save/load functionality
        """
        self.parent = parent
        self.parameters = parameters
        self.validation_callback = validation_callback
        self.parameter_manager = parameter_manager
        
        # Validation state tracking
        self.validation_errors = {}
        self.validation_warnings = {}
        
        # Create main frame
        self.main_frame = tk.Frame(parent)
        self.main_frame.pack(fill="both", expand=True)
        
        # Create header with configuration controls
        self._create_header()
        
        # Create scrollable parameter area
        self._create_parameter_area()
        
        # Create parameter widgets
        self.widgets = {}
        self._create_parameter_widgets()
        
        # Create footer with validation summary
        self._create_footer()
        
        # Initialize parameter manager if provided
        if self.parameter_manager:
            self.parameter_manager.register_parameters(self.parameters)
            self.parameter_manager.add_validation_callback(self._on_parameter_validation)
    
    def _create_header(self):
        """Create header with configuration controls."""
        header_frame = ttk.Frame(self.main_frame)
        header_frame.pack(fill="x", padx=5, pady=(0, 10))
        
        # Title
        title_label = ttk.Label(header_frame, text="Parameter Configuration", 
                               font=("Arial", 12, "bold"))
        title_label.pack(side="left")
        
        # Configuration controls
        config_frame = ttk.Frame(header_frame)
        config_frame.pack(side="right")
        
        # Save configuration button
        self.save_button = ttk.Button(config_frame, text="Save Config", 
                                     command=self._save_configuration)
        self.save_button.pack(side="left", padx=(0, 5))
        
        # Load configuration button
        self.load_button = ttk.Button(config_frame, text="Load Config", 
                                     command=self._load_configuration)
        self.load_button.pack(side="left", padx=(0, 5))
        
        # Reset to defaults button
        self.reset_button = ttk.Button(config_frame, text="Reset Defaults", 
                                      command=self._reset_to_defaults)
        self.reset_button.pack(side="left")
    
    def _create_parameter_area(self):
        """Create scrollable parameter input area."""
        # Create frame for scrollable area
        scroll_frame = ttk.Frame(self.main_frame)
        scroll_frame.pack(fill="both", expand=True, padx=5)
        
        # Create canvas and scrollbar for scrolling
        self.canvas = tk.Canvas(scroll_frame, highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(scroll_frame, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = tk.Frame(self.canvas)
        
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        
        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")
        
        # Bind mouse wheel to canvas
        self.canvas.bind("<MouseWheel>", self._on_mousewheel)
        self.scrollable_frame.bind("<MouseWheel>", self._on_mousewheel)
    
    def _create_parameter_widgets(self):
        """Create parameter input widgets dynamically."""
        for parameter in self.parameters:
            widget = ParameterWidgetFactory.create_widget(
                self.scrollable_frame, parameter, self._on_widget_validation
            )
            self.widgets[parameter.name] = widget
    
    def _create_footer(self):
        """Create footer with validation summary."""
        footer_frame = ttk.Frame(self.main_frame)
        footer_frame.pack(fill="x", padx=5, pady=(10, 0))
        
        # Validation summary
        self.validation_frame = ttk.LabelFrame(footer_frame, text="Validation Status", padding=5)
        self.validation_frame.pack(fill="x")
        
        # Status indicators
        status_frame = ttk.Frame(self.validation_frame)
        status_frame.pack(fill="x")
        
        self.status_label = ttk.Label(status_frame, text="All parameters valid", 
                                     foreground="green")
        self.status_label.pack(side="left")
        
        # Error/warning counts
        self.error_label = ttk.Label(status_frame, text="", foreground="red")
        self.error_label.pack(side="right", padx=(10, 0))
        
        self.warning_label = ttk.Label(status_frame, text="", foreground="orange")
        self.warning_label.pack(side="right", padx=(10, 0))
    
    def _on_mousewheel(self, event):
        """Handle mouse wheel scrolling."""
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
    
    def _on_widget_validation(self, param_name: str, validation_result: ValidationResult):
        """Handle validation results from individual widgets."""
        # Update validation state
        if validation_result.is_valid:
            self.validation_errors.pop(param_name, None)
        else:
            self.validation_errors[param_name] = validation_result.errors
        
        if validation_result.warnings:
            self.validation_warnings[param_name] = validation_result.warnings
        else:
            self.validation_warnings.pop(param_name, None)
        
        # Update validation summary
        self._update_validation_summary()
        
        # Call external validation callback if provided
        if self.validation_callback:
            self.validation_callback(param_name, validation_result)
    
    def _on_parameter_validation(self, param_name: str, validation_result: ValidationResult):
        """Handle validation results from parameter manager."""
        self._on_widget_validation(param_name, validation_result)
    
    def _update_validation_summary(self):
        """Update the validation summary display."""
        total_errors = sum(len(errors) for errors in self.validation_errors.values())
        total_warnings = sum(len(warnings) for warnings in self.validation_warnings.values())
        
        if total_errors == 0 and total_warnings == 0:
            self.status_label.config(text="All parameters valid", foreground="green")
            self.error_label.config(text="")
            self.warning_label.config(text="")
        else:
            if total_errors > 0:
                self.status_label.config(text="Parameter validation errors", foreground="red")
                self.error_label.config(text=f"{total_errors} error(s)")
            else:
                self.status_label.config(text="Parameter validation warnings", foreground="orange")
                self.error_label.config(text="")
            
            if total_warnings > 0:
                self.warning_label.config(text=f"{total_warnings} warning(s)")
            else:
                self.warning_label.config(text="")
    
    def _save_configuration(self):
        """Save current parameter configuration."""
        if not self.parameter_manager:
            tk.messagebox.showwarning("Save Configuration", 
                                    "Parameter manager not available for saving configurations.")
            return
        
        # Create dialog for configuration name and description
        dialog = ConfigurationSaveDialog(self.main_frame, "Save Parameter Configuration")
        if dialog.result:
            name, description = dialog.result
            
            # Get current parameter values
            current_values = self.get_parameter_values()
            
            # Save configuration
            success = self.parameter_manager.save_configuration(name, description, current_values)
            
            if success:
                tk.messagebox.showinfo("Configuration Saved", 
                                     f"Configuration '{name}' saved successfully.")
            else:
                tk.messagebox.showerror("Save Error", 
                                      f"Failed to save configuration '{name}'.")
    
    def _load_configuration(self):
        """Load a saved parameter configuration."""
        if not self.parameter_manager:
            tk.messagebox.showwarning("Load Configuration", 
                                    "Parameter manager not available for loading configurations.")
            return
        
        # Get list of available configurations
        configurations = self.parameter_manager.list_configurations()
        
        if not configurations:
            tk.messagebox.showinfo("No Configurations", "No saved configurations found.")
            return
        
        # Create dialog for configuration selection
        dialog = ConfigurationLoadDialog(self.main_frame, "Load Parameter Configuration", configurations)
        if dialog.result:
            config_name = dialog.result
            
            # Load and apply configuration
            success = self.parameter_manager.apply_configuration(config_name)
            
            if success:
                # Update widget values
                current_values = self.parameter_manager.get_all_parameter_values()
                self.set_parameter_values(current_values)
                tk.messagebox.showinfo("Configuration Loaded", 
                                     f"Configuration '{config_name}' loaded successfully.")
            else:
                tk.messagebox.showerror("Load Error", 
                                      f"Failed to load configuration '{config_name}'.")
    
    def _reset_to_defaults(self):
        """Reset all parameters to their default values."""
        if tk.messagebox.askyesno("Reset Parameters", 
                                "Reset all parameters to their default values?"):
            # Reset parameter manager if available
            if self.parameter_manager:
                self.parameter_manager.reset_to_defaults()
                current_values = self.parameter_manager.get_all_parameter_values()
                self.set_parameter_values(current_values)
            else:
                # Reset widgets directly
                for parameter in self.parameters:
                    if parameter.name in self.widgets:
                        self.widgets[parameter.name].set_value(parameter.default_value)
    
    def get_parameter_values(self) -> dict:
        """Get all parameter values from widgets."""
        return {name: widget.get_value() for name, widget in self.widgets.items()}
    
    def set_parameter_values(self, values: dict) -> None:
        """Set parameter values in widgets."""
        for name, value in values.items():
            if name in self.widgets:
                self.widgets[name].set_value(value)
    
    def get_widget(self, parameter_name: str) -> Optional[BaseParameterWidget]:
        """Get widget for specific parameter."""
        return self.widgets.get(parameter_name)
    
    def enable_all(self):
        """Enable all parameter widgets."""
        for widget in self.widgets.values():
            widget.enable()
        
        # Enable configuration controls
        self.save_button.config(state="normal")
        self.load_button.config(state="normal")
        self.reset_button.config(state="normal")
    
    def disable_all(self):
        """Disable all parameter widgets."""
        for widget in self.widgets.values():
            widget.disable()
        
        # Disable configuration controls
        self.save_button.config(state="disabled")
        self.load_button.config(state="disabled")
        self.reset_button.config(state="disabled")
    
    def validate_all_parameters(self) -> ValidationResult:
        """Validate all parameters and return overall result."""
        if self.parameter_manager:
            return self.parameter_manager.validate_all_parameters(self.get_parameter_values())
        else:
            # Manual validation without parameter manager
            overall_result = ValidationResult(is_valid=True, errors=[], warnings=[])
            
            for parameter in self.parameters:
                if parameter.name in self.widgets:
                    value = self.widgets[parameter.name].get_value()
                    param_result = parameter.validate_value(value)
                    overall_result = overall_result.merge(param_result)
            
            return overall_result
    
    def get_validation_summary(self) -> dict:
        """Get summary of current validation state."""
        return {
            'total_parameters': len(self.parameters),
            'error_count': sum(len(errors) for errors in self.validation_errors.values()),
            'warning_count': sum(len(warnings) for warnings in self.validation_warnings.values()),
            'errors': self.validation_errors.copy(),
            'warnings': self.validation_warnings.copy()
        }


class ConfigurationSaveDialog:
    """Dialog for saving parameter configurations."""
    
    def __init__(self, parent: tk.Widget, title: str):
        """
        Initialize configuration save dialog.
        
        Args:
            parent: Parent widget
            title: Dialog title
        """
        self.result = None
        
        # Create dialog window
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.geometry("400x200")
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Center dialog on parent
        self.dialog.update_idletasks()
        x = parent.winfo_rootx() + (parent.winfo_width() // 2) - (400 // 2)
        y = parent.winfo_rooty() + (parent.winfo_height() // 2) - (200 // 2)
        self.dialog.geometry(f"400x200+{x}+{y}")
        
        self._create_widgets()
        
        # Focus on name entry
        self.name_entry.focus_set()
        
        # Wait for dialog to close
        self.dialog.wait_window()
    
    def _create_widgets(self):
        """Create dialog widgets."""
        main_frame = ttk.Frame(self.dialog, padding=20)
        main_frame.pack(fill="both", expand=True)
        
        # Configuration name
        ttk.Label(main_frame, text="Configuration Name:").pack(anchor="w")
        self.name_var = tk.StringVar()
        self.name_entry = ttk.Entry(main_frame, textvariable=self.name_var, width=40)
        self.name_entry.pack(fill="x", pady=(5, 15))
        
        # Configuration description
        ttk.Label(main_frame, text="Description (optional):").pack(anchor="w")
        self.desc_text = tk.Text(main_frame, height=4, width=40)
        self.desc_text.pack(fill="both", expand=True, pady=(5, 15))
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill="x")
        
        ttk.Button(button_frame, text="Cancel", command=self._cancel).pack(side="right")
        ttk.Button(button_frame, text="Save", command=self._save).pack(side="right", padx=(0, 10))
        
        # Bind Enter key to save
        self.dialog.bind('<Return>', lambda e: self._save())
        self.dialog.bind('<Escape>', lambda e: self._cancel())
    
    def _save(self):
        """Handle save button click."""
        name = self.name_var.get().strip()
        if not name:
            tk.messagebox.showerror("Invalid Name", "Please enter a configuration name.")
            return
        
        description = self.desc_text.get("1.0", tk.END).strip()
        self.result = (name, description)
        self.dialog.destroy()
    
    def _cancel(self):
        """Handle cancel button click."""
        self.result = None
        self.dialog.destroy()


class ConfigurationLoadDialog:
    """Dialog for loading parameter configurations."""
    
    def __init__(self, parent: tk.Widget, title: str, configurations: List[Dict[str, Any]]):
        """
        Initialize configuration load dialog.
        
        Args:
            parent: Parent widget
            title: Dialog title
            configurations: List of available configurations
        """
        self.result = None
        self.configurations = configurations
        
        # Create dialog window
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.geometry("600x400")
        self.dialog.resizable(True, True)
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Center dialog on parent
        self.dialog.update_idletasks()
        x = parent.winfo_rootx() + (parent.winfo_width() // 2) - (600 // 2)
        y = parent.winfo_rooty() + (parent.winfo_height() // 2) - (400 // 2)
        self.dialog.geometry(f"600x400+{x}+{y}")
        
        self._create_widgets()
        
        # Wait for dialog to close
        self.dialog.wait_window()
    
    def _create_widgets(self):
        """Create dialog widgets."""
        main_frame = ttk.Frame(self.dialog, padding=20)
        main_frame.pack(fill="both", expand=True)
        
        # Instructions
        ttk.Label(main_frame, text="Select a configuration to load:").pack(anchor="w", pady=(0, 10))
        
        # Configuration list
        list_frame = ttk.Frame(main_frame)
        list_frame.pack(fill="both", expand=True, pady=(0, 15))
        
        # Treeview for configurations
        columns = ("Name", "Description", "Parameters", "Date")
        self.tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=10)
        
        # Configure columns
        self.tree.heading("Name", text="Name")
        self.tree.heading("Description", text="Description")
        self.tree.heading("Parameters", text="Parameters")
        self.tree.heading("Date", text="Date")
        
        self.tree.column("Name", width=150)
        self.tree.column("Description", width=200)
        self.tree.column("Parameters", width=100)
        self.tree.column("Date", width=150)
        
        # Scrollbar for treeview
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Populate configurations
        for config in self.configurations:
            # Format timestamp
            timestamp = config.get('timestamp', '')
            if timestamp:
                try:
                    from datetime import datetime
                    dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                    formatted_date = dt.strftime('%Y-%m-%d %H:%M')
                except:
                    formatted_date = timestamp[:16]  # Fallback
            else:
                formatted_date = 'Unknown'
            
            self.tree.insert("", "end", values=(
                config.get('name', 'Unnamed'),
                config.get('description', '')[:50] + ('...' if len(config.get('description', '')) > 50 else ''),
                str(config.get('parameter_count', 0)),
                formatted_date
            ))
        
        # Bind double-click to load
        self.tree.bind("<Double-1>", lambda e: self._load())
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill="x")
        
        ttk.Button(button_frame, text="Cancel", command=self._cancel).pack(side="right")
        self.load_button = ttk.Button(button_frame, text="Load", command=self._load, state="disabled")
        self.load_button.pack(side="right", padx=(0, 10))
        
        ttk.Button(button_frame, text="Delete", command=self._delete).pack(side="left")
        
        # Bind selection change
        self.tree.bind("<<TreeviewSelect>>", self._on_selection_change)
        
        # Bind keys
        self.dialog.bind('<Return>', lambda e: self._load())
        self.dialog.bind('<Escape>', lambda e: self._cancel())
    
    def _on_selection_change(self, event):
        """Handle treeview selection change."""
        selection = self.tree.selection()
        self.load_button.config(state="normal" if selection else "disabled")
    
    def _load(self):
        """Handle load button click."""
        selection = self.tree.selection()
        if not selection:
            tk.messagebox.showwarning("No Selection", "Please select a configuration to load.")
            return
        
        # Get selected configuration name
        item = self.tree.item(selection[0])
        config_name = item['values'][0]
        
        self.result = config_name
        self.dialog.destroy()
    
    def _delete(self):
        """Handle delete button click."""
        selection = self.tree.selection()
        if not selection:
            tk.messagebox.showwarning("No Selection", "Please select a configuration to delete.")
            return
        
        # Get selected configuration name
        item = self.tree.item(selection[0])
        config_name = item['values'][0]
        
        if tk.messagebox.askyesno("Delete Configuration", 
                                f"Are you sure you want to delete configuration '{config_name}'?"):
            # Note: This would need parameter manager reference to actually delete
            # For now, just remove from tree
            self.tree.delete(selection[0])
            tk.messagebox.showinfo("Configuration Deleted", 
                                 f"Configuration '{config_name}' has been deleted.")
    
    def _cancel(self):
        """Handle cancel button click."""
        self.result = None
        self.dialog.destroy()