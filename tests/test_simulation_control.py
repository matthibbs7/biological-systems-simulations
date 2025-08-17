"""
Integration tests for simulation control workflows.
"""
import unittest
import tkinter as tk
from tkinter import ttk
import threading
import time
from unittest.mock import Mock, patch, MagicMock

from gui.simulation_control import SimulationControlPanel
from models.base import BiologicalModel, Parameter, ParameterType, SimulationResult, ValidationResult
from engine.simulation_engine import SimulationStatus, SimulationProgress


class MockBiologicalModel(BiologicalModel):
    """Mock biological model for testing."""
    
    def __init__(self, name="Test Model", simulate_duration=0.1, should_fail=False):
        self.name = name
        self.simulate_duration = simulate_duration
        self.should_fail = should_fail
    
    def get_name(self) -> str:
        return self.name
    
    def get_description(self) -> str:
        return f"Mock model: {self.name}"
    
    def get_parameters(self):
        return [
            Parameter("test_param", "Test parameter", ParameterType.FLOAT, 1.0, 0.0, 10.0)
        ]
    
    def validate_parameters(self, params):
        if "test_param" in params and isinstance(params["test_param"], (int, float)):
            return ValidationResult(True, [], [])
        return ValidationResult(False, ["Invalid test_param"], [])
    
    def run_simulation(self, params, progress_callback=None):
        """Simulate a biological process with progress updates."""
        import numpy as np
        
        if self.should_fail:
            return SimulationResult(
                model_name=self.name,
                parameters=params,
                execution_time=0.0,
                data={},
                success=False,
                error_message="Simulated failure"
            )
        
        # Simulate progress updates
        steps = 10
        for i in range(steps + 1):
            if progress_callback:
                progress_callback(i / steps)
            time.sleep(self.simulate_duration / steps)
        
        # Generate mock result data
        t = np.linspace(0, 10, 100)
        y = np.sin(t) * params.get("test_param", 1.0)
        
        return SimulationResult(
            model_name=self.name,
            parameters=params,
            execution_time=self.simulate_duration,
            data={"time": t, "value": y},
            success=True
        )


