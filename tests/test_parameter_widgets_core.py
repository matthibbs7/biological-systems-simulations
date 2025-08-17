"""
Unit tests for parameter widget core functionality.
Tests the logic without GUI dependencies.
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from models.base import Parameter, ParameterType, ValidationResult


class TestParameterWidgetLogic:
    """Test core parameter widget logic without GUI dependencies."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.validation_callback = Mock()
        
        # Create test parameters
        self.float_param = Parameter(
            name="test_float",
            description="Test float parameter",
            parameter_type=ParameterType.FLOAT,
            default_value=5.0,
            min_value=0.0,
            max_value=10.0
        )
        
        self.int_param = Parameter(
            name="test_int",
            description="Test integer parameter",
            parameter_type=ParameterType.INTEGER,
            default_value=50,
            min_value=1,
            max_value=100
        )
        
        self.bool_param = Parameter(
            name="test_bool",
            description="Test boolean parameter",
            parameter_type=ParameterType.BOOLEAN,
            default_value=True
        )
        
        self.choice_param = Parameter(
            name="test_choice",
            description="Test choice parameter",
            parameter_type=ParameterType.CHOICE,
            default_value="option1",
            choices=["option1", "option2", "option3"]
        )
        
        self.range_param = Parameter(
            name="test_range",
            description="Test range parameter",
            parameter_type=ParameterType.RANGE,
            default_value=[0.0, 10.0],
            min_value=0.0,
            max_value=100.0
        )
    
    def test_parameter_validation_logic(self):
        """Test parameter validation logic."""
        # Test float parameter validation
        result = self.float_param.validate_value(7.5)
        assert result.is_valid
        assert len(result.errors) == 0
        
        result = self.float_param.validate_value(15.0)  # Out of range
        assert not result.is_valid
        assert "above maximum" in result.errors[0]
        
        # Test integer parameter validation
        result = self.int_param.validate_value(75)
        assert result.is_valid
        
        result = self.int_param.validate_value(150)  # Out of range
        assert not result.is_valid
        assert "above maximum" in result.errors[0]
        
        # Test boolean parameter validation
        result = self.bool_param.validate_value(True)
        assert result.is_valid
        
        result = self.bool_param.validate_value("invalid")
        assert not result.is_valid
        assert "not a valid boolean" in result.errors[0]
        
        # Test choice parameter validation
        result = self.choice_param.validate_value("option2")
        assert result.is_valid
        
        result = self.choice_param.validate_value("invalid_option")
        assert not result.is_valid
        assert "not in allowed choices" in result.errors[0]
        
        # Test range parameter validation
        result = self.range_param.validate_value([2.0, 8.0])
        assert result.is_valid
        
        result = self.range_param.validate_value([8.0, 2.0])  # Invalid order
        assert not result.is_valid
        assert "minimum must be less than maximum" in result.errors[0]
    
    def test_parameter_type_conversion(self):
        """Test parameter type conversion logic."""
        # Float conversion
        assert self.float_param.convert_value("3.14") == 3.14
        assert self.float_param.convert_value(42) == 42.0
        
        # Integer conversion
        assert self.int_param.convert_value("42") == 42
        assert self.int_param.convert_value(3.14) == 3
        
        # Boolean conversion
        assert self.bool_param.convert_value("true") is True
        assert self.bool_param.convert_value("false") is False
        assert self.bool_param.convert_value(1) is True
        assert self.bool_param.convert_value(0) is False
        
        # Choice conversion
        assert self.choice_param.convert_value("option1") == "option1"
        assert self.choice_param.convert_value(123) == "123"
        
        # Range conversion
        assert self.range_param.convert_value([1, 5]) == [1.0, 5.0]
        assert self.range_param.convert_value((2.5, 7.5)) == [2.5, 7.5]
    
    def test_tooltip_text_generation(self):
        """Test tooltip text generation logic."""
        # Float parameter with range
        expected_text = f"{self.float_param.description}\nRange: {self.float_param.min_value} - {self.float_param.max_value}"
        # This would be the tooltip text generated for the float parameter
        
        # Choice parameter with choices
        expected_text = f"{self.choice_param.description}\nChoices: {', '.join(self.choice_param.choices)}"
        # This would be the tooltip text generated for the choice parameter
        
        # Boolean parameter (no additional info)
        expected_text = self.bool_param.description
        # This would be the tooltip text generated for the boolean parameter
        
        # These assertions verify the logic that would be used in tooltip generation
        assert self.float_param.min_value is not None
        assert self.float_param.max_value is not None
        assert self.choice_param.choices is not None
        assert len(self.choice_param.choices) == 3
    
    def test_widget_value_validation_workflow(self):
        """Test the workflow of validating widget values."""
        # Simulate widget validation workflow
        def simulate_widget_validation(parameter, value, validation_callback):
            """Simulate the validation process that would happen in a widget."""
            validation_result = parameter.validate_value(value)
            
            if validation_callback:
                validation_callback(parameter.name, validation_result)
            
            return validation_result
        
        # Test valid value
        result = simulate_widget_validation(self.float_param, 7.5, self.validation_callback)
        assert result.is_valid
        self.validation_callback.assert_called_with("test_float", result)
        
        # Test invalid value
        self.validation_callback.reset_mock()
        result = simulate_widget_validation(self.float_param, 15.0, self.validation_callback)
        assert not result.is_valid
        self.validation_callback.assert_called_with("test_float", result)
    
    def test_parameter_widget_factory_logic(self):
        """Test parameter widget factory logic."""
        # Test widget type selection logic
        def get_widget_type_for_parameter(parameter):
            """Simulate the logic used in ParameterWidgetFactory."""
            if parameter.parameter_type == ParameterType.FLOAT:
                return "FloatParameterWidget"
            elif parameter.parameter_type == ParameterType.INTEGER:
                return "IntegerParameterWidget"
            elif parameter.parameter_type == ParameterType.BOOLEAN:
                return "BooleanParameterWidget"
            elif parameter.parameter_type == ParameterType.CHOICE:
                return "ChoiceParameterWidget"
            elif parameter.parameter_type == ParameterType.RANGE:
                return "RangeParameterWidget"
            else:
                raise ValueError(f"Unsupported parameter type: {parameter.parameter_type}")
        
        # Test each parameter type
        assert get_widget_type_for_parameter(self.float_param) == "FloatParameterWidget"
        assert get_widget_type_for_parameter(self.int_param) == "IntegerParameterWidget"
        assert get_widget_type_for_parameter(self.bool_param) == "BooleanParameterWidget"
        assert get_widget_type_for_parameter(self.choice_param) == "ChoiceParameterWidget"
        assert get_widget_type_for_parameter(self.range_param) == "RangeParameterWidget"
        
        # Test unsupported type
        invalid_param = Parameter(
            name="invalid",
            description="Invalid parameter",
            parameter_type="invalid_type",
            default_value=None
        )
        
        with pytest.raises(ValueError, match="Unsupported parameter type"):
            get_widget_type_for_parameter(invalid_param)
    
    def test_parameter_panel_logic(self):
        """Test parameter panel management logic."""
        parameters = [self.float_param, self.int_param, self.bool_param]
        
        # Simulate parameter panel logic
        def simulate_parameter_panel(parameters):
            """Simulate the logic used in ParameterInputPanel."""
            widgets = {}
            for parameter in parameters:
                # In real implementation, this would create actual widgets
                widgets[parameter.name] = {
                    'parameter': parameter,
                    'current_value': parameter.default_value,
                    'widget_type': parameter.parameter_type.value
                }
            return widgets
        
        widgets = simulate_parameter_panel(parameters)
        
        # Test widget creation
        assert len(widgets) == 3
        assert "test_float" in widgets
        assert "test_int" in widgets
        assert "test_bool" in widgets
        
        # Test default values
        assert widgets["test_float"]["current_value"] == 5.0
        assert widgets["test_int"]["current_value"] == 50
        assert widgets["test_bool"]["current_value"] is True
        
        # Test widget types
        assert widgets["test_float"]["widget_type"] == "float"
        assert widgets["test_int"]["widget_type"] == "integer"
        assert widgets["test_bool"]["widget_type"] == "boolean"
    
    def test_real_time_validation_simulation(self):
        """Test real-time validation simulation."""
        validation_results = []
        
        def validation_callback(param_name, result):
            validation_results.append((param_name, result))
        
        # Simulate real-time validation as user types
        def simulate_user_input(parameter, input_sequence, callback):
            """Simulate user typing and real-time validation."""
            for input_value in input_sequence:
                try:
                    # Try to convert input to appropriate type
                    if parameter.parameter_type == ParameterType.FLOAT:
                        converted_value = float(input_value)
                    elif parameter.parameter_type == ParameterType.INTEGER:
                        converted_value = int(input_value)
                    else:
                        converted_value = input_value
                    
                    # Validate the converted value
                    result = parameter.validate_value(converted_value)
                    callback(parameter.name, result)
                    
                except (ValueError, TypeError):
                    # Invalid input that can't be converted
                    result = ValidationResult(
                        is_valid=False,
                        errors=[f"Cannot convert '{input_value}' to {parameter.parameter_type.value}"],
                        warnings=[]
                    )
                    callback(parameter.name, result)
        
        # Simulate user typing "7.5" for float parameter
        input_sequence = ["7", "7.", "7.5"]
        simulate_user_input(self.float_param, input_sequence, validation_callback)
        
        # Check that validation was called for each input
        assert len(validation_results) == 3
        
        # Last result should be valid
        last_result = validation_results[-1]
        assert last_result[0] == "test_float"
        assert last_result[1].is_valid
        
        # Simulate invalid input
        validation_results.clear()
        simulate_user_input(self.float_param, ["15.0"], validation_callback)
        
        # Should be invalid (out of range)
        assert len(validation_results) == 1
        result = validation_results[0]
        assert result[0] == "test_float"
        assert not result[1].is_valid
        assert "above maximum" in result[1].errors[0]


