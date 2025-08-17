"""
Parameter management system for biological simulation UI.
Handles parameter validation, configuration storage, and interdependency management.
"""
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Callable
from models.base import Parameter, ValidationResult, ParameterType


class ParameterManager:
    """
    Manages simulation parameters including validation, storage, and configuration management.
    Provides real-time feedback and handles parameter interdependencies.
    """
    
    def __init__(self, config_dir: str = "configs"):
        """
        Initialize the ParameterManager.
        
        Args:
            config_dir: Directory to store configuration files
        """
        self.config_dir = Path(config_dir)
        try:
            self.config_dir.mkdir(parents=True, exist_ok=True)
        except (OSError, PermissionError) as e:
            # If we can't create the config directory, use a temporary one
            import tempfile
            self.config_dir = Path(tempfile.mkdtemp(prefix="bio_sim_config_"))
            print(f"Warning: Could not create config directory {config_dir}, using temporary directory: {self.config_dir}")
        
        self._parameters: Dict[str, Parameter] = {}
        self._parameter_values: Dict[str, Any] = {}
        self._interdependencies: List[Callable[[Dict[str, Any]], ValidationResult]] = []
        self._validation_callbacks: List[Callable[[str, ValidationResult], None]] = []
    
    def register_parameter(self, parameter: Parameter) -> None:
        """
        Register a parameter with the manager.
        
        Args:
            parameter: Parameter to register
        """
        self._parameters[parameter.name] = parameter
        if parameter.name not in self._parameter_values:
            self._parameter_values[parameter.name] = parameter.default_value
    
    def register_parameters(self, parameters: List[Parameter]) -> None:
        """
        Register multiple parameters with the manager.
        
        Args:
            parameters: List of parameters to register
        """
        for parameter in parameters:
            self.register_parameter(parameter)
    
    def add_interdependency_validator(self, validator: Callable[[Dict[str, Any]], ValidationResult]) -> None:
        """
        Add a validator function for parameter interdependencies.
        
        Args:
            validator: Function that takes parameter dict and returns ValidationResult
        """
        self._interdependencies.append(validator)
    
    def add_validation_callback(self, callback: Callable[[str, ValidationResult], None]) -> None:
        """
        Add a callback function that gets called when parameter validation occurs.
        
        Args:
            callback: Function that receives parameter name and validation result
        """
        self._validation_callbacks.append(callback)
    
    def validate_parameter(self, param_name: str, value: Any) -> ValidationResult:
        """
        Validate a single parameter value with real-time feedback.
        
        Args:
            param_name: Name of the parameter to validate
            value: Value to validate
            
        Returns:
            ValidationResult with validation status and messages
        """
        if param_name not in self._parameters:
            result = ValidationResult(
                is_valid=False,
                errors=[f"Parameter '{param_name}' is not registered"],
                warnings=[]
            )
        else:
            parameter = self._parameters[param_name]
            result = parameter.validate_value(value)
        
        # Call validation callbacks for real-time feedback
        for callback in self._validation_callbacks:
            try:
                callback(param_name, result)
            except Exception as e:
                # Don't let callback errors break validation
                print(f"Warning: Validation callback error: {e}")
        
        return result
    
    def validate_all_parameters(self, parameter_values: Optional[Dict[str, Any]] = None) -> ValidationResult:
        """
        Validate all parameters including interdependencies.
        
        Args:
            parameter_values: Optional parameter values to validate. If None, uses current values.
            
        Returns:
            ValidationResult with overall validation status
        """
        if parameter_values is None:
            parameter_values = self._parameter_values.copy()
        
        overall_result = ValidationResult(is_valid=True, errors=[], warnings=[])
        
        # Validate individual parameters
        for param_name, value in parameter_values.items():
            if param_name in self._parameters:
                param_result = self.validate_parameter(param_name, value)
                overall_result = overall_result.merge(param_result)
        
        # Validate interdependencies
        for validator in self._interdependencies:
            try:
                interdep_result = validator(parameter_values)
                overall_result = overall_result.merge(interdep_result)
            except Exception as e:
                overall_result.add_error(f"Interdependency validation error: {str(e)}")
        
        return overall_result
    
    def set_parameter_value(self, param_name: str, value: Any, validate: bool = True) -> ValidationResult:
        """
        Set a parameter value with optional validation.
        
        Args:
            param_name: Name of the parameter
            value: Value to set
            validate: Whether to validate the value before setting
            
        Returns:
            ValidationResult if validation was performed
        """
        if validate:
            result = self.validate_parameter(param_name, value)
            if not result.is_valid:
                return result
        
        if param_name in self._parameters:
            # Convert value to appropriate type
            parameter = self._parameters[param_name]
            try:
                converted_value = parameter.convert_value(value)
                self._parameter_values[param_name] = converted_value
            except Exception as e:
                return ValidationResult(
                    is_valid=False,
                    errors=[f"Failed to convert value: {str(e)}"],
                    warnings=[]
                )
        else:
            self._parameter_values[param_name] = value
        
        return ValidationResult(is_valid=True, errors=[], warnings=[])
    
    def get_parameter_value(self, param_name: str) -> Any:
        """
        Get the current value of a parameter.
        
        Args:
            param_name: Name of the parameter
            
        Returns:
            Current parameter value or None if not found
        """
        return self._parameter_values.get(param_name)
    
    def get_all_parameter_values(self) -> Dict[str, Any]:
        """
        Get all current parameter values.
        
        Returns:
            Dictionary of parameter names to values
        """
        return self._parameter_values.copy()
    
    def get_parameter(self, param_name: str) -> Optional[Parameter]:
        """
        Get a parameter definition by name.
        
        Args:
            param_name: Name of the parameter
            
        Returns:
            Parameter object or None if not found
        """
        return self._parameters.get(param_name)
    
    def get_all_parameters(self) -> Dict[str, Parameter]:
        """
        Get all registered parameters.
        
        Returns:
            Dictionary of parameter names to Parameter objects
        """
        return self._parameters.copy()
    
    def save_configuration(self, name: str, description: str = "", 
                          parameter_values: Optional[Dict[str, Any]] = None) -> bool:
        """
        Save current parameter configuration to JSON file.
        
        Args:
            name: Name for the configuration
            description: Optional description
            parameter_values: Optional parameter values to save. If None, uses current values.
            
        Returns:
            True if save was successful, False otherwise
        """
        if parameter_values is None:
            parameter_values = self._parameter_values.copy()
        
        # Validate before saving
        validation_result = self.validate_all_parameters(parameter_values)
        if not validation_result.is_valid:
            print(f"Warning: Saving configuration with validation errors: {validation_result.errors}")
        
        config_data = {
            "name": name,
            "description": description,
            "timestamp": datetime.now().isoformat(),
            "parameters": parameter_values,
            "validation_summary": validation_result.get_summary()
        }
        
        try:
            config_file = self.config_dir / f"{name}.json"
            with open(config_file, 'w') as f:
                json.dump(config_data, f, indent=2, default=str)
            return True
        except Exception as e:
            print(f"Error saving configuration: {e}")
            return False
    
    def load_configuration(self, name: str) -> Optional[Dict[str, Any]]:
        """
        Load parameter configuration from JSON file.
        
        Args:
            name: Name of the configuration to load
            
        Returns:
            Dictionary with configuration data or None if load failed
        """
        try:
            config_file = self.config_dir / f"{name}.json"
            if not config_file.exists():
                return None
            
            with open(config_file, 'r') as f:
                config_data = json.load(f)
            
            # Validate loaded parameters
            if "parameters" in config_data:
                validation_result = self.validate_all_parameters(config_data["parameters"])
                config_data["current_validation"] = validation_result.get_summary()
            
            return config_data
        except Exception as e:
            print(f"Error loading configuration: {e}")
            return None
    
    def apply_configuration(self, name: str) -> bool:
        """
        Load and apply a saved configuration.
        
        Args:
            name: Name of the configuration to apply
            
        Returns:
            True if configuration was applied successfully, False otherwise
        """
        config_data = self.load_configuration(name)
        if config_data is None or "parameters" not in config_data:
            return False
        
        try:
            # Apply parameters one by one with validation
            for param_name, value in config_data["parameters"].items():
                result = self.set_parameter_value(param_name, value, validate=True)
                if not result.is_valid:
                    print(f"Warning: Parameter {param_name} validation failed: {result.errors}")
            
            return True
        except Exception as e:
            print(f"Error applying configuration: {e}")
            return False
    
    def list_configurations(self) -> List[Dict[str, Any]]:
        """
        List all saved configurations.
        
        Returns:
            List of configuration summaries
        """
        configurations = []
        
        try:
            for config_file in self.config_dir.glob("*.json"):
                try:
                    with open(config_file, 'r') as f:
                        config_data = json.load(f)
                    
                    summary = {
                        "name": config_data.get("name", config_file.stem),
                        "description": config_data.get("description", ""),
                        "timestamp": config_data.get("timestamp", ""),
                        "parameter_count": len(config_data.get("parameters", {})),
                        "validation_summary": config_data.get("validation_summary", "Unknown")
                    }
                    configurations.append(summary)
                except Exception as e:
                    print(f"Error reading configuration {config_file}: {e}")
        except Exception as e:
            print(f"Error listing configurations: {e}")
        
        return sorted(configurations, key=lambda x: x.get("timestamp", ""), reverse=True)
    
    def delete_configuration(self, name: str) -> bool:
        """
        Delete a saved configuration.
        
        Args:
            name: Name of the configuration to delete
            
        Returns:
            True if deletion was successful, False otherwise
        """
        try:
            config_file = self.config_dir / f"{name}.json"
            if config_file.exists():
                config_file.unlink()
                return True
            return False
        except Exception as e:
            print(f"Error deleting configuration: {e}")
            return False
    
    def reset_to_defaults(self) -> None:
        """Reset all parameters to their default values."""
        for param_name, parameter in self._parameters.items():
            self._parameter_values[param_name] = parameter.default_value
    
    def get_parameter_summary(self) -> Dict[str, Any]:
        """
        Get a summary of current parameter status.
        
        Returns:
            Dictionary with parameter summary information
        """
        validation_result = self.validate_all_parameters()
        
        return {
            "total_parameters": len(self._parameters),
            "validation_status": validation_result.get_summary(),
            "error_count": len(validation_result.errors),
            "warning_count": len(validation_result.warnings),
            "interdependency_validators": len(self._interdependencies),
            "validation_callbacks": len(self._validation_callbacks)
        }