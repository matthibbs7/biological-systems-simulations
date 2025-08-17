"""
Unit tests for the simulation execution engine.
"""
import unittest
import time
import threading
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from engine.simulation_engine import (
    SimulationEngine, SimulationManager, SimulationStatus, SimulationProgress
)
from models.base import BiologicalModel, SimulationResult, ValidationResult, Parameter, ParameterType


class MockBiologicalModel(BiologicalModel):
    """Mock biological model for testing."""
    
    def __init__(self, name="Test Model", should_fail=False, execution_time=0.1):
        self.name = name
        self.should_fail = should_fail
        self.execution_time = execution_time
        self.progress_calls = []
    
    def get_name(self) -> str:
        return self.name
    
    def get_description(self) -> str:
        return f"Mock model: {self.name}"
    
    def get_parameters(self):
        return [
            Parameter(
                name="test_param",
                description="Test parameter",
                parameter_type=ParameterType.FLOAT,
                default_value=1.0,
                min_value=0.0,
                max_value=10.0
            )
        ]
    
    def validate_parameters(self, params):
        if "test_param" not in params:
            return ValidationResult(False, ["Missing test_param"], [])
        if params["test_param"] < 0:
            return ValidationResult(False, ["test_param must be positive"], [])
        return ValidationResult(True, [], [])
    
    def run_simulation(self, params, progress_callback=None):
        start_time = datetime.now()
        
        if self.should_fail:
            # Give a small delay to ensure the thread starts properly
            time.sleep(0.01)
            raise ValueError("Mock simulation failure")
        
        # Simulate progress updates
        if progress_callback:
            for i in range(5):
                progress = i / 4.0
                self.progress_calls.append(progress)
                progress_callback(progress)
                time.sleep(self.execution_time / 5)
        else:
            time.sleep(self.execution_time)
        
        execution_time = (datetime.now() - start_time).total_seconds()
        
        return SimulationResult(
            model_name=self.name,
            parameters=params,
            timestamp=start_time,
            execution_time=execution_time,
            data={"time": [0, 1, 2], "value": [1, 2, 3]},
            metadata={"test": True},
            success=True
        )


class TestSimulationProgress(unittest.TestCase):
    """Test SimulationProgress class."""
    
    def test_progress_percentage(self):
        """Test progress percentage calculation."""
        progress = SimulationProgress(0.75, SimulationStatus.RUNNING, "Running", 10.0)
        self.assertEqual(progress.get_progress_percentage(), 75)
        
        progress = SimulationProgress(0.0, SimulationStatus.IDLE, "Idle", 0.0)
        self.assertEqual(progress.get_progress_percentage(), 0)
        
        progress = SimulationProgress(1.0, SimulationStatus.COMPLETED, "Done", 20.0)
        self.assertEqual(progress.get_progress_percentage(), 100)
    
    def test_remaining_time(self):
        """Test remaining time calculation."""
        # With estimated total time
        progress = SimulationProgress(0.5, SimulationStatus.RUNNING, "Running", 10.0, 20.0)
        self.assertEqual(progress.get_remaining_time(), 10.0)
        
        # No estimated time
        progress = SimulationProgress(0.5, SimulationStatus.RUNNING, "Running", 10.0)
        self.assertIsNone(progress.get_remaining_time())
        
        # Zero progress
        progress = SimulationProgress(0.0, SimulationStatus.RUNNING, "Running", 5.0, 20.0)
        self.assertIsNone(progress.get_remaining_time())


