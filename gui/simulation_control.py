"""
Simulation control panel with start/stop/cancel buttons, progress tracking, and status display.
"""
import tkinter as tk
from tkinter import ttk, messagebox
from typing import Optional, Callable, Dict, Any
import threading
import time
from datetime import datetime, timedelta

from engine.simulation_engine import SimulationEngine, SimulationManager, SimulationProgress, SimulationStatus
from models.base import BiologicalModel


class SimulationControlPanel:
    """
    Panel for controlling simulation execution with progress tracking and status display.
    
    Provides:
    - Start/stop/cancel buttons
    - Progress bar with time estimation
    - Status updates and error message display
    - Integration with SimulationEngine
    """
    
    def __init__(self, parent: tk.Widget, 
                 on_simulation_complete: Optional[Callable] = None,
                 on_simulation_error: Optional[Callable[[Exception], None]] = None):
        """
        Initialize simulation control panel.
        
        Args:
            parent: Parent widget
            on_simulation_complete: Callback when simulation completes successfully
            on_simulation_error: Callback when simulation encounters an error
        """
        self.parent = parent
        self.on_simulation_complete = on_simulation_complete
        self.on_simulation_error = on_simulation_error
        
        # Simulation state
        self.simulation_manager = SimulationManager()
        self.current_model: Optional[BiologicalModel] = None
        self.current_parameters: Dict[str, Any] = {}
        self.is_simulation_running = False
        
        # Progress tracking
        self.progress_update_thread: Optional[threading.Thread] = None
        self.stop_progress_updates = threading.Event()
        
        # Create UI components
        self._create_ui()
        
        # Initialize UI state
        self._update_ui_state()
    
    def _create_ui(self):
        """Create the simulation control user interface."""
        # Main frame
        self.main_frame = ttk.LabelFrame(self.parent, text="Simulation Control", padding=10)
        self.main_frame.pack(fill="x", padx=5, pady=5)
        
        # Control buttons frame
        button_frame = ttk.Frame(self.main_frame)
        button_frame.pack(fill="x", pady=(0, 10))
        
        # Start simulation button
        self.start_button = ttk.Button(button_frame, text="Start Simulation", 
                                      command=self._start_simulation, state=tk.DISABLED)
        self.start_button.pack(side="left", padx=(0, 5))
        
        # Cancel simulation button
        self.cancel_button = ttk.Button(button_frame, text="Cancel", 
                                       command=self._cancel_simulation, state=tk.DISABLED)
        self.cancel_button.pack(side="left", padx=(0, 5))
        
        # Reset button
        self.reset_button = ttk.Button(button_frame, text="Reset", 
                                      command=self._reset_simulation)
        self.reset_button.pack(side="left")
        
        # Progress section
        progress_frame = ttk.Frame(self.main_frame)
        progress_frame.pack(fill="x", pady=(0, 10))
        
        # Progress bar
        progress_label = ttk.Label(progress_frame, text="Progress:")
        progress_label.pack(anchor="w")
        
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(progress_frame, variable=self.progress_var, 
                                           maximum=100, length=300)
        self.progress_bar.pack(fill="x", pady=(2, 5))
        
        # Progress percentage and time info
        time_frame = ttk.Frame(progress_frame)
        time_frame.pack(fill="x")
        
        self.progress_label = ttk.Label(time_frame, text="0%")
        self.progress_label.pack(side="left")
        
        self.time_label = ttk.Label(time_frame, text="")
        self.time_label.pack(side="right")
        
        # Status section
        status_frame = ttk.Frame(self.main_frame)
        status_frame.pack(fill="x")
        
        status_label = ttk.Label(status_frame, text="Status:")
        status_label.pack(anchor="w")
        
        # Status display with scrollable text
        status_container = ttk.Frame(status_frame)
        status_container.pack(fill="x", pady=(2, 0))
        
        self.status_text = tk.Text(status_container, height=4, wrap=tk.WORD, 
                                  font=("Arial", 9), state=tk.DISABLED)
        status_scrollbar = ttk.Scrollbar(status_container, command=self.status_text.yview)
        self.status_text.config(yscrollcommand=status_scrollbar.set)
        
        self.status_text.pack(side="left", fill="both", expand=True)
        status_scrollbar.pack(side="right", fill="y")
        
        # Initialize status
        self._update_status("Ready to start simulation")
    
    def set_model_and_parameters(self, model: BiologicalModel, parameters: Dict[str, Any]):
        """
        Set the model and parameters for simulation.
        
        Args:
            model: Biological model to simulate
            parameters: Parameters for the simulation
        """
        self.current_model = model
        self.current_parameters = parameters.copy()
        self._update_ui_state()
        
        model_name = model.get_name() if model else "None"
        param_count = len(parameters)
        self._update_status(f"Model: {model_name}, Parameters: {param_count} configured")
    
    def _start_simulation(self):
        """Start the simulation."""
        if not self.current_model or not self.current_parameters:
            messagebox.showerror("Simulation Error", 
                               "No model or parameters configured for simulation.")
            return
        
        if self.is_simulation_running:
            messagebox.showwarning("Simulation Running", 
                                 "A simulation is already running.")
            return
        
        try:
            # Reset progress
            self.progress_var.set(0)
            self.progress_label.config(text="0%")
            self.time_label.config(text="")
            
            # Start simulation asynchronously
            success = self.simulation_manager.run_simulation_async(
                self.current_model, 
                self.current_parameters,
                self._on_progress_update
            )
            
            if success:
                self.is_simulation_running = True
                self._update_ui_state()
                self._start_progress_monitoring()
                self._update_status("Starting simulation...")
            else:
                messagebox.showerror("Simulation Error", 
                                   "Failed to start simulation. Another simulation may be running.")
        
        except Exception as e:
            messagebox.showerror("Simulation Error", f"Failed to start simulation: {str(e)}")
            if self.on_simulation_error:
                self.on_simulation_error(e)
    
    def _cancel_simulation(self):
        """Cancel the running simulation."""
        if not self.is_simulation_running:
            return
        
        if messagebox.askyesno("Cancel Simulation", 
                              "Are you sure you want to cancel the running simulation?"):
            success = self.simulation_manager.cancel_current_simulation()
            if success:
                self._update_status("Cancelling simulation...")
            else:
                messagebox.showwarning("Cancel Failed", 
                                     "Failed to cancel simulation.")
    
    def _reset_simulation(self):
        """Reset simulation state."""
        if self.is_simulation_running:
            if not messagebox.askyesno("Reset Simulation", 
                                     "This will cancel the running simulation. Continue?"):
                return
            self.simulation_manager.cancel_current_simulation()
        
        # Stop progress monitoring
        self._stop_progress_monitoring()
        
        # Reset UI state
        self.is_simulation_running = False
        self.progress_var.set(0)
        self.progress_label.config(text="0%")
        self.time_label.config(text="")
        self._update_ui_state()
        self._update_status("Simulation reset")
    
    def _start_progress_monitoring(self):
        """Start the progress monitoring thread."""
        self._stop_progress_monitoring()  # Stop any existing monitoring
        
        self.stop_progress_updates.clear()
        self.progress_update_thread = threading.Thread(
            target=self._progress_monitor_loop,
            daemon=True
        )
        self.progress_update_thread.start()
    
    def _stop_progress_monitoring(self):
        """Stop the progress monitoring thread."""
        if self.progress_update_thread and self.progress_update_thread.is_alive():
            self.stop_progress_updates.set()
            self.progress_update_thread.join(timeout=1.0)
    
    def _progress_monitor_loop(self):
        """Main loop for progress monitoring thread."""
        while not self.stop_progress_updates.is_set():
            try:
                # Get current simulation status
                status = self.simulation_manager.get_current_status()
                
                # Update UI on main thread (with error handling)
                try:
                    self.parent.after(0, self._update_progress_ui, status)
                except RuntimeError:
                    # Main loop not running, stop monitoring
                    break
                
                # Check if simulation is complete
                if status.status in [SimulationStatus.COMPLETED, SimulationStatus.FAILED, 
                                   SimulationStatus.CANCELLED]:
                    try:
                        self.parent.after(0, self._handle_simulation_completion, status)
                    except RuntimeError:
                        # Main loop not running, handle completion directly
                        self._handle_simulation_completion(status)
                    break
                
                # Wait before next update
                time.sleep(0.1)  # Update every 100ms
                
            except Exception as e:
                # Handle monitoring errors
                try:
                    self.parent.after(0, self._handle_monitoring_error, e)
                except RuntimeError:
                    # Main loop not running, handle error directly
                    self._handle_monitoring_error(e)
                break
    
    def _update_progress_ui(self, status: SimulationProgress):
        """Update progress UI elements (called on main thread)."""
        # Update progress bar
        progress_percentage = status.get_progress_percentage()
        self.progress_var.set(progress_percentage)
        self.progress_label.config(text=f"{progress_percentage}%")
        
        # Update time information
        elapsed_str = self._format_time(status.elapsed_time)
        time_text = f"Elapsed: {elapsed_str}"
        
        remaining_time = status.get_remaining_time()
        if remaining_time is not None:
            remaining_str = self._format_time(remaining_time)
            time_text += f" | Remaining: {remaining_str}"
        
        self.time_label.config(text=time_text)
        
        # Update status message
        self._update_status(status.message)
    
    def _handle_simulation_completion(self, status: SimulationProgress):
        """Handle simulation completion (called on main thread)."""
        self.is_simulation_running = False
        self._stop_progress_monitoring()
        self._update_ui_state()
        
        if status.status == SimulationStatus.COMPLETED:
            # Simulation completed successfully
            self.progress_var.set(100)
            self.progress_label.config(text="100%")
            
            result = self.simulation_manager.get_last_result()
            if result:
                elapsed_str = self._format_time(result.execution_time)
                self._update_status(f"Simulation completed successfully in {elapsed_str}")
                
                if self.on_simulation_complete:
                    self.on_simulation_complete(result)
            else:
                self._update_status("Simulation completed but no result available")
        
        elif status.status == SimulationStatus.FAILED:
            # Simulation failed
            error_msg = status.message
            self._update_status(f"Simulation failed: {error_msg}")
            
            if self.on_simulation_error:
                error = Exception(error_msg)
                self.on_simulation_error(error)
        
        elif status.status == SimulationStatus.CANCELLED:
            # Simulation was cancelled
            self._update_status("Simulation was cancelled by user")
    
    def _handle_monitoring_error(self, error: Exception):
        """Handle errors in progress monitoring (called on main thread)."""
        self.is_simulation_running = False
        self._update_ui_state()
        self._update_status(f"Progress monitoring error: {str(error)}")
        
        if self.on_simulation_error:
            self.on_simulation_error(error)
    
    def _on_progress_update(self, progress: SimulationProgress):
        """Handle progress updates from simulation engine."""
        # This callback is called from the simulation thread
        # The actual UI updates are handled by the progress monitoring thread
        pass
    
    def _update_ui_state(self):
        """Update UI element states based on current simulation state."""
        has_model = self.current_model is not None
        has_params = bool(self.current_parameters)
        can_start = has_model and has_params and not self.is_simulation_running
        
        # Update button states
        self.start_button.config(state=tk.NORMAL if can_start else tk.DISABLED)
        self.cancel_button.config(state=tk.NORMAL if self.is_simulation_running else tk.DISABLED)
        self.reset_button.config(state=tk.NORMAL)
        
        # Update button text based on state
        if self.is_simulation_running:
            self.start_button.config(text="Running...")
        else:
            self.start_button.config(text="Start Simulation")
    
    def _update_status(self, message: str):
        """Update status display with new message."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        status_line = f"[{timestamp}] {message}\n"
        
        # Enable text widget for editing
        self.status_text.config(state=tk.NORMAL)
        
        # Add new status line
        self.status_text.insert(tk.END, status_line)
        
        # Scroll to bottom
        self.status_text.see(tk.END)
        
        # Limit text length to prevent memory issues
        lines = self.status_text.get("1.0", tk.END).split('\n')
        if len(lines) > 100:  # Keep last 100 lines
            self.status_text.delete("1.0", f"{len(lines) - 100}.0")
        
        # Disable text widget
        self.status_text.config(state=tk.DISABLED)
    
    def _format_time(self, seconds: float) -> str:
        """Format time duration in human-readable format."""
        if seconds < 60:
            return f"{seconds:.1f}s"
        elif seconds < 3600:
            minutes = int(seconds // 60)
            secs = int(seconds % 60)
            return f"{minutes}m {secs}s"
        else:
            hours = int(seconds // 3600)
            minutes = int((seconds % 3600) // 60)
            return f"{hours}h {minutes}m"
    
    def get_simulation_history(self):
        """Get the simulation history from the manager."""
        return self.simulation_manager.get_simulation_history()
    
    def clear_simulation_history(self):
        """Clear the simulation history."""
        self.simulation_manager.clear_simulation_history()
        self._update_status("Simulation history cleared")
    
    def is_ready_for_simulation(self) -> bool:
        """Check if the panel is ready to start a simulation."""
        return (self.current_model is not None and 
                bool(self.current_parameters) and 
                not self.is_simulation_running)
    
    def get_current_model(self) -> Optional[BiologicalModel]:
        """Get the currently configured model."""
        return self.current_model
    
    def get_current_parameters(self) -> Dict[str, Any]:
        """Get the currently configured parameters."""
        return self.current_parameters.copy()