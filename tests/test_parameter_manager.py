"""
Unit tests for ParameterManager class with focus on interdependency validation.
"""
import json
import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch
from datetime import datetime

from models.base import Parameter, ParameterType, ValidationResult
from utils.parameter_manager import ParameterManager


class TestParameterManager:
    """Test ParameterManager class functionality."""
    
    def setup_method(self):
        """Set up test fixtures before each test method."""
        # Create temporary directory for test configurations
        self.temp_dir = tempfile.mkdtemp()
        self.manager = ParameterManager(config_dir=self.temp_dir)
        
        # Create test parameters
        self.float_param = Parameter(
            name="growth_rate",
            description="Population growth rate",
            parameter_type=ParameterType.FLOAT,
            default_value=0.1,
            min_value=0.0,
            max_value=1.0
        )
        
        self.int_param = Parameter(
            name="population_size",
            description="Initial population size",
            parameter_type=ParameterType.INTEGER,
            default_value=100,
            min_value=1,
            max_value=10000
        )
        
        self.bool_param = Parameter(
            name="enable_migration",
            description="Enable population migration",
            parameter_type=ParameterType.BOOLEAN,
            default_value=False
        )
        
        self.choice_param = Parameter(
            name="model_type",
            description="Type of population model",
            parameter_type=ParameterType.CHOICE,
            default_value="logistic",
            choices=["exponential", "logistic", "gompertz"]
        )
    
    def teardown_method(self):
        """Clean up after each test method."""
        shutil.rmtree(self.temp_dir)
    
    def test_parameter_registration(self):
        """Test parameter registration functionality."""
        self.manager.register_parameter(self.float_param)
        
        # Check parameter is registered
        assert "growth_rate" in self.manager.get_all_parameters()
        assert self.manager.get_parameter("growth_rate") == self.float_param
        
        # Check default value is set
        assert self.manager.get_parameter_value("growth_rate") == 0.1
    
    def test_multiple_parameter_registration(self):
        """Test registering multiple parameters at once."""
        parameters = [self.float_param, self.int_param, self.bool_param]
        self.manager.register_parameters(parameters)
        
        all_params = self.manager.get_all_parameters()
        assert len(all_params) == 3
        assert "growth_rate" in all_params
        assert "population_size" in all_params
        assert "enable_migration" in all_params
    
    def test_parameter_validation(self):
        """Test individual parameter validation."""
        self.manager.register_parameter(self.float_param)
        
        # Valid value
        result = self.manager.validate_parameter("growth_rate", 0.5)
        assert result.is_valid
        assert len(result.errors) == 0
        
        # Invalid value (out of range)
        result = self.manager.validate_parameter("growth_rate", 1.5)
        assert not result.is_valid
        assert len(result.errors) > 0
        assert "above maximum" in result.errors[0]
        
        # Unregistered parameter
        result = self.manager.validate_parameter("unknown_param", 0.5)
        assert not result.is_valid
        assert "not registered" in result.errors[0]
    
    def test_validation_callbacks(self):
        """Test validation callback functionality."""
        self.manager.register_parameter(self.float_param)
        
        # Create mock callback
        callback_mock = Mock()
        self.manager.add_validation_callback(callback_mock)
        
        # Validate parameter
        result = self.manager.validate_parameter("growth_rate", 0.5)
        
        # Check callback was called
        callback_mock.assert_called_once_with("growth_rate", result)
    
    def test_parameter_value_setting(self):
        """Test setting parameter values with validation."""
        self.manager.register_parameter(self.float_param)
        
        # Set valid value
        result = self.manager.set_parameter_value("growth_rate", 0.7)
        assert result.is_valid
        assert self.manager.get_parameter_value("growth_rate") == 0.7
        
        # Set invalid value
        result = self.manager.set_parameter_value("growth_rate", 2.0)
        assert not result.is_valid
        # Value should not be changed
        assert self.manager.get_parameter_value("growth_rate") == 0.7
        
        # Set value without validation
        result = self.manager.set_parameter_value("growth_rate", 2.0, validate=False)
        assert result.is_valid
        assert self.manager.get_parameter_value("growth_rate") == 2.0
    
    def test_parameter_type_conversion(self):
        """Test automatic parameter type conversion."""
        self.manager.register_parameter(self.float_param)
        self.manager.register_parameter(self.int_param)
        
        # Float parameter with string input
        result = self.manager.set_parameter_value("growth_rate", "0.5")
        assert result.is_valid
        assert self.manager.get_parameter_value("growth_rate") == 0.5
        assert isinstance(self.manager.get_parameter_value("growth_rate"), float)
        
        # Integer parameter with float input
        result = self.manager.set_parameter_value("population_size", 150.7)
        assert result.is_valid
        assert self.manager.get_parameter_value("population_size") == 150
        assert isinstance(self.manager.get_parameter_value("population_size"), int)
    
    def test_interdependency_validation_simple(self):
        """Test simple parameter interdependency validation."""
        self.manager.register_parameters([self.float_param, self.int_param])
        
        # Add interdependency: growth_rate must be < 0.5 when population_size > 1000
        def growth_population_constraint(params):
            growth_rate = params.get("growth_rate", 0)
            population_size = params.get("population_size", 0)
            
            if population_size > 1000 and growth_rate >= 0.5:
                return ValidationResult(
                    is_valid=False,
                    errors=["Growth rate must be < 0.5 for large populations (> 1000)"],
                    warnings=[]
                )
            return ValidationResult(is_valid=True, errors=[], warnings=[])
        
        self.manager.add_interdependency_validator(growth_population_constraint)
        
        # Test valid combination
        self.manager.set_parameter_value("growth_rate", 0.3)
        self.manager.set_parameter_value("population_size", 1500)
        result = self.manager.validate_all_parameters()
        assert result.is_valid
        
        # Test invalid combination
        self.manager.set_parameter_value("growth_rate", 0.7)
        self.manager.set_parameter_value("population_size", 1500)
        result = self.manager.validate_all_parameters()
        assert not result.is_valid
        assert "Growth rate must be < 0.5" in result.errors[0]
    
    def test_interdependency_validation_complex(self):
        """Test complex parameter interdependency validation."""
        self.manager.register_parameters([
            self.float_param, self.int_param, self.bool_param, self.choice_param
        ])
        
        # Complex interdependency: migration requires logistic model and growth_rate < 0.3
        def migration_constraint(params):
            enable_migration = params.get("enable_migration", False)
            model_type = params.get("model_type", "")
            growth_rate = params.get("growth_rate", 0)
            
            result = ValidationResult(is_valid=True, errors=[], warnings=[])
            
            if enable_migration:
                if model_type != "logistic":
                    result.add_error("Migration requires logistic model type")
                if growth_rate >= 0.3:
                    result.add_error("Migration requires growth rate < 0.3")
                if growth_rate < 0.1:
                    result.add_warning("Very low growth rate with migration may cause extinction")
            
            return result
        
        self.manager.add_interdependency_validator(migration_constraint)
        
        # Test valid combination
        self.manager.set_parameter_value("enable_migration", True)
        self.manager.set_parameter_value("model_type", "logistic")
        self.manager.set_parameter_value("growth_rate", 0.2)
        result = self.manager.validate_all_parameters()
        assert result.is_valid
        assert len(result.warnings) == 0
        
        # Test invalid model type
        self.manager.set_parameter_value("model_type", "exponential")
        result = self.manager.validate_all_parameters()
        assert not result.is_valid
        assert "Migration requires logistic model" in result.errors[0]
        
        # Test invalid growth rate with warning
        self.manager.set_parameter_value("model_type", "logistic")
        self.manager.set_parameter_value("growth_rate", 0.05)
        result = self.manager.validate_all_parameters()
        assert result.is_valid
        assert len(result.warnings) == 1
        assert "Very low growth rate" in result.warnings[0]
    
    def test_interdependency_validation_error_handling(self):
        """Test error handling in interdependency validation."""
        self.manager.register_parameter(self.float_param)
        
        # Add validator that raises exception
        def faulty_validator(params):
            raise ValueError("Validator error")
        
        self.manager.add_interdependency_validator(faulty_validator)
        
        result = self.manager.validate_all_parameters()
        assert not result.is_valid
        assert "Interdependency validation error" in result.errors[0]
        assert "Validator error" in result.errors[0]
    
    def test_configuration_save_load(self):
        """Test saving and loading parameter configurations."""
        self.manager.register_parameters([self.float_param, self.int_param, self.bool_param])
        
        # Set parameter values
        self.manager.set_parameter_value("growth_rate", 0.3)
        self.manager.set_parameter_value("population_size", 500)
        self.manager.set_parameter_value("enable_migration", True)
        
        # Save configuration
        success = self.manager.save_configuration(
            name="test_config",
            description="Test configuration for unit tests"
        )
        assert success
        
        # Check file was created
        config_file = Path(self.temp_dir) / "test_config.json"
        assert config_file.exists()
        
        # Load configuration
        config_data = self.manager.load_configuration("test_config")
        assert config_data is not None
        assert config_data["name"] == "test_config"
        assert config_data["description"] == "Test configuration for unit tests"
        assert config_data["parameters"]["growth_rate"] == 0.3
        assert config_data["parameters"]["population_size"] == 500
        assert config_data["parameters"]["enable_migration"] is True
    
    def test_configuration_apply(self):
        """Test applying saved configurations."""
        self.manager.register_parameters([self.float_param, self.int_param])
        
        # Create and save a configuration
        test_params = {"growth_rate": 0.8, "population_size": 2000}
        success = self.manager.save_configuration("apply_test", parameter_values=test_params)
        assert success
        
        # Reset to defaults
        self.manager.reset_to_defaults()
        assert self.manager.get_parameter_value("growth_rate") == 0.1
        assert self.manager.get_parameter_value("population_size") == 100
        
        # Apply saved configuration
        success = self.manager.apply_configuration("apply_test")
        assert success
        assert self.manager.get_parameter_value("growth_rate") == 0.8
        assert self.manager.get_parameter_value("population_size") == 2000
    
    def test_configuration_list(self):
        """Test listing saved configurations."""
        self.manager.register_parameter(self.float_param)
        
        # Save multiple configurations
        configs = [
            ("config1", "First configuration"),
            ("config2", "Second configuration"),
            ("config3", "Third configuration")
        ]
        
        for name, desc in configs:
            self.manager.save_configuration(name, description=desc)
        
        # List configurations
        config_list = self.manager.list_configurations()
        assert len(config_list) == 3
        
        # Check configuration details
        config_names = [config["name"] for config in config_list]
        assert "config1" in config_names
        assert "config2" in config_names
        assert "config3" in config_names
        
        # Check sorting (most recent first)
        assert all("timestamp" in config for config in config_list)
    
    def test_configuration_delete(self):
        """Test deleting saved configurations."""
        self.manager.register_parameter(self.float_param)
        
        # Save configuration
        self.manager.save_configuration("delete_test")
        assert len(self.manager.list_configurations()) == 1
        
        # Delete configuration
        success = self.manager.delete_configuration("delete_test")
        assert success
        assert len(self.manager.list_configurations()) == 0
        
        # Try to delete non-existent configuration
        success = self.manager.delete_configuration("non_existent")
        assert not success
    
    def test_configuration_validation_on_save(self):
        """Test that configurations are validated when saved."""
        self.manager.register_parameter(self.float_param)
        
        # Add interdependency that will fail
        def always_fail_validator(params):
            return ValidationResult(
                is_valid=False,
                errors=["Always fails"],
                warnings=["Test warning"]
            )
        
        self.manager.add_interdependency_validator(always_fail_validator)
        
        # Save configuration (should succeed but include validation info)
        with patch('builtins.print') as mock_print:
            success = self.manager.save_configuration("invalid_config")
            assert success
            mock_print.assert_called()  # Should print warning about validation errors
        
        # Load and check validation summary
        config_data = self.manager.load_configuration("invalid_config")
        assert "validation_summary" in config_data
        assert "Invalid" in config_data["validation_summary"]
    
    def test_reset_to_defaults(self):
        """Test resetting parameters to default values."""
        self.manager.register_parameters([self.float_param, self.int_param, self.bool_param])
        
        # Change values
        self.manager.set_parameter_value("growth_rate", 0.9)
        self.manager.set_parameter_value("population_size", 5000)
        self.manager.set_parameter_value("enable_migration", True)
        
        # Verify values changed
        assert self.manager.get_parameter_value("growth_rate") == 0.9
        assert self.manager.get_parameter_value("population_size") == 5000
        assert self.manager.get_parameter_value("enable_migration") is True
        
        # Reset to defaults
        self.manager.reset_to_defaults()
        
        # Verify values reset
        assert self.manager.get_parameter_value("growth_rate") == 0.1
        assert self.manager.get_parameter_value("population_size") == 100
        assert self.manager.get_parameter_value("enable_migration") is False
    
    def test_parameter_summary(self):
        """Test parameter summary generation."""
        self.manager.register_parameters([self.float_param, self.int_param])
        
        # Add interdependency validator
        def dummy_validator(params):
            return ValidationResult(is_valid=True, errors=[], warnings=[])
        
        self.manager.add_interdependency_validator(dummy_validator)
        
        # Add validation callback
        callback_mock = Mock()
        self.manager.add_validation_callback(callback_mock)
        
        # Get summary
        summary = self.manager.get_parameter_summary()
        
        assert summary["total_parameters"] == 2
        assert summary["error_count"] == 0
        assert summary["warning_count"] == 0
        assert summary["interdependency_validators"] == 1
        assert summary["validation_callbacks"] == 1
        assert "Valid" in summary["validation_status"]
    
    def test_file_io_error_handling(self):
        """Test error handling for file I/O operations."""
        self.manager.register_parameter(self.float_param)
        
        # Test save error by making directory read-only after creation
        readonly_dir = Path(self.temp_dir) / "readonly"
        readonly_dir.mkdir()
        readonly_manager = ParameterManager(config_dir=str(readonly_dir))
        
        # Make directory read-only to cause save error
        readonly_dir.chmod(0o444)
        
        try:
            with patch('builtins.print') as mock_print:
                success = readonly_manager.save_configuration("test")
                assert not success
                mock_print.assert_called()  # Should print error message
        finally:
            # Restore permissions for cleanup
            readonly_dir.chmod(0o755)
        
        # Test load error (corrupted file)
        corrupt_file = Path(self.temp_dir) / "corrupt.json"
        with open(corrupt_file, 'w') as f:
            f.write("invalid json content")
        
        with patch('builtins.print') as mock_print:
            result = self.manager.load_configuration("corrupt")
            assert result is None
            mock_print.assert_called()  # Should print error message
    
    def test_callback_error_handling(self):
        """Test error handling in validation callbacks."""
        self.manager.register_parameter(self.float_param)
        
        # Add callback that raises exception
        def faulty_callback(param_name, result):
            raise ValueError("Callback error")
        
        self.manager.add_validation_callback(faulty_callback)
        
        # Validation should still work despite callback error
        with patch('builtins.print') as mock_print:
            result = self.manager.validate_parameter("growth_rate", 0.5)
            assert result.is_valid
            mock_print.assert_called()  # Should print warning about callback error


