"""
Unit tests for Parameter and ParameterType validation logic.
"""
import pytest
from models.base import Parameter, ParameterType, ValidationResult


class TestParameterType:
    """Test ParameterType enum."""
    
    def test_parameter_type_values(self):
        """Test that all expected parameter types are defined."""
        assert ParameterType.FLOAT.value == "float"
        assert ParameterType.INTEGER.value == "integer"
        assert ParameterType.BOOLEAN.value == "boolean"
        assert ParameterType.CHOICE.value == "choice"
        assert ParameterType.RANGE.value == "range"


class TestParameter:
    """Test Parameter class validation methods."""
    
    def test_float_parameter_validation_valid(self):
        """Test valid float parameter validation."""
        param = Parameter(
            name="test_float",
            description="Test float parameter",
            parameter_type=ParameterType.FLOAT,
            default_value=5.0,
            min_value=0.0,
            max_value=10.0
        )
        
        # Valid values
        result = param.validate_value(5.0)
        assert result.is_valid
        assert len(result.errors) == 0
        
        result = param.validate_value("7.5")  # String that can be converted
        assert result.is_valid
        
        result = param.validate_value(0.0)  # Boundary value
        assert result.is_valid
        
        result = param.validate_value(10.0)  # Boundary value
        assert result.is_valid
    
    def test_float_parameter_validation_invalid(self):
        """Test invalid float parameter validation."""
        param = Parameter(
            name="test_float",
            description="Test float parameter",
            parameter_type=ParameterType.FLOAT,
            default_value=5.0,
            min_value=0.0,
            max_value=10.0
        )
        
        # Invalid type
        result = param.validate_value("not_a_number")
        assert not result.is_valid
        assert "cannot be converted to float" in result.errors[0]
        
        # Below minimum
        result = param.validate_value(-1.0)
        assert not result.is_valid
        assert "below minimum" in result.errors[0]
        
        # Above maximum
        result = param.validate_value(11.0)
        assert not result.is_valid
        assert "above maximum" in result.errors[0]
    
    def test_integer_parameter_validation_valid(self):
        """Test valid integer parameter validation."""
        param = Parameter(
            name="test_int",
            description="Test integer parameter",
            parameter_type=ParameterType.INTEGER,
            default_value=5,
            min_value=1,
            max_value=100
        )
        
        # Valid values
        result = param.validate_value(50)
        assert result.is_valid
        
        result = param.validate_value("25")  # String that can be converted
        assert result.is_valid
        
        result = param.validate_value(1)  # Boundary value
        assert result.is_valid
        
        result = param.validate_value(100)  # Boundary value
        assert result.is_valid
    
    def test_integer_parameter_validation_invalid(self):
        """Test invalid integer parameter validation."""
        param = Parameter(
            name="test_int",
            description="Test integer parameter",
            parameter_type=ParameterType.INTEGER,
            default_value=5,
            min_value=1,
            max_value=100
        )
        
        # Invalid type
        result = param.validate_value("not_a_number")
        assert not result.is_valid
        assert "cannot be converted to integer" in result.errors[0]
        
        # Below minimum
        result = param.validate_value(0)
        assert not result.is_valid
        assert "below minimum" in result.errors[0]
        
        # Above maximum
        result = param.validate_value(101)
        assert not result.is_valid
        assert "above maximum" in result.errors[0]
    
    def test_boolean_parameter_validation_valid(self):
        """Test valid boolean parameter validation."""
        param = Parameter(
            name="test_bool",
            description="Test boolean parameter",
            parameter_type=ParameterType.BOOLEAN,
            default_value=True
        )
        
        # Valid boolean values
        valid_values = [True, False, 0, 1, "true", "false", "True", "False"]
        for value in valid_values:
            result = param.validate_value(value)
            assert result.is_valid, f"Value {value} should be valid"
    
    def test_boolean_parameter_validation_invalid(self):
        """Test invalid boolean parameter validation."""
        param = Parameter(
            name="test_bool",
            description="Test boolean parameter",
            parameter_type=ParameterType.BOOLEAN,
            default_value=True
        )
        
        # Invalid boolean values
        invalid_values = ["maybe", 2, -1, "yes", "no"]
        for value in invalid_values:
            result = param.validate_value(value)
            assert not result.is_valid, f"Value {value} should be invalid"
            assert "not a valid boolean" in result.errors[0]
    
    def test_choice_parameter_validation_valid(self):
        """Test valid choice parameter validation."""
        param = Parameter(
            name="test_choice",
            description="Test choice parameter",
            parameter_type=ParameterType.CHOICE,
            default_value="option1",
            choices=["option1", "option2", "option3"]
        )
        
        # Valid choices
        for choice in param.choices:
            result = param.validate_value(choice)
            assert result.is_valid
    
    def test_choice_parameter_validation_invalid(self):
        """Test invalid choice parameter validation."""
        param = Parameter(
            name="test_choice",
            description="Test choice parameter",
            parameter_type=ParameterType.CHOICE,
            default_value="option1",
            choices=["option1", "option2", "option3"]
        )
        
        # Invalid choice
        result = param.validate_value("invalid_option")
        assert not result.is_valid
        assert "not in allowed choices" in result.errors[0]
        
        # No choices defined
        param_no_choices = Parameter(
            name="test_choice",
            description="Test choice parameter",
            parameter_type=ParameterType.CHOICE,
            default_value="option1"
        )
        result = param_no_choices.validate_value("anything")
        assert not result.is_valid
        assert "No choices defined" in result.errors[0]
    
    def test_range_parameter_validation_valid(self):
        """Test valid range parameter validation."""
        param = Parameter(
            name="test_range",
            description="Test range parameter",
            parameter_type=ParameterType.RANGE,
            default_value=[0.0, 10.0],
            min_value=0.0,
            max_value=100.0
        )
        
        # Valid ranges
        valid_ranges = [[1.0, 5.0], (2.0, 8.0), [0.0, 100.0]]
        for range_val in valid_ranges:
            result = param.validate_value(range_val)
            assert result.is_valid, f"Range {range_val} should be valid"
    
    def test_range_parameter_validation_invalid(self):
        """Test invalid range parameter validation."""
        param = Parameter(
            name="test_range",
            description="Test range parameter",
            parameter_type=ParameterType.RANGE,
            default_value=[0.0, 10.0],
            min_value=0.0,
            max_value=100.0
        )
        
        # Invalid format
        result = param.validate_value("not_a_range")
        assert not result.is_valid
        assert "must be a list or tuple of two values" in result.errors[0]
        
        result = param.validate_value([1.0])  # Only one value
        assert not result.is_valid
        assert "must be a list or tuple of two values" in result.errors[0]
        
        # Invalid order (min >= max)
        result = param.validate_value([10.0, 5.0])
        assert not result.is_valid
        assert "minimum must be less than maximum" in result.errors[0]
        
        # Out of bounds
        result = param.validate_value([-1.0, 5.0])
        assert not result.is_valid
        assert "below parameter minimum" in result.errors[0]
        
        result = param.validate_value([5.0, 101.0])
        assert not result.is_valid
        assert "above parameter maximum" in result.errors[0]
        
        # Non-numeric values
        result = param.validate_value(["a", "b"])
        assert not result.is_valid
        assert "must be numeric" in result.errors[0]
    
    def test_convert_value_float(self):
        """Test value conversion for float parameters."""
        param = Parameter(
            name="test_float",
            description="Test float parameter",
            parameter_type=ParameterType.FLOAT,
            default_value=5.0
        )
        
        assert param.convert_value("3.14") == 3.14
        assert param.convert_value(42) == 42.0
        assert param.convert_value(3.14) == 3.14
    
    def test_convert_value_integer(self):
        """Test value conversion for integer parameters."""
        param = Parameter(
            name="test_int",
            description="Test integer parameter",
            parameter_type=ParameterType.INTEGER,
            default_value=5
        )
        
        assert param.convert_value("42") == 42
        assert param.convert_value(3.14) == 3
        assert param.convert_value(42) == 42
    
    def test_convert_value_boolean(self):
        """Test value conversion for boolean parameters."""
        param = Parameter(
            name="test_bool",
            description="Test boolean parameter",
            parameter_type=ParameterType.BOOLEAN,
            default_value=True
        )
        
        assert param.convert_value(True) is True
        assert param.convert_value(False) is False
        assert param.convert_value(1) is True
        assert param.convert_value(0) is False
        assert param.convert_value("true") is True
        assert param.convert_value("false") is False
        assert param.convert_value("True") is True
        assert param.convert_value("False") is False
    
    def test_convert_value_choice(self):
        """Test value conversion for choice parameters."""
        param = Parameter(
            name="test_choice",
            description="Test choice parameter",
            parameter_type=ParameterType.CHOICE,
            default_value="option1",
            choices=["option1", "option2"]
        )
        
        assert param.convert_value("option1") == "option1"
        assert param.convert_value(123) == "123"
    
    def test_convert_value_range(self):
        """Test value conversion for range parameters."""
        param = Parameter(
            name="test_range",
            description="Test range parameter",
            parameter_type=ParameterType.RANGE,
            default_value=[0.0, 10.0]
        )
        
        assert param.convert_value([1, 5]) == [1.0, 5.0]
        assert param.convert_value((2.5, 7.5)) == [2.5, 7.5]
        
        with pytest.raises(ValueError):
            param.convert_value("invalid")


