"""
Base interfaces and classes for biological simulation models.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Callable
import numpy as np


class ParameterType(Enum):
    """Enumeration of supported parameter types."""
    FLOAT = "float"
    INTEGER = "integer"
    BOOLEAN = "boolean"
    CHOICE = "choice"
    RANGE = "range"


@dataclass
class Parameter:
    """Represents a simulation parameter with validation constraints."""
    name: str
    description: str
    parameter_type: ParameterType
    default_value: Any
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    choices: Optional[List[str]] = None
    
    def validate_value(self, value: Any) -> 'ValidationResult':
        """Validate a value against this parameter's constraints."""
        errors = []
        warnings = []
        
        # Type validation
        if self.parameter_type == ParameterType.FLOAT:
            try:
                float_value = float(value)
                if self.min_value is not None and float_value < self.min_value:
                    errors.append(f"Value {float_value} is below minimum {self.min_value}")
                if self.max_value is not None and float_value > self.max_value:
                    errors.append(f"Value {float_value} is above maximum {self.max_value}")
            except (ValueError, TypeError):
                errors.append(f"Value '{value}' cannot be converted to float")
                
        elif self.parameter_type == ParameterType.INTEGER:
            try:
                int_value = int(value)
                if self.min_value is not None and int_value < self.min_value:
                    errors.append(f"Value {int_value} is below minimum {self.min_value}")
                if self.max_value is not None and int_value > self.max_value:
                    errors.append(f"Value {int_value} is above maximum {self.max_value}")
            except (ValueError, TypeError):
                errors.append(f"Value '{value}' cannot be converted to integer")
                
        elif self.parameter_type == ParameterType.BOOLEAN:
            if not isinstance(value, bool) and value not in [0, 1, "true", "false", "True", "False"]:
                errors.append(f"Value '{value}' is not a valid boolean")
                
        elif self.parameter_type == ParameterType.CHOICE:
            if self.choices is None:
                errors.append("No choices defined for choice parameter")
            elif str(value) not in self.choices:
                errors.append(f"Value '{value}' is not in allowed choices: {self.choices}")
                
        elif self.parameter_type == ParameterType.RANGE:
            if not isinstance(value, (list, tuple)) or len(value) != 2:
                errors.append("Range parameter must be a list or tuple of two values")
            else:
                try:
                    min_val, max_val = float(value[0]), float(value[1])
                    if min_val >= max_val:
                        errors.append("Range minimum must be less than maximum")
                    if self.min_value is not None and min_val < self.min_value:
                        errors.append(f"Range minimum {min_val} is below parameter minimum {self.min_value}")
                    if self.max_value is not None and max_val > self.max_value:
                        errors.append(f"Range maximum {max_val} is above parameter maximum {self.max_value}")
                except (ValueError, TypeError):
                    errors.append("Range values must be numeric")
        
        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings
        )
    
    def convert_value(self, value: Any) -> Any:
        """Convert a value to the appropriate type for this parameter."""
        if self.parameter_type == ParameterType.FLOAT:
            return float(value)
        elif self.parameter_type == ParameterType.INTEGER:
            return int(value)
        elif self.parameter_type == ParameterType.BOOLEAN:
            if isinstance(value, bool):
                return value
            elif value in [0, "false", "False"]:
                return False
            elif value in [1, "true", "True"]:
                return True
            else:
                return bool(value)
        elif self.parameter_type == ParameterType.CHOICE:
            return str(value)
        elif self.parameter_type == ParameterType.RANGE:
            if isinstance(value, (list, tuple)) and len(value) == 2:
                return [float(value[0]), float(value[1])]
            else:
                raise ValueError("Range parameter must be a list or tuple of two values")
        else:
            return value


@dataclass
class ValidationResult:
    """Result of parameter validation."""
    is_valid: bool
    errors: List[str]
    warnings: List[str]
    
    def __post_init__(self):
        """Ensure errors and warnings are lists."""
        if self.errors is None:
            self.errors = []
        if self.warnings is None:
            self.warnings = []
    
    def add_error(self, error: str) -> None:
        """Add an error message."""
        self.errors.append(error)
        self.is_valid = False
    
    def add_warning(self, warning: str) -> None:
        """Add a warning message."""
        self.warnings.append(warning)
    
    def merge(self, other: 'ValidationResult') -> 'ValidationResult':
        """Merge another validation result into this one."""
        return ValidationResult(
            is_valid=self.is_valid and other.is_valid,
            errors=self.errors + other.errors,
            warnings=self.warnings + other.warnings
        )
    
    def get_summary(self) -> str:
        """Get a summary of validation results."""
        if self.is_valid:
            if self.warnings:
                return f"Valid with {len(self.warnings)} warning(s)"
            return "Valid"
        else:
            return f"Invalid: {len(self.errors)} error(s), {len(self.warnings)} warning(s)"


