"""
Simulation execution engine with progress tracking and cancellation support.
"""
import threading
import time
from datetime import datetime
from enum import Enum
from typing import Dict, Any, Optional, Callable, List
from dataclasses import dataclass
import logging

from models.base import BiologicalModel, SimulationResult, ValidationResult


class SimulationStatus(Enum):
    """Enumeration of simulation execution states."""
    IDLE = "idle"
    VALIDATING = "validating"
    RUNNING = "running"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"


@dataclass
class SimulationProgress:
    """Progress information for a running simulation."""
    progress: float  # 0.0 to 1.0
    status: SimulationStatus
    message: str
    elapsed_time: float
    estimated_total_time: Optional[float] = None
    
    def get_progress_percentage(self) -> int:
        """Get progress as percentage (0-100)."""
        return int(self.progress * 100)
    
    def get_remaining_time(self) -> Optional[float]:
        """Get estimated remaining time in seconds."""
        if self.estimated_total_time and self.progress > 0:
            return max(0, self.estimated_total_time - self.elapsed_time)
        return None


class SimulationEngine:
    """
    Asynchronous simulation execution engine with progress tracking and cancellation support.
    
    This engine manages the lifecycle of biological simulations, providing:
    - Asynchronous execution using threading
    - Progress callbacks with cancellation support
    - Error handling and recovery mechanisms
    - Simulation status tracking
    """
    
    def __init__(self):
        """Initialize the simulation engine."""
        self._current_simulation: Optional[threading.Thread] = None
        self._cancel_event: Optional[threading.Event] = None
        self._status: SimulationStatus = SimulationStatus.IDLE
        self._progress: float = 0.0
        self._start_time: Optional[datetime] = None
        self._result: Optional[SimulationResult] = None
        self._error: Optional[Exception] = None
        self._progress_callback: Optional[Callable[[SimulationProgress], None]] = None
        self._lock = threading.Lock()
        
        # Setup logging
        self._logger = logging.getLogger(__name__)
        if not self._logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            self._logger.addHandler(handler)
            self._logger.setLevel(logging.INFO)
    
    def execute_simulation(self, 
                          model: BiologicalModel, 
                          params: Dict[str, Any],
                          progress_callback: Optional[Callable[[SimulationProgress], None]] = None) -> bool:
        """
        Start asynchronous simulation execution.
        
        Args:
            model: The biological model to simulate
            params: Parameters for the simulation
            progress_callback: Optional callback for progress updates
            
        Returns:
            True if simulation started successfully, False if already running
            
        Raises:
            ValueError: If model or parameters are invalid
        """
        with self._lock:
            if self._status == SimulationStatus.RUNNING:
                self._logger.warning("Simulation already running")
                return False
            
            # Reset state
            self._status = SimulationStatus.RUNNING  # Set to running immediately
            self._progress = 0.0
            self._result = None
            self._error = None
            self._progress_callback = progress_callback
            
            # Create cancellation event
            self._cancel_event = threading.Event()
            
            # Start simulation thread
            self._current_simulation = threading.Thread(
                target=self._run_simulation_thread,
                args=(model, params),
                daemon=True
            )
            self._current_simulation.start()
            
            self._logger.info(f"Started simulation: {model.get_name()}")
            return True
    
    def cancel_simulation(self) -> bool:
        """
        Cancel the currently running simulation.
        
        Returns:
            True if cancellation was requested, False if no simulation running
        """
        with self._lock:
            if self._status != SimulationStatus.RUNNING or not self._cancel_event:
                return False
            
            self._cancel_event.set()
            self._logger.info("Simulation cancellation requested")
            return True
    
    def get_simulation_status(self) -> SimulationProgress:
        """
        Get the current simulation status and progress.
        
        Returns:
            SimulationProgress object with current status information
        """
        with self._lock:
            elapsed_time = 0.0
            if self._start_time:
                elapsed_time = (datetime.now() - self._start_time).total_seconds()
            
            # Estimate total time based on progress (simple linear estimation)
            estimated_total_time = None
            if self._progress > 0.1 and elapsed_time > 0:
                estimated_total_time = elapsed_time / self._progress
            
            return SimulationProgress(
                progress=self._progress,
                status=self._status,
                message=self._get_status_message(),
                elapsed_time=elapsed_time,
                estimated_total_time=estimated_total_time
            )
    
    def get_result(self) -> Optional[SimulationResult]:
        """
        Get the result of the last completed simulation.
        
        Returns:
            SimulationResult if simulation completed successfully, None otherwise
        """
        with self._lock:
            return self._result
    
    def get_error(self) -> Optional[Exception]:
        """
        Get the error from the last failed simulation.
        
        Returns:
            Exception if simulation failed, None otherwise
        """
        with self._lock:
            return self._error
    
    def is_running(self) -> bool:
        """
        Check if a simulation is currently running.
        
        Returns:
            True if simulation is running, False otherwise
        """
        with self._lock:
            return self._status == SimulationStatus.RUNNING
    
    def wait_for_completion(self, timeout: Optional[float] = None) -> bool:
        """
        Wait for the current simulation to complete.
        
        Args:
            timeout: Maximum time to wait in seconds (None for no timeout)
            
        Returns:
            True if simulation completed, False if timeout occurred
        """
        if self._current_simulation and self._current_simulation.is_alive():
            self._current_simulation.join(timeout)
            return not self._current_simulation.is_alive()
        return True
    
    def _run_simulation_thread(self, model: BiologicalModel, params: Dict[str, Any]) -> None:
        """
        Main simulation thread function.
        
        Args:
            model: The biological model to simulate
            params: Parameters for the simulation
        """
        try:
            self._start_time = datetime.now()
            self._update_status(SimulationStatus.VALIDATING, 0.0)
            self._logger.debug("Starting parameter validation")
            
            # Validate parameters
            validation_result = model.validate_parameters(params)
            self._logger.debug(f"Validation result: {validation_result.is_valid}")
            if not validation_result.is_valid:
                error_msg = f"Parameter validation failed: {'; '.join(validation_result.errors)}"
                raise ValueError(error_msg)
            
            # Check for cancellation
            if self._cancel_event.is_set():
                self._update_status(SimulationStatus.CANCELLED, 0.0)
                return
            
            self._logger.debug("Starting simulation execution")
            self._update_status(SimulationStatus.RUNNING, 0.1)
            
            # Create progress callback wrapper
            def progress_wrapper(progress: float) -> None:
                if self._cancel_event.is_set():
                    raise InterruptedError("Simulation cancelled")
                
                # Map model progress (0.0-1.0) to overall progress (0.1-0.9)
                overall_progress = 0.1 + (progress * 0.8)
                self._update_status(SimulationStatus.RUNNING, overall_progress)
            
            # Run the simulation
            self._logger.debug("Calling model.run_simulation")
            result = model.run_simulation(params, progress_wrapper)
            self._logger.debug(f"Model simulation completed, success: {result.success}")
            
            # Check for cancellation one more time
            if self._cancel_event.is_set():
                self._logger.debug("Simulation was cancelled after model completion")
                self._update_status(SimulationStatus.CANCELLED, 0.0)
                return
            
            # Store result and update status
            self._logger.debug("Storing result and updating final status")
            with self._lock:
                self._result = result
            
            if result.success:
                self._logger.debug("Updating status to COMPLETED")
                self._update_status(SimulationStatus.COMPLETED, 1.0)
                self._logger.info(f"Simulation completed successfully in {result.execution_time:.2f}s")
            else:
                self._logger.debug("Updating status to FAILED")
                self._update_status(SimulationStatus.FAILED, 0.0)
                with self._lock:
                    self._error = Exception(result.error_message or "Simulation failed")
                self._logger.error(f"Simulation failed: {result.error_message}")
            
            self._logger.debug("Simulation thread ending normally")
        
        except InterruptedError:
            self._update_status(SimulationStatus.CANCELLED, 0.0)
            self._logger.info("Simulation was cancelled")
        
        except Exception as e:
            with self._lock:
                self._error = e
            self._update_status(SimulationStatus.FAILED, 0.0)
            self._logger.error(f"Simulation error: {str(e)}", exc_info=True)
    
    def _update_status(self, status: SimulationStatus, progress: float) -> None:
        """
        Update simulation status and progress.
        
        Args:
            status: New simulation status
            progress: New progress value (0.0 to 1.0)
        """
        with self._lock:
            self._status = status
            self._progress = max(0.0, min(1.0, progress))  # Clamp to [0, 1]
            
            # Call progress callback if provided
            if self._progress_callback:
                try:
                    # Create progress info without calling get_simulation_status to avoid deadlock
                    elapsed_time = 0.0
                    if self._start_time:
                        elapsed_time = (datetime.now() - self._start_time).total_seconds()
                    
                    # Estimate total time based on progress (simple linear estimation)
                    estimated_total_time = None
                    if self._progress > 0.1 and elapsed_time > 0:
                        estimated_total_time = elapsed_time / self._progress
                    
                    progress_info = SimulationProgress(
                        progress=self._progress,
                        status=self._status,
                        message=self._get_status_message(),
                        elapsed_time=elapsed_time,
                        estimated_total_time=estimated_total_time
                    )
                    self._progress_callback(progress_info)
                except Exception as e:
                    self._logger.warning(f"Progress callback error: {str(e)}")
    
    def _get_status_message(self) -> str:
        """
        Get a human-readable status message.
        
        Returns:
            Status message string
        """
        if self._status == SimulationStatus.IDLE:
            return "Ready to start simulation"
        elif self._status == SimulationStatus.VALIDATING:
            return "Validating parameters..."
        elif self._status == SimulationStatus.RUNNING:
            # Use self._progress directly to avoid deadlock
            progress_percentage = int(self._progress * 100)
            return f"Running simulation... {progress_percentage}%"
        elif self._status == SimulationStatus.COMPLETED:
            return "Simulation completed successfully"
        elif self._status == SimulationStatus.CANCELLED:
            return "Simulation was cancelled"
        elif self._status == SimulationStatus.FAILED:
            error_msg = str(self._error) if self._error else "Unknown error"
            return f"Simulation failed: {error_msg}"
        else:
            return "Unknown status"