class TestValidationResult:
    """Test ValidationResult class methods."""
    
    def test_validation_result_creation(self):
        """Test ValidationResult creation and initialization."""
        result = ValidationResult(is_valid=True, errors=[], warnings=[])
        assert result.is_valid
        assert len(result.errors) == 0
        assert len(result.warnings) == 0
    
    def test_validation_result_post_init(self):
        """Test ValidationResult post-initialization."""
        result = ValidationResult(is_valid=True, errors=None, warnings=None)
        assert result.errors == []
        assert result.warnings == []
    
    def test_add_error(self):
        """Test adding errors to validation result."""
        result = ValidationResult(is_valid=True, errors=[], warnings=[])
        result.add_error("Test error")
        
        assert not result.is_valid
        assert "Test error" in result.errors
        assert len(result.errors) == 1
    
    def test_add_warning(self):
        """Test adding warnings to validation result."""
        result = ValidationResult(is_valid=True, errors=[], warnings=[])
        result.add_warning("Test warning")
        
        assert result.is_valid  # Should still be valid
        assert "Test warning" in result.warnings
        assert len(result.warnings) == 1
    
    def test_merge_validation_results(self):
        """Test merging validation results."""
        result1 = ValidationResult(is_valid=True, errors=[], warnings=["Warning 1"])
        result2 = ValidationResult(is_valid=False, errors=["Error 1"], warnings=["Warning 2"])
        
        merged = result1.merge(result2)
        
        assert not merged.is_valid  # Should be invalid if any result is invalid
        assert len(merged.errors) == 1
        assert len(merged.warnings) == 2
        assert "Error 1" in merged.errors
        assert "Warning 1" in merged.warnings
        assert "Warning 2" in merged.warnings
    
    def test_get_summary(self):
        """Test validation result summary generation."""
        # Valid with no warnings
        result = ValidationResult(is_valid=True, errors=[], warnings=[])
        assert result.get_summary() == "Valid"
        
        # Valid with warnings
        result = ValidationResult(is_valid=True, errors=[], warnings=["Warning"])
        assert "Valid with 1 warning(s)" in result.get_summary()
        
        # Invalid
        result = ValidationResult(is_valid=False, errors=["Error"], warnings=["Warning"])
        summary = result.get_summary()
        assert "Invalid" in summary
        assert "1 error(s)" in summary
        assert "1 warning(s)" in summary