@dataclass
class SimulationResult:
    """Contains the results of a biological simulation."""
    model_name: str
    parameters: Dict[str, Any]
    timestamp: datetime
    execution_time: float
    data: Dict[str, np.ndarray]  # time series data
    metadata: Dict[str, Any]
    success: bool
    error_message: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert SimulationResult to dictionary for serialization."""
        return {
            'model_name': self.model_name,
            'parameters': self.parameters,
            'timestamp': self.timestamp.isoformat(),
            'execution_time': self.execution_time,
            'data': {key: array.tolist() for key, array in self.data.items()},
            'metadata': self.metadata,
            'success': self.success,
            'error_message': self.error_message
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SimulationResult':
        """Create SimulationResult from dictionary (deserialization)."""
        return cls(
            model_name=data['model_name'],
            parameters=data['parameters'],
            timestamp=datetime.fromisoformat(data['timestamp']),
            execution_time=data['execution_time'],
            data={key: np.array(array_data) for key, array_data in data['data'].items()},
            metadata=data['metadata'],
            success=data['success'],
            error_message=data.get('error_message')
        )
    
    def get_data_summary(self) -> Dict[str, Any]:
        """Get a summary of the simulation data."""
        summary = {}
        for key, array in self.data.items():
            if len(array) > 0:
                summary[key] = {
                    'length': len(array),
                    'min': float(np.min(array)),
                    'max': float(np.max(array)),
                    'mean': float(np.mean(array)),
                    'std': float(np.std(array))
                }
            else:
                summary[key] = {'length': 0}
        return summary
    
    def get_execution_summary(self) -> str:
        """Get a human-readable summary of the simulation execution."""
        status = "Success" if self.success else "Failed"
        duration = f"{self.execution_time:.2f}s"
        data_points = sum(len(array) for array in self.data.values())
        
        summary = f"Simulation {status} in {duration}"
        if self.success:
            summary += f" - Generated {data_points} data points"
        else:
            summary += f" - Error: {self.error_message}"
        
        return summary


class BiologicalModel(ABC):
    """Abstract base class for all biological simulation models."""
    
    @abstractmethod
    def get_name(self) -> str:
        """Return the name of the biological model."""
        pass
    
    @abstractmethod
    def get_description(self) -> str:
        """Return a description of the biological model."""
        pass
    
    @abstractmethod
    def get_parameters(self) -> List[Parameter]:
        """Return the list of parameters required by this model."""
        pass
    
    @abstractmethod
    def validate_parameters(self, params: Dict[str, Any]) -> ValidationResult:
        """Validate the provided parameters for this model."""
        pass
    
    @abstractmethod
    def run_simulation(self, params: Dict[str, Any], 
                      progress_callback: Optional[Callable[[float], None]] = None) -> SimulationResult:
        """Run the simulation with the provided parameters."""
        pass


class ModelRegistry:
    """Registry for biological simulation models with discovery and instantiation capabilities."""
    
    def __init__(self):
        """Initialize the model registry."""
        self._models: Dict[str, type] = {}
        self._instances: Dict[str, BiologicalModel] = {}
    
    def register_model(self, model_class: type) -> None:
        """Register a biological model class.
        
        Args:
            model_class: A class that inherits from BiologicalModel
            
        Raises:
            ValueError: If the model class is not a subclass of BiologicalModel
            ValueError: If a model with the same name is already registered
        """
        if not issubclass(model_class, BiologicalModel):
            raise ValueError(f"Model class {model_class.__name__} must inherit from BiologicalModel")
        
        # Create a temporary instance to get the model name
        temp_instance = model_class()
        model_name = temp_instance.get_name()
        
        if model_name in self._models:
            raise ValueError(f"Model with name '{model_name}' is already registered")
        
        self._models[model_name] = model_class
    
    def unregister_model(self, model_name: str) -> None:
        """Unregister a biological model.
        
        Args:
            model_name: Name of the model to unregister
            
        Raises:
            KeyError: If the model is not registered
        """
        if model_name not in self._models:
            raise KeyError(f"Model '{model_name}' is not registered")
        
        # Remove from both registries
        del self._models[model_name]
        if model_name in self._instances:
            del self._instances[model_name]
    
    def get_model(self, model_name: str) -> BiologicalModel:
        """Get an instance of a registered biological model.
        
        Args:
            model_name: Name of the model to retrieve
            
        Returns:
            An instance of the requested biological model
            
        Raises:
            KeyError: If the model is not registered
        """
        if model_name not in self._models:
            raise KeyError(f"Model '{model_name}' is not registered")
        
        # Use cached instance if available, otherwise create new one
        if model_name not in self._instances:
            self._instances[model_name] = self._models[model_name]()
        
        return self._instances[model_name]
    
    def get_available_models(self) -> List[str]:
        """Get a list of all registered model names.
        
        Returns:
            List of registered model names
        """
        return list(self._models.keys())
    
    def get_model_info(self, model_name: str) -> Dict[str, Any]:
        """Get information about a registered model.
        
        Args:
            model_name: Name of the model
            
        Returns:
            Dictionary containing model information
            
        Raises:
            KeyError: If the model is not registered
        """
        model = self.get_model(model_name)
        return {
            'name': model.get_name(),
            'description': model.get_description(),
            'parameters': [
                {
                    'name': param.name,
                    'description': param.description,
                    'type': param.parameter_type.value,
                    'default_value': param.default_value,
                    'min_value': param.min_value,
                    'max_value': param.max_value,
                    'choices': param.choices
                }
                for param in model.get_parameters()
            ]
        }
    
    def get_all_models_info(self) -> Dict[str, Dict[str, Any]]:
        """Get information about all registered models.
        
        Returns:
            Dictionary mapping model names to their information
        """
        return {name: self.get_model_info(name) for name in self.get_available_models()}
    
    def clear_registry(self) -> None:
        """Clear all registered models."""
        self._models.clear()
        self._instances.clear()
    
    def is_registered(self, model_name: str) -> bool:
        """Check if a model is registered.
        
        Args:
            model_name: Name of the model to check
            
        Returns:
            True if the model is registered, False otherwise
        """
        return model_name in self._models
    
    def get_registry_size(self) -> int:
        """Get the number of registered models.
        
        Returns:
            Number of registered models
        """
        return len(self._models)