class SimulationManager:
    """
    High-level manager for simulation execution with additional features.
    
    Provides convenience methods and additional functionality on top of SimulationEngine.
    """
    
    def __init__(self):
        """Initialize the simulation manager."""
        self._engine = SimulationEngine()
        self._simulation_history: List[SimulationResult] = []
        self._max_history_size = 100
    
    def run_simulation_sync(self, 
                           model: BiologicalModel, 
                           params: Dict[str, Any],
                           progress_callback: Optional[Callable[[SimulationProgress], None]] = None,
                           timeout: Optional[float] = None) -> SimulationResult:
        """
        Run a simulation synchronously (blocking).
        
        Args:
            model: The biological model to simulate
            params: Parameters for the simulation
            progress_callback: Optional callback for progress updates
            timeout: Maximum time to wait for completion
            
        Returns:
            SimulationResult object
            
        Raises:
            RuntimeError: If simulation fails or times out
            ValueError: If parameters are invalid
        """
        if not self._engine.execute_simulation(model, params, progress_callback):
            raise RuntimeError("Failed to start simulation - another simulation may be running")
        
        # Wait for completion
        if not self._engine.wait_for_completion(timeout):
            self._engine.cancel_simulation()
            raise RuntimeError(f"Simulation timed out after {timeout} seconds")
        
        # Get result
        result = self._engine.get_result()
        error = self._engine.get_error()
        
        if error:
            raise RuntimeError(f"Simulation failed: {str(error)}")
        
        if not result:
            raise RuntimeError("Simulation completed but no result available")
        
        # Add to history
        self._add_to_history(result)
        
        return result
    
    def run_simulation_async(self, 
                            model: BiologicalModel, 
                            params: Dict[str, Any],
                            progress_callback: Optional[Callable[[SimulationProgress], None]] = None) -> bool:
        """
        Run a simulation asynchronously (non-blocking).
        
        Args:
            model: The biological model to simulate
            params: Parameters for the simulation
            progress_callback: Optional callback for progress updates
            
        Returns:
            True if simulation started successfully, False otherwise
        """
        return self._engine.execute_simulation(model, params, progress_callback)
    
    def cancel_current_simulation(self) -> bool:
        """
        Cancel the currently running simulation.
        
        Returns:
            True if cancellation was requested, False if no simulation running
        """
        return self._engine.cancel_simulation()
    
    def get_current_status(self) -> SimulationProgress:
        """
        Get the current simulation status.
        
        Returns:
            SimulationProgress object
        """
        return self._engine.get_simulation_status()
    
    def is_simulation_running(self) -> bool:
        """
        Check if a simulation is currently running.
        
        Returns:
            True if simulation is running, False otherwise
        """
        return self._engine.is_running()
    
    def get_simulation_history(self) -> List[SimulationResult]:
        """
        Get the history of completed simulations.
        
        Returns:
            List of SimulationResult objects
        """
        return self._simulation_history.copy()
    
    def clear_simulation_history(self) -> None:
        """Clear the simulation history."""
        self._simulation_history.clear()
    
    def get_last_result(self) -> Optional[SimulationResult]:
        """
        Get the result of the last completed simulation.
        
        Returns:
            SimulationResult if available, None otherwise
        """
        # First check if there's a current result from the engine
        current_result = self._engine.get_result()
        if current_result:
            # Add to history if not already there
            if not self._simulation_history or self._simulation_history[-1] != current_result:
                self._add_to_history(current_result)
            return current_result
        
        # Fall back to history
        if self._simulation_history:
            return self._simulation_history[-1]
        return None
    
    def _add_to_history(self, result: SimulationResult) -> None:
        """
        Add a simulation result to the history.
        
        Args:
            result: SimulationResult to add
        """
        self._simulation_history.append(result)
        
        # Limit history size
        if len(self._simulation_history) > self._max_history_size:
            self._simulation_history.pop(0)