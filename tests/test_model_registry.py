"""
Unit tests for the ModelRegistry class and BiologicalModel interface.
"""
import pytest
from typing import Dict, Any, List, Optional, Callable
from models.base import (
    BiologicalModel, ModelRegistry, Parameter, ParameterType, 
    ValidationResult, SimulationResult
)
import numpy as np
from datetime import datetime


class MockBiologicalModel(BiologicalModel):
    """Mock biological model for testing purposes."""
    
    def __init__(self, name: str = "Mock Model", description: str = "A mock model for testing"):
        self._name = name
        self._description = description
    
    def get_name(self) -> str:
        return self._name
    
    def get_description(self) -> str:
        return self._description
    
    def get_parameters(self) -> List[Parameter]:
        return [
            Parameter(
                name="test_param",
                description="A test parameter",
                parameter_type=ParameterType.FLOAT,
                default_value=1.0,
                min_value=0.0,
                max_value=10.0
            )
        ]
    
    def validate_parameters(self, params: Dict[str, Any]) -> ValidationResult:
        errors = []
        warnings = []
        
        if "test_param" not in params:
            errors.append("Missing required parameter: test_param")
        else:
            param_result = self.get_parameters()[0].validate_value(params["test_param"])
            errors.extend(param_result.errors)
            warnings.extend(param_result.warnings)
        
        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings
        )
    
    def run_simulation(self, params: Dict[str, Any], 
                      progress_callback: Optional[Callable[[float], None]] = None) -> SimulationResult:
        # Simple mock simulation
        if progress_callback:
            progress_callback(0.5)
            progress_callback(1.0)
        
        time_points = np.linspace(0, 10, 100)
        data = {"time": time_points, "value": np.sin(time_points)}
        
        return SimulationResult(
            model_name=self.get_name(),
            parameters=params,
            timestamp=datetime.now(),
            execution_time=0.1,
            data=data,
            metadata={"mock": True},
            success=True
        )


class InvalidModel:
    """A class that doesn't inherit from BiologicalModel."""
    pass