class TestSimulationEngine(unittest.TestCase):
    """Test SimulationEngine class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.engine = SimulationEngine()
        self.mock_model = MockBiologicalModel()
        self.test_params = {"test_param": 5.0}
    
    def test_initial_state(self):
        """Test initial engine state."""
        status = self.engine.get_simulation_status()
        self.assertEqual(status.status, SimulationStatus.IDLE)
        self.assertEqual(status.progress, 0.0)
        self.assertFalse(self.engine.is_running())
        self.assertIsNone(self.engine.get_result())
        self.assertIsNone(self.engine.get_error())
    
    def test_successful_simulation(self):
        """Test successful simulation execution."""
        progress_updates = []
        
        def progress_callback(progress):
            progress_updates.append(progress)
        
        # Start simulation
        success = self.engine.execute_simulation(
            self.mock_model, self.test_params, progress_callback
        )
        self.assertTrue(success)
        self.assertTrue(self.engine.is_running())
        
        # Wait for completion
        self.assertTrue(self.engine.wait_for_completion(timeout=5.0))
        
        # Check final state
        self.assertFalse(self.engine.is_running())
        status = self.engine.get_simulation_status()
        self.assertEqual(status.status, SimulationStatus.COMPLETED)
        self.assertEqual(status.progress, 1.0)
        
        # Check result
        result = self.engine.get_result()
        self.assertIsNotNone(result)
        self.assertTrue(result.success)
        self.assertEqual(result.model_name, "Test Model")
        self.assertEqual(result.parameters, self.test_params)
        
        # Check progress updates were received
        self.assertGreater(len(progress_updates), 0)
        self.assertEqual(progress_updates[-1].status, SimulationStatus.COMPLETED)
    
    def test_failed_simulation(self):
        """Test simulation failure handling."""
        failing_model = MockBiologicalModel(should_fail=True)
        
        # Start simulation
        success = self.engine.execute_simulation(failing_model, self.test_params)
        self.assertTrue(success)
        
        # Wait for completion
        self.assertTrue(self.engine.wait_for_completion(timeout=5.0))
        
        # Check final state
        status = self.engine.get_simulation_status()
        self.assertEqual(status.status, SimulationStatus.FAILED)
        
        # Check error
        error = self.engine.get_error()
        self.assertIsNotNone(error)
        self.assertIn("Mock simulation failure", str(error))
    
    def test_parameter_validation_failure(self):
        """Test parameter validation failure."""
        invalid_params = {"test_param": -1.0}  # Negative value should fail
        
        # Start simulation
        success = self.engine.execute_simulation(self.mock_model, invalid_params)
        self.assertTrue(success)
        
        # Wait for completion
        self.assertTrue(self.engine.wait_for_completion(timeout=5.0))
        
        # Check final state
        status = self.engine.get_simulation_status()
        self.assertEqual(status.status, SimulationStatus.FAILED)
        
        # Check error
        error = self.engine.get_error()
        self.assertIsNotNone(error)
        self.assertIn("Parameter validation failed", str(error))
    
    def test_simulation_cancellation(self):
        """Test simulation cancellation."""
        slow_model = MockBiologicalModel(execution_time=1.0)  # Slow simulation
        
        # Start simulation
        success = self.engine.execute_simulation(slow_model, self.test_params)
        self.assertTrue(success)
        
        # Give the thread a moment to start
        time.sleep(0.05)
        self.assertTrue(self.engine.is_running())
        
        # Cancel after a short delay
        cancel_success = self.engine.cancel_simulation()
        self.assertTrue(cancel_success)
        
        # Wait for completion
        self.assertTrue(self.engine.wait_for_completion(timeout=5.0))
        
        # Check final state
        status = self.engine.get_simulation_status()
        self.assertEqual(status.status, SimulationStatus.CANCELLED)
        self.assertFalse(self.engine.is_running())
    
    def test_concurrent_simulation_prevention(self):
        """Test that concurrent simulations are prevented."""
        slow_model = MockBiologicalModel(execution_time=1.0)
        
        # Start first simulation
        success1 = self.engine.execute_simulation(slow_model, self.test_params)
        self.assertTrue(success1)
        
        # Give the thread a moment to start
        time.sleep(0.05)
        self.assertTrue(self.engine.is_running())
        
        # Try to start second simulation
        success2 = self.engine.execute_simulation(slow_model, self.test_params)
        self.assertFalse(success2)  # Should fail
        
        # Cancel first simulation
        self.engine.cancel_simulation()
        self.engine.wait_for_completion(timeout=5.0)
    
    def test_progress_tracking(self):
        """Test progress tracking functionality."""
        progress_updates = []
        
        def progress_callback(progress):
            progress_updates.append((progress.progress, progress.status))
        
        # Use a slower model to ensure progress updates are captured
        slow_model = MockBiologicalModel(execution_time=0.5)
        
        # Start simulation
        self.engine.execute_simulation(slow_model, self.test_params, progress_callback)
        self.engine.wait_for_completion(timeout=5.0)
        
        # Check progress updates
        self.assertGreater(len(progress_updates), 0)
        
        # Check that progress generally increases
        progresses = [p[0] for p in progress_updates]
        self.assertGreaterEqual(progresses[-1], progresses[0])
        
        # Check final status
        final_status = progress_updates[-1][1]
        self.assertEqual(final_status, SimulationStatus.COMPLETED)
    
    def test_status_messages(self):
        """Test status message generation."""
        # Initial state
        status = self.engine.get_simulation_status()
        self.assertIn("Ready", status.message)
        
        # Start and complete simulation
        self.engine.execute_simulation(self.mock_model, self.test_params)
        self.engine.wait_for_completion(timeout=5.0)
        
        # Final state
        status = self.engine.get_simulation_status()
        self.assertIn("completed successfully", status.message)
    
    def test_time_estimation(self):
        """Test execution time estimation."""
        progress_updates = []
        
        def progress_callback(progress):
            progress_updates.append(progress)
        
        # Use a model with known execution time
        timed_model = MockBiologicalModel(execution_time=0.5)
        
        self.engine.execute_simulation(timed_model, self.test_params, progress_callback)
        self.engine.wait_for_completion(timeout=5.0)
        
        # Check that some progress updates had time estimates
        estimates = [p.estimated_total_time for p in progress_updates if p.estimated_total_time]
        self.assertGreater(len(estimates), 0)


class TestSimulationManager(unittest.TestCase):
    """Test SimulationManager class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.manager = SimulationManager()
        self.mock_model = MockBiologicalModel()
        self.test_params = {"test_param": 5.0}
    
    def test_synchronous_simulation(self):
        """Test synchronous simulation execution."""
        result = self.manager.run_simulation_sync(self.mock_model, self.test_params)
        
        self.assertIsNotNone(result)
        self.assertTrue(result.success)
        self.assertEqual(result.model_name, "Test Model")
        
        # Check history
        history = self.manager.get_simulation_history()
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0], result)
        
        # Check last result
        last_result = self.manager.get_last_result()
        self.assertEqual(last_result, result)
    
    def test_asynchronous_simulation(self):
        """Test asynchronous simulation execution."""
        success = self.manager.run_simulation_async(self.mock_model, self.test_params)
        self.assertTrue(success)
        self.assertTrue(self.manager.is_simulation_running())
        
        # Wait for completion
        while self.manager.is_simulation_running():
            time.sleep(0.01)
        
        status = self.manager.get_current_status()
        self.assertEqual(status.status, SimulationStatus.COMPLETED)
    
    def test_synchronous_simulation_failure(self):
        """Test synchronous simulation failure handling."""
        failing_model = MockBiologicalModel(should_fail=True)
        
        with self.assertRaises(RuntimeError):
            self.manager.run_simulation_sync(failing_model, self.test_params)
    
    def test_synchronous_simulation_timeout(self):
        """Test synchronous simulation timeout."""
        slow_model = MockBiologicalModel(execution_time=2.0)
        
        with self.assertRaises(RuntimeError) as context:
            self.manager.run_simulation_sync(slow_model, self.test_params, timeout=0.1)
        
        self.assertIn("timed out", str(context.exception))
    
    def test_simulation_history_management(self):
        """Test simulation history management."""
        # Run multiple simulations
        for i in range(3):
            model = MockBiologicalModel(name=f"Model {i}")
            self.manager.run_simulation_sync(model, self.test_params)
        
        # Check history
        history = self.manager.get_simulation_history()
        self.assertEqual(len(history), 3)
        
        # Check model names
        names = [result.model_name for result in history]
        self.assertEqual(names, ["Model 0", "Model 1", "Model 2"])
        
        # Clear history
        self.manager.clear_simulation_history()
        history = self.manager.get_simulation_history()
        self.assertEqual(len(history), 0)
        self.assertIsNone(self.manager.get_last_result())
    
    def test_cancellation(self):
        """Test simulation cancellation through manager."""
        slow_model = MockBiologicalModel(execution_time=2.0)
        
        # Start async simulation
        success = self.manager.run_simulation_async(slow_model, self.test_params)
        self.assertTrue(success)
        
        # Cancel
        time.sleep(0.1)
        cancel_success = self.manager.cancel_current_simulation()
        self.assertTrue(cancel_success)
        
        # Wait for completion
        while self.manager.is_simulation_running():
            time.sleep(0.01)
        
        status = self.manager.get_current_status()
        self.assertEqual(status.status, SimulationStatus.CANCELLED)
    
    def test_progress_callback_with_manager(self):
        """Test progress callbacks through manager."""
        progress_updates = []
        
        def progress_callback(progress):
            progress_updates.append(progress)
        
        result = self.manager.run_simulation_sync(
            self.mock_model, self.test_params, progress_callback
        )
        
        self.assertTrue(result.success)
        self.assertGreater(len(progress_updates), 0)
        self.assertEqual(progress_updates[-1].status, SimulationStatus.COMPLETED)