class TestSimulationControlPanel(unittest.TestCase):
    """Test cases for SimulationControlPanel."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.root = tk.Tk()
        self.root.withdraw()  # Hide the window during testing
        
        # Create test callbacks
        self.completion_callback = Mock()
        self.error_callback = Mock()
        
        # Create simulation control panel
        self.panel = SimulationControlPanel(
            self.root,
            on_simulation_complete=self.completion_callback,
            on_simulation_error=self.error_callback
        )
        
        # Create mock model and parameters
        self.mock_model = MockBiologicalModel()
        self.test_parameters = {"test_param": 2.5}
    
    def tearDown(self):
        """Clean up test fixtures."""
        # Cancel any running simulations
        if self.panel.is_simulation_running:
            self.panel._cancel_simulation()
            time.sleep(0.2)  # Allow time for cancellation
        
        self.root.destroy()
    
    def test_initial_state(self):
        """Test initial panel state."""
        # Check initial UI state
        self.assertEqual(self.panel.start_button['state'], 'disabled')
        self.assertEqual(self.panel.cancel_button['state'], 'disabled')
        self.assertEqual(self.panel.reset_button['state'], 'normal')
        
        # Check initial values
        self.assertEqual(self.panel.progress_var.get(), 0)
        self.assertEqual(self.panel.progress_label['text'], '0%')
        self.assertEqual(self.panel.time_label['text'], '')
        
        # Check simulation state
        self.assertFalse(self.panel.is_simulation_running)
        self.assertIsNone(self.panel.current_model)
        self.assertEqual(self.panel.current_parameters, {})
    
    def test_set_model_and_parameters(self):
        """Test setting model and parameters."""
        # Set model and parameters
        self.panel.set_model_and_parameters(self.mock_model, self.test_parameters)
        
        # Check state updates
        self.assertEqual(self.panel.current_model, self.mock_model)
        self.assertEqual(self.panel.current_parameters, self.test_parameters)
        
        # Check UI state - start button should be enabled
        self.assertEqual(self.panel.start_button['state'], 'normal')
        self.assertEqual(self.panel.cancel_button['state'], 'disabled')
        
        # Check status was updated
        status_text = self.panel.status_text.get("1.0", tk.END)
        self.assertIn("Test Model", status_text)
        self.assertIn("Parameters: 1 configured", status_text)
    
    def test_start_simulation_without_model(self):
        """Test starting simulation without model configured."""
        with patch('tkinter.messagebox.showerror') as mock_error:
            self.panel._start_simulation()
            mock_error.assert_called_once()
            
        # Should not start simulation
        self.assertFalse(self.panel.is_simulation_running)
    
    def test_successful_simulation_workflow(self):
        """Test complete successful simulation workflow."""
        # Set up model and parameters
        self.panel.set_model_and_parameters(self.mock_model, self.test_parameters)
        
        # Start simulation
        self.panel._start_simulation()
        
        # Check simulation started
        self.assertTrue(self.panel.is_simulation_running)
        self.assertEqual(self.panel.start_button['state'], 'disabled')
        self.assertEqual(self.panel.cancel_button['state'], 'normal')
        
        # Wait for simulation to complete
        start_time = time.time()
        while self.panel.is_simulation_running and (time.time() - start_time) < 5.0:
            self.root.update()
            time.sleep(0.01)
        
        # Check simulation completed
        self.assertFalse(self.panel.is_simulation_running)
        self.assertEqual(self.panel.start_button['state'], 'normal')
        self.assertEqual(self.panel.cancel_button['state'], 'disabled')
        
        # Check progress bar reached 100%
        self.assertEqual(self.panel.progress_var.get(), 100)
        self.assertEqual(self.panel.progress_label['text'], '100%')
        
        # Check completion callback was called
        self.completion_callback.assert_called_once()
        
        # Check status indicates success
        status_text = self.panel.status_text.get("1.0", tk.END)
        self.assertIn("completed successfully", status_text)
    
    def test_simulation_cancellation(self):
        """Test simulation cancellation workflow."""
        # Use a longer-running simulation
        long_model = MockBiologicalModel(simulate_duration=2.0)
        self.panel.set_model_and_parameters(long_model, self.test_parameters)
        
        # Start simulation
        self.panel._start_simulation()
        self.assertTrue(self.panel.is_simulation_running)
        
        # Wait a bit then cancel
        time.sleep(0.1)
        
        with patch('tkinter.messagebox.askyesno', return_value=True):
            self.panel._cancel_simulation()
        
        # Wait for cancellation to complete
        start_time = time.time()
        while self.panel.is_simulation_running and (time.time() - start_time) < 2.0:
            self.root.update()
            time.sleep(0.01)
        
        # Check simulation was cancelled
        self.assertFalse(self.panel.is_simulation_running)
        
        # Check status indicates cancellation
        status_text = self.panel.status_text.get("1.0", tk.END)
        self.assertIn("cancel", status_text.lower())
    
    def test_simulation_failure_handling(self):
        """Test handling of simulation failures."""
        # Use a model that will fail
        failing_model = MockBiologicalModel(should_fail=True)
        self.panel.set_model_and_parameters(failing_model, self.test_parameters)
        
        # Start simulation
        self.panel._start_simulation()
        
        # Wait for simulation to complete/fail
        start_time = time.time()
        while self.panel.is_simulation_running and (time.time() - start_time) < 2.0:
            self.root.update()
            time.sleep(0.01)
        
        # Check simulation failed properly
        self.assertFalse(self.panel.is_simulation_running)
        
        # Check error callback was called
        self.error_callback.assert_called_once()
        
        # Check status indicates failure
        status_text = self.panel.status_text.get("1.0", tk.END)
        self.assertIn("failed", status_text.lower())
    
    def test_reset_simulation(self):
        """Test simulation reset functionality."""
        # Set up and start simulation
        self.panel.set_model_and_parameters(self.mock_model, self.test_parameters)
        self.panel._start_simulation()
        
        # Reset simulation
        with patch('tkinter.messagebox.askyesno', return_value=True):
            self.panel._reset_simulation()
        
        # Check reset state
        self.assertFalse(self.panel.is_simulation_running)
        self.assertEqual(self.panel.progress_var.get(), 0)
        self.assertEqual(self.panel.progress_label['text'], '0%')
        self.assertEqual(self.panel.time_label['text'], '')
        
        # Check status indicates reset
        status_text = self.panel.status_text.get("1.0", tk.END)
        self.assertIn("reset", status_text.lower())
    
    def test_progress_updates(self):
        """Test progress bar and time updates during simulation."""
        # Use a longer simulation to observe progress
        slow_model = MockBiologicalModel(simulate_duration=0.5)
        self.panel.set_model_and_parameters(slow_model, self.test_parameters)
        
        # Start simulation
        self.panel._start_simulation()
        
        # Monitor progress updates
        progress_values = []
        start_time = time.time()
        
        while self.panel.is_simulation_running and (time.time() - start_time) < 2.0:
            self.root.update()
            progress_values.append(self.panel.progress_var.get())
            time.sleep(0.05)
        
        # Check that progress increased over time
        self.assertTrue(len(progress_values) > 1)
        self.assertTrue(max(progress_values) > min(progress_values))
        
        # Check final progress is 100%
        self.assertEqual(self.panel.progress_var.get(), 100)
    
    def test_time_estimation_display(self):
        """Test time estimation and elapsed time display."""
        # Use a simulation with known duration
        timed_model = MockBiologicalModel(simulate_duration=0.3)
        self.panel.set_model_and_parameters(timed_model, self.test_parameters)
        
        # Start simulation
        self.panel._start_simulation()
        
        # Wait for some progress
        time.sleep(0.1)
        self.root.update()
        
        # Check that time information is displayed
        time_text = self.panel.time_label['text']
        if time_text:  # May be empty initially
            self.assertIn("Elapsed:", time_text)
        
        # Wait for completion
        start_time = time.time()
        while self.panel.is_simulation_running and (time.time() - start_time) < 2.0:
            self.root.update()
            time.sleep(0.01)
        
        # Check final time display
        final_time_text = self.panel.time_label['text']
        self.assertIn("Elapsed:", final_time_text)
    
    def test_status_message_updates(self):
        """Test status message updates throughout simulation."""
        self.panel.set_model_and_parameters(self.mock_model, self.test_parameters)
        
        # Check initial status
        initial_status = self.panel.status_text.get("1.0", tk.END)
        self.assertIn("configured", initial_status)
        
        # Start simulation
        self.panel._start_simulation()
        
        # Check starting status
        starting_status = self.panel.status_text.get("1.0", tk.END)
        self.assertIn("Starting", starting_status)
        
        # Wait for completion
        start_time = time.time()
        while self.panel.is_simulation_running and (time.time() - start_time) < 2.0:
            self.root.update()
            time.sleep(0.01)
        
        # Check completion status
        final_status = self.panel.status_text.get("1.0", tk.END)
        self.assertIn("completed successfully", final_status)
    
    def test_simulation_history_management(self):
        """Test simulation history functionality."""
        # Initially no history
        history = self.panel.get_simulation_history()
        self.assertEqual(len(history), 0)
        
        # Run a simulation
        self.panel.set_model_and_parameters(self.mock_model, self.test_parameters)
        self.panel._start_simulation()
        
        # Wait for completion
        start_time = time.time()
        while self.panel.is_simulation_running and (time.time() - start_time) < 2.0:
            self.root.update()
            time.sleep(0.01)
        
        # Check history has one entry
        history = self.panel.get_simulation_history()
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0].model_name, "Test Model")
        
        # Clear history
        self.panel.clear_simulation_history()
        history = self.panel.get_simulation_history()
        self.assertEqual(len(history), 0)
    
    def test_ready_for_simulation_check(self):
        """Test simulation readiness check."""
        # Initially not ready
        self.assertFalse(self.panel.is_ready_for_simulation())
        
        # Set model only
        self.panel.current_model = self.mock_model
        self.assertFalse(self.panel.is_ready_for_simulation())
        
        # Set parameters only
        self.panel.current_model = None
        self.panel.current_parameters = self.test_parameters
        self.assertFalse(self.panel.is_ready_for_simulation())
        
        # Set both model and parameters
        self.panel.current_model = self.mock_model
        self.panel.current_parameters = self.test_parameters
        self.assertTrue(self.panel.is_ready_for_simulation())
        
        # Start simulation - should not be ready
        self.panel.is_simulation_running = True
        self.assertFalse(self.panel.is_ready_for_simulation())
    
    def test_concurrent_simulation_prevention(self):
        """Test prevention of concurrent simulations."""
        self.panel.set_model_and_parameters(self.mock_model, self.test_parameters)
        
        # Start first simulation
        self.panel._start_simulation()
        self.assertTrue(self.panel.is_simulation_running)
        
        # Try to start second simulation
        with patch('tkinter.messagebox.showwarning') as mock_warning:
            self.panel._start_simulation()
            mock_warning.assert_called_once()
        
        # Should still have only one simulation running
        self.assertTrue(self.panel.is_simulation_running)
    
    def test_parameter_validation_integration(self):
        """Test integration with parameter validation."""
        # Test with invalid parameters
        invalid_params = {"test_param": "invalid"}
        self.panel.set_model_and_parameters(self.mock_model, invalid_params)
        
        # Try to start simulation with invalid parameters
        self.panel._start_simulation()
        
        # Should handle validation error gracefully
        # (The actual validation happens in the simulation engine)
        # This test ensures the UI doesn't crash with invalid parameters


class TestSimulationControlIntegration(unittest.TestCase):
    """Integration tests for simulation control with other components."""
    
    def setUp(self):
        """Set up integration test fixtures."""
        self.root = tk.Tk()
        self.root.withdraw()
        
        # Create a more realistic test environment
        self.main_frame = ttk.Frame(self.root)
        self.main_frame.pack(fill="both", expand=True)
        
        self.simulation_results = []
        self.simulation_errors = []
        
        def on_complete(result):
            self.simulation_results.append(result)
        
        def on_error(error):
            self.simulation_errors.append(error)
        
        self.panel = SimulationControlPanel(
            self.main_frame,
            on_simulation_complete=on_complete,
            on_simulation_error=on_error
        )
    
    def tearDown(self):
        """Clean up integration test fixtures."""
        if self.panel.is_simulation_running:
            self.panel._cancel_simulation()
            time.sleep(0.2)
        self.root.destroy()
    
    def test_full_workflow_integration(self):
        """Test complete workflow integration."""
        # Create model with multiple parameters
        model = MockBiologicalModel("Integration Test Model")
        parameters = {"test_param": 3.14}
        
        # Set up simulation
        self.panel.set_model_and_parameters(model, parameters)
        
        # Verify ready state
        self.assertTrue(self.panel.is_ready_for_simulation())
        
        # Start simulation
        self.panel._start_simulation()
        
        # Wait for completion
        start_time = time.time()
        while self.panel.is_simulation_running and (time.time() - start_time) < 3.0:
            self.root.update()
            time.sleep(0.01)
        
        # Verify results
        self.assertEqual(len(self.simulation_results), 1)
        self.assertEqual(len(self.simulation_errors), 0)
        
        result = self.simulation_results[0]
        self.assertEqual(result.model_name, "Integration Test Model")
        self.assertEqual(result.parameters["test_param"], 3.14)
        self.assertTrue(result.success)
    
    def test_error_handling_integration(self):
        """Test error handling integration."""
        # Create failing model
        model = MockBiologicalModel("Failing Model", should_fail=True)
        parameters = {"test_param": 1.0}
        
        # Set up and run simulation
        self.panel.set_model_and_parameters(model, parameters)
        self.panel._start_simulation()
        
        # Wait for completion/failure
        start_time = time.time()
        while self.panel.is_simulation_running and (time.time() - start_time) < 3.0:
            self.root.update()
            time.sleep(0.01)
        
        # Verify error handling
        self.assertEqual(len(self.simulation_results), 0)
        self.assertEqual(len(self.simulation_errors), 1)
        
        # Check error details
        error = self.simulation_errors[0]
        self.assertIsInstance(error, Exception)


if __name__ == '__main__':
    # Run tests with minimal GUI interaction
    unittest.main(verbosity=2)