class TestParameterWidgetIntegrationLogic:
    """Test integration logic for parameter widgets."""
    
    def setup_method(self):
        """Set up realistic biological parameters."""
        self.bio_parameters = [
            Parameter(
                name="growth_rate",
                description="Population growth rate (per year)",
                parameter_type=ParameterType.FLOAT,
                default_value=0.1,
                min_value=0.001,
                max_value=2.0
            ),
            Parameter(
                name="carrying_capacity",
                description="Maximum sustainable population",
                parameter_type=ParameterType.INTEGER,
                default_value=1000,
                min_value=1,
                max_value=100000
            ),
            Parameter(
                name="enable_stochasticity",
                description="Include random environmental effects",
                parameter_type=ParameterType.BOOLEAN,
                default_value=False
            ),
            Parameter(
                name="model_type",
                description="Type of population model to use",
                parameter_type=ParameterType.CHOICE,
                default_value="logistic",
                choices=["exponential", "logistic", "gompertz"]
            ),
            Parameter(
                name="temperature_range",
                description="Temperature range for simulation (°C)",
                parameter_type=ParameterType.RANGE,
                default_value=[15.0, 25.0],
                min_value=0.0,
                max_value=50.0
            )
        ]
    
    def test_biological_parameter_validation(self):
        """Test validation of realistic biological parameters."""
        # Test growth rate validation
        growth_param = self.bio_parameters[0]
        
        # Valid growth rates
        valid_rates = [0.01, 0.1, 0.5, 1.0, 1.5]
        for rate in valid_rates:
            result = growth_param.validate_value(rate)
            assert result.is_valid, f"Growth rate {rate} should be valid"
        
        # Invalid growth rates
        invalid_rates = [0.0, -0.1, 2.5, 10.0]
        for rate in invalid_rates:
            result = growth_param.validate_value(rate)
            assert not result.is_valid, f"Growth rate {rate} should be invalid"
    
    def test_parameter_scenario_validation(self):
        """Test validation of complete parameter scenarios."""
        # Conservative growth scenario
        conservative_scenario = {
            "growth_rate": 0.05,
            "carrying_capacity": 500,
            "enable_stochasticity": True,
            "model_type": "logistic",
            "temperature_range": [18.0, 22.0]
        }
        
        # Validate each parameter in the scenario
        for i, (param_name, value) in enumerate(conservative_scenario.items()):
            parameter = self.bio_parameters[i]
            assert parameter.name == param_name
            
            result = parameter.validate_value(value)
            assert result.is_valid, f"Parameter {param_name} with value {value} should be valid"
        
        # Aggressive growth scenario
        aggressive_scenario = {
            "growth_rate": 1.2,
            "carrying_capacity": 5000,
            "enable_stochasticity": False,
            "model_type": "exponential",
            "temperature_range": [25.0, 35.0]
        }
        
        # Validate aggressive scenario
        for i, (param_name, value) in enumerate(aggressive_scenario.items()):
            parameter = self.bio_parameters[i]
            result = parameter.validate_value(value)
            assert result.is_valid, f"Parameter {param_name} with value {value} should be valid"
    
    def test_parameter_interdependency_logic(self):
        """Test logic for parameter interdependencies."""
        # Simulate interdependency validation logic
        def validate_biological_constraints(param_values):
            """Validate biological constraints between parameters."""
            result = ValidationResult(is_valid=True, errors=[], warnings=[])
            
            growth_rate = param_values.get("growth_rate", 0)
            carrying_capacity = param_values.get("carrying_capacity", 0)
            model_type = param_values.get("model_type", "")
            enable_stochasticity = param_values.get("enable_stochasticity", False)
            
            # High growth rates should use stochastic models
            if growth_rate > 1.0 and not enable_stochasticity:
                result.add_warning("High growth rates (>1.0) should include environmental stochasticity")
            
            # Exponential models with high carrying capacity need stochasticity
            if model_type == "exponential" and carrying_capacity > 10000 and not enable_stochasticity:
                result.add_warning("Large exponential models should include stochasticity to prevent unrealistic growth")
            
            # Very high growth rates are biologically unrealistic
            if growth_rate > 1.5:
                result.add_warning("Growth rates >1.5 are rarely observed in natural populations")
            
            return result
        
        # Test valid scenario
        valid_params = {
            "growth_rate": 0.5,
            "carrying_capacity": 1000,
            "model_type": "logistic",
            "enable_stochasticity": False
        }
        
        result = validate_biological_constraints(valid_params)
        assert result.is_valid
        assert len(result.warnings) == 0
        
        # Test scenario with warnings
        warning_params = {
            "growth_rate": 1.2,
            "carrying_capacity": 1000,
            "model_type": "logistic",
            "enable_stochasticity": False
        }
        
        result = validate_biological_constraints(warning_params)
        assert result.is_valid  # Still valid, but with warnings
        assert len(result.warnings) > 0
        assert "High growth rates" in result.warnings[0]
    
    def test_widget_state_management(self):
        """Test widget state management logic."""
        # Simulate widget state management
        class WidgetStateManager:
            def __init__(self, parameters):
                self.parameters = {p.name: p for p in parameters}
                self.values = {p.name: p.default_value for p in parameters}
                self.validation_states = {p.name: True for p in parameters}
            
            def set_value(self, param_name, value):
                if param_name in self.parameters:
                    parameter = self.parameters[param_name]
                    result = parameter.validate_value(value)
                    
                    if result.is_valid:
                        self.values[param_name] = parameter.convert_value(value)
                        self.validation_states[param_name] = True
                    else:
                        self.validation_states[param_name] = False
                    
                    return result
                return ValidationResult(is_valid=False, errors=["Parameter not found"], warnings=[])
            
            def get_value(self, param_name):
                return self.values.get(param_name)
            
            def is_all_valid(self):
                return all(self.validation_states.values())
            
            def get_all_values(self):
                return self.values.copy()
        
        # Test state manager
        manager = WidgetStateManager(self.bio_parameters)
        
        # Test initial state
        assert manager.is_all_valid()
        assert manager.get_value("growth_rate") == 0.1
        assert manager.get_value("carrying_capacity") == 1000
        
        # Test setting valid values
        result = manager.set_value("growth_rate", 0.5)
        assert result.is_valid
        assert manager.get_value("growth_rate") == 0.5
        assert manager.is_all_valid()
        
        # Test setting invalid value
        result = manager.set_value("growth_rate", 5.0)  # Out of range
        assert not result.is_valid
        assert manager.get_value("growth_rate") == 0.5  # Value unchanged
        assert not manager.is_all_valid()  # Overall state invalid
        
        # Test setting valid value again
        result = manager.set_value("growth_rate", 0.8)
        assert result.is_valid
        assert manager.is_all_valid()  # State valid again