class TestSimulationEngineErrorHandling(unittest.TestCase):
    """Test error handling and recovery mechanisms."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.engine = SimulationEngine()
    
    def test_invalid_model_parameters(self):
        """Test handling of invalid model parameters."""
        mock_model = MockBiologicalModel()
        invalid_params = {}  # Missing required parameter
        
        success = self.engine.execute_simulation(mock_model, invalid_params)
        self.assertTrue(success)
        
        self.engine.wait_for_completion(timeout=5.0)
        
        status = self.engine.get_simulation_status()
        self.assertEqual(status.status, SimulationStatus.FAILED)
        
        error = self.engine.get_error()
        self.assertIsNotNone(error)
        self.assertIn("validation failed", str(error))
    
    def test_progress_callback_exception(self):
        """Test handling of exceptions in progress callbacks."""
        def failing_callback(progress):
            raise ValueError("Callback error")
        
        mock_model = MockBiologicalModel()
        test_params = {"test_param": 5.0}
        
        # Should not crash even with failing callback
        success = self.engine.execute_simulation(mock_model, test_params, failing_callback)
        self.assertTrue(success)
        
        self.engine.wait_for_completion(timeout=5.0)
        
        # Simulation should still complete successfully
        status = self.engine.get_simulation_status()
        self.assertEqual(status.status, SimulationStatus.COMPLETED)
    
    def test_model_exception_during_simulation(self):
        """Test handling of exceptions during model execution."""
        class ExceptionModel(MockBiologicalModel):
            def run_simulation(self, params, progress_callback=None):
                if progress_callback:
                    progress_callback(0.5)
                raise RuntimeError("Model execution error")
        
        exception_model = ExceptionModel()
        test_params = {"test_param": 5.0}
        
        success = self.engine.execute_simulation(exception_model, test_params)
        self.assertTrue(success)
        
        self.engine.wait_for_completion(timeout=5.0)
        
        status = self.engine.get_simulation_status()
        self.assertEqual(status.status, SimulationStatus.FAILED)
        
        error = self.engine.get_error()
        self.assertIsNotNone(error)
        self.assertIn("Model execution error", str(error))


if __name__ == '__main__':
    unittest.main()