class TestModelRegistry:
    """Test cases for the ModelRegistry class."""
    
    def test_registry_initialization(self):
        """Test that registry initializes correctly."""
        registry = ModelRegistry()
        assert registry.get_available_models() == []
        assert registry.get_registry_size() == 0
    
    def test_register_valid_model(self):
        """Test registering a valid biological model."""
        registry = ModelRegistry()
        registry.register_model(MockBiologicalModel)
        
        assert "Mock Model" in registry.get_available_models()
        assert registry.get_registry_size() == 1
        assert registry.is_registered("Mock Model")
    
    def test_register_invalid_model(self):
        """Test that registering an invalid model raises ValueError."""
        registry = ModelRegistry()
        
        with pytest.raises(ValueError, match="must inherit from BiologicalModel"):
            registry.register_model(InvalidModel)
    
    def test_register_duplicate_model(self):
        """Test that registering a model with duplicate name raises ValueError."""
        registry = ModelRegistry()
        registry.register_model(MockBiologicalModel)
        
        # Try to register another model with the same name
        class DuplicateModel(MockBiologicalModel):
            pass
        
        with pytest.raises(ValueError, match="already registered"):
            registry.register_model(DuplicateModel)
    
    def test_get_registered_model(self):
        """Test retrieving a registered model."""
        registry = ModelRegistry()
        registry.register_model(MockBiologicalModel)
        
        model = registry.get_model("Mock Model")
        assert isinstance(model, MockBiologicalModel)
        assert model.get_name() == "Mock Model"
    
    def test_get_unregistered_model(self):
        """Test that getting an unregistered model raises KeyError."""
        registry = ModelRegistry()
        
        with pytest.raises(KeyError, match="not registered"):
            registry.get_model("Nonexistent Model")
    
    def test_model_instance_caching(self):
        """Test that model instances are cached."""
        registry = ModelRegistry()
        registry.register_model(MockBiologicalModel)
        
        model1 = registry.get_model("Mock Model")
        model2 = registry.get_model("Mock Model")
        
        # Should be the same instance
        assert model1 is model2
    
    def test_unregister_model(self):
        """Test unregistering a model."""
        registry = ModelRegistry()
        registry.register_model(MockBiologicalModel)
        
        assert registry.is_registered("Mock Model")
        registry.unregister_model("Mock Model")
        assert not registry.is_registered("Mock Model")
        assert registry.get_registry_size() == 0
    
    def test_unregister_nonexistent_model(self):
        """Test that unregistering a nonexistent model raises KeyError."""
        registry = ModelRegistry()
        
        with pytest.raises(KeyError, match="not registered"):
            registry.unregister_model("Nonexistent Model")
    
    def test_get_model_info(self):
        """Test getting model information."""
        registry = ModelRegistry()
        registry.register_model(MockBiologicalModel)
        
        info = registry.get_model_info("Mock Model")
        
        assert info["name"] == "Mock Model"
        assert info["description"] == "A mock model for testing"
        assert len(info["parameters"]) == 1
        
        param_info = info["parameters"][0]
        assert param_info["name"] == "test_param"
        assert param_info["type"] == "float"
        assert param_info["default_value"] == 1.0
        assert param_info["min_value"] == 0.0
        assert param_info["max_value"] == 10.0
    
    def test_get_all_models_info(self):
        """Test getting information for all models."""
        registry = ModelRegistry()
        
        # Register multiple models
        class Model1(MockBiologicalModel):
            def __init__(self):
                super().__init__("Model 1", "First model")
        
        class Model2(MockBiologicalModel):
            def __init__(self):
                super().__init__("Model 2", "Second model")
        
        registry.register_model(Model1)
        registry.register_model(Model2)
        
        all_info = registry.get_all_models_info()
        
        assert len(all_info) == 2
        assert "Model 1" in all_info
        assert "Model 2" in all_info
        assert all_info["Model 1"]["description"] == "First model"
        assert all_info["Model 2"]["description"] == "Second model"
    
    def test_clear_registry(self):
        """Test clearing the registry."""
        registry = ModelRegistry()
        registry.register_model(MockBiologicalModel)
        
        assert registry.get_registry_size() == 1
        registry.clear_registry()
        assert registry.get_registry_size() == 0
        assert registry.get_available_models() == []
    
    def test_multiple_model_registration(self):
        """Test registering multiple different models."""
        registry = ModelRegistry()
        
        class PopulationModel(MockBiologicalModel):
            def __init__(self):
                super().__init__("Population Model", "Population dynamics model")
        
        class EnzymeModel(MockBiologicalModel):
            def __init__(self):
                super().__init__("Enzyme Model", "Enzyme kinetics model")
        
        registry.register_model(PopulationModel)
        registry.register_model(EnzymeModel)
        
        assert registry.get_registry_size() == 2
        assert "Population Model" in registry.get_available_models()
        assert "Enzyme Model" in registry.get_available_models()
        
        pop_model = registry.get_model("Population Model")
        enzyme_model = registry.get_model("Enzyme Model")
        
        assert pop_model.get_description() == "Population dynamics model"
        assert enzyme_model.get_description() == "Enzyme kinetics model"


class TestBiologicalModelInterface:
    """Test cases for the BiologicalModel interface."""
    
    def test_mock_model_interface(self):
        """Test that mock model implements the interface correctly."""
        model = MockBiologicalModel()
        
        # Test basic interface methods
        assert model.get_name() == "Mock Model"
        assert model.get_description() == "A mock model for testing"
        
        # Test parameters
        params = model.get_parameters()
        assert len(params) == 1
        assert params[0].name == "test_param"
        
        # Test parameter validation
        valid_params = {"test_param": 5.0}
        validation = model.validate_parameters(valid_params)
        assert validation.is_valid
        
        invalid_params = {"test_param": 15.0}  # Above max value
        validation = model.validate_parameters(invalid_params)
        assert not validation.is_valid
        assert len(validation.errors) > 0
        
        # Test simulation
        result = model.run_simulation(valid_params)
        assert result.success
        assert result.model_name == "Mock Model"
        assert "time" in result.data
        assert "value" in result.data
    
    def test_progress_callback(self):
        """Test that progress callback is called during simulation."""
        model = MockBiologicalModel()
        progress_values = []
        
        def progress_callback(progress: float):
            progress_values.append(progress)
        
        params = {"test_param": 1.0}
        result = model.run_simulation(params, progress_callback)
        
        assert result.success
        assert len(progress_values) == 2
        assert 0.5 in progress_values
        assert 1.0 in progress_values


if __name__ == "__main__":
    pytest.main([__file__])