class TestParameterManagerIntegration:
    """Integration tests for ParameterManager with realistic biological scenarios."""
    
    def setup_method(self):
        """Set up realistic biological simulation parameters."""
        self.temp_dir = tempfile.mkdtemp()
        self.manager = ParameterManager(config_dir=self.temp_dir)
        
        # Logistic growth model parameters
        self.parameters = [
            Parameter(
                name="carrying_capacity",
                description="Maximum sustainable population size",
                parameter_type=ParameterType.INTEGER,
                default_value=1000,
                min_value=1,
                max_value=100000
            ),
            Parameter(
                name="growth_rate",
                description="Intrinsic population growth rate",
                parameter_type=ParameterType.FLOAT,
                default_value=0.1,
                min_value=0.001,
                max_value=2.0
            ),
            Parameter(
                name="initial_population",
                description="Starting population size",
                parameter_type=ParameterType.INTEGER,
                default_value=50,
                min_value=1,
                max_value=10000
            ),
            Parameter(
                name="simulation_time",
                description="Total simulation time in years",
                parameter_type=ParameterType.FLOAT,
                default_value=50.0,
                min_value=1.0,
                max_value=1000.0
            ),
            Parameter(
                name="environmental_stochasticity",
                description="Enable random environmental fluctuations",
                parameter_type=ParameterType.BOOLEAN,
                default_value=False
            ),
            Parameter(
                name="harvest_strategy",
                description="Population harvesting strategy",
                parameter_type=ParameterType.CHOICE,
                default_value="none",
                choices=["none", "constant", "proportional", "threshold"]
            )
        ]
        
        self.manager.register_parameters(self.parameters)
    
    def teardown_method(self):
        """Clean up after each test method."""
        shutil.rmtree(self.temp_dir)
    
    def test_biological_parameter_interdependencies(self):
        """Test realistic biological parameter interdependencies."""
        
        # Biological constraint 1: Initial population cannot exceed carrying capacity
        def initial_vs_carrying_capacity(params):
            initial = params.get("initial_population", 0)
            carrying = params.get("carrying_capacity", 0)
            
            result = ValidationResult(is_valid=True, errors=[], warnings=[])
            
            if initial > carrying:
                result.add_error("Initial population cannot exceed carrying capacity")
            elif initial > carrying * 0.8:
                result.add_warning("Initial population is very close to carrying capacity")
            
            return result
        
        # Biological constraint 2: High growth rates require environmental stochasticity
        def growth_rate_stochasticity(params):
            growth_rate = params.get("growth_rate", 0)
            stochasticity = params.get("environmental_stochasticity", False)
            
            result = ValidationResult(is_valid=True, errors=[], warnings=[])
            
            if growth_rate > 1.0 and not stochasticity:
                result.add_warning("High growth rates (>1.0) should include environmental stochasticity")
            
            return result
        
        # Biological constraint 3: Harvesting requires sufficient population and time
        def harvesting_constraints(params):
            harvest_strategy = params.get("harvest_strategy", "none")
            initial_pop = params.get("initial_population", 0)
            sim_time = params.get("simulation_time", 0)
            
            result = ValidationResult(is_valid=True, errors=[], warnings=[])
            
            if harvest_strategy != "none":
                if initial_pop < 20:
                    result.add_error("Harvesting requires initial population >= 20")
                if sim_time < 10:
                    result.add_error("Harvesting simulations require at least 10 years")
                if initial_pop < 50:
                    result.add_warning("Small initial populations may not sustain harvesting")
            
            return result
        
        # Register interdependency validators
        self.manager.add_interdependency_validator(initial_vs_carrying_capacity)
        self.manager.add_interdependency_validator(growth_rate_stochasticity)
        self.manager.add_interdependency_validator(harvesting_constraints)
        
        # Test valid scenario
        self.manager.set_parameter_value("carrying_capacity", 1000)
        self.manager.set_parameter_value("initial_population", 100)
        self.manager.set_parameter_value("growth_rate", 0.5)
        self.manager.set_parameter_value("simulation_time", 50.0)
        self.manager.set_parameter_value("environmental_stochasticity", False)
        self.manager.set_parameter_value("harvest_strategy", "none")
        
        result = self.manager.validate_all_parameters()
        assert result.is_valid
        assert len(result.errors) == 0
        
        # Test initial population exceeds carrying capacity
        self.manager.set_parameter_value("initial_population", 1200)
        result = self.manager.validate_all_parameters()
        assert not result.is_valid
        assert "cannot exceed carrying capacity" in result.errors[0]
        
        # Test high growth rate without stochasticity (warning)
        self.manager.set_parameter_value("initial_population", 100)
        self.manager.set_parameter_value("growth_rate", 1.5)
        result = self.manager.validate_all_parameters()
        assert result.is_valid
        assert len(result.warnings) == 1
        assert "environmental stochasticity" in result.warnings[0]
        
        # Test harvesting with insufficient population
        self.manager.set_parameter_value("growth_rate", 0.5)
        self.manager.set_parameter_value("initial_population", 10)
        self.manager.set_parameter_value("harvest_strategy", "constant")
        result = self.manager.validate_all_parameters()
        assert not result.is_valid
        assert "Harvesting requires initial population >= 20" in result.errors[0]
    
    def test_realistic_configuration_workflow(self):
        """Test a realistic workflow of creating, saving, and applying configurations."""
        
        # Create "conservative growth" scenario
        conservative_params = {
            "carrying_capacity": 500,
            "growth_rate": 0.05,
            "initial_population": 25,
            "simulation_time": 100.0,
            "environmental_stochasticity": True,
            "harvest_strategy": "none"
        }
        
        # Apply and save conservative scenario
        for param_name, value in conservative_params.items():
            result = self.manager.set_parameter_value(param_name, value)
            assert result.is_valid
        
        success = self.manager.save_configuration(
            "conservative_growth",
            "Conservative population growth with environmental stochasticity"
        )
        assert success
        
        # Create "rapid growth with harvesting" scenario
        rapid_params = {
            "carrying_capacity": 2000,
            "growth_rate": 0.8,
            "initial_population": 100,
            "simulation_time": 30.0,
            "environmental_stochasticity": True,
            "harvest_strategy": "proportional"
        }
        
        for param_name, value in rapid_params.items():
            result = self.manager.set_parameter_value(param_name, value)
            assert result.is_valid
        
        success = self.manager.save_configuration(
            "rapid_growth_harvest",
            "Rapid growth scenario with proportional harvesting"
        )
        assert success
        
        # List configurations
        configs = self.manager.list_configurations()
        assert len(configs) == 2
        config_names = [config["name"] for config in configs]
        assert "conservative_growth" in config_names
        assert "rapid_growth_harvest" in config_names
        
        # Switch back to conservative scenario
        success = self.manager.apply_configuration("conservative_growth")
        assert success
        
        # Verify parameters were applied correctly
        assert self.manager.get_parameter_value("carrying_capacity") == 500
        assert self.manager.get_parameter_value("growth_rate") == 0.05
        assert self.manager.get_parameter_value("initial_population") == 25
        assert self.manager.get_parameter_value("environmental_stochasticity") is True
        
        # Validate the applied configuration
        result = self.manager.validate_all_parameters()
        assert result.is_valid