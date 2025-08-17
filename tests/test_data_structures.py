"""
Unit tests for SimulationResult and ValidationResult data structures.
"""
import pytest
import numpy as np
from datetime import datetime
from models.base import SimulationResult, ValidationResult


class TestSimulationResult:
    """Test SimulationResult class methods."""
    
    def test_simulation_result_creation(self):
        """Test SimulationResult creation with valid data."""
        timestamp = datetime.now()
        data = {
            'time': np.array([0.0, 1.0, 2.0, 3.0]),
            'population': np.array([100.0, 150.0, 200.0, 180.0])
        }
        metadata = {'model_version': '1.0', 'solver': 'ode45'}
        parameters = {'growth_rate': 0.1, 'carrying_capacity': 1000}
        
        result = SimulationResult(
            model_name="LogisticGrowth",
            parameters=parameters,
            timestamp=timestamp,
            execution_time=2.5,
            data=data,
            metadata=metadata,
            success=True
        )
        
        assert result.model_name == "LogisticGrowth"
        assert result.parameters == parameters
        assert result.timestamp == timestamp
        assert result.execution_time == 2.5
        assert np.array_equal(result.data['time'], data['time'])
        assert np.array_equal(result.data['population'], data['population'])
        assert result.metadata == metadata
        assert result.success is True
        assert result.error_message is None
    
    def test_simulation_result_with_error(self):
        """Test SimulationResult creation with error."""
        result = SimulationResult(
            model_name="FailedModel",
            parameters={},
            timestamp=datetime.now(),
            execution_time=0.1,
            data={},
            metadata={},
            success=False,
            error_message="Parameter validation failed"
        )
        
        assert result.success is False
        assert result.error_message == "Parameter validation failed"
    
    def test_to_dict_serialization(self):
        """Test SimulationResult serialization to dictionary."""
        timestamp = datetime(2023, 1, 1, 12, 0, 0)
        data = {
            'time': np.array([0.0, 1.0, 2.0]),
            'value': np.array([10.0, 20.0, 30.0])
        }
        
        result = SimulationResult(
            model_name="TestModel",
            parameters={'param1': 1.0},
            timestamp=timestamp,
            execution_time=1.5,
            data=data,
            metadata={'version': '1.0'},
            success=True
        )
        
        result_dict = result.to_dict()
        
        assert result_dict['model_name'] == "TestModel"
        assert result_dict['parameters'] == {'param1': 1.0}
        assert result_dict['timestamp'] == timestamp.isoformat()
        assert result_dict['execution_time'] == 1.5
        assert result_dict['data']['time'] == [0.0, 1.0, 2.0]
        assert result_dict['data']['value'] == [10.0, 20.0, 30.0]
        assert result_dict['metadata'] == {'version': '1.0'}
        assert result_dict['success'] is True
        assert result_dict['error_message'] is None
    
    def test_from_dict_deserialization(self):
        """Test SimulationResult deserialization from dictionary."""
        timestamp_str = "2023-01-01T12:00:00"
        result_dict = {
            'model_name': "TestModel",
            'parameters': {'param1': 1.0},
            'timestamp': timestamp_str,
            'execution_time': 1.5,
            'data': {
                'time': [0.0, 1.0, 2.0],
                'value': [10.0, 20.0, 30.0]
            },
            'metadata': {'version': '1.0'},
            'success': True,
            'error_message': None
        }
        
        result = SimulationResult.from_dict(result_dict)
        
        assert result.model_name == "TestModel"
        assert result.parameters == {'param1': 1.0}
        assert result.timestamp == datetime.fromisoformat(timestamp_str)
        assert result.execution_time == 1.5
        assert np.array_equal(result.data['time'], np.array([0.0, 1.0, 2.0]))
        assert np.array_equal(result.data['value'], np.array([10.0, 20.0, 30.0]))
        assert result.metadata == {'version': '1.0'}
        assert result.success is True
        assert result.error_message is None
    
    def test_serialization_roundtrip(self):
        """Test that serialization and deserialization preserve data."""
        original_data = {
            'time': np.array([0.0, 0.1, 0.2, 0.3]),
            'concentration': np.array([1.0, 0.9, 0.8, 0.7])
        }
        
        original = SimulationResult(
            model_name="EnzymeKinetics",
            parameters={'km': 0.5, 'vmax': 2.0},
            timestamp=datetime.now(),
            execution_time=3.2,
            data=original_data,
            metadata={'solver': 'scipy.odeint'},
            success=True
        )
        
        # Serialize and deserialize
        serialized = original.to_dict()
        deserialized = SimulationResult.from_dict(serialized)
        
        # Check that all data is preserved
        assert deserialized.model_name == original.model_name
        assert deserialized.parameters == original.parameters
        assert deserialized.timestamp == original.timestamp
        assert deserialized.execution_time == original.execution_time
        assert deserialized.metadata == original.metadata
        assert deserialized.success == original.success
        assert deserialized.error_message == original.error_message
        
        # Check numpy arrays
        for key in original.data:
            assert np.array_equal(deserialized.data[key], original.data[key])
    
    def test_get_data_summary(self):
        """Test data summary generation."""
        data = {
            'time': np.array([0.0, 1.0, 2.0, 3.0, 4.0]),
            'population': np.array([100.0, 120.0, 140.0, 160.0, 180.0]),
            'empty': np.array([])
        }
        
        result = SimulationResult(
            model_name="TestModel",
            parameters={},
            timestamp=datetime.now(),
            execution_time=1.0,
            data=data,
            metadata={},
            success=True
        )
        
        summary = result.get_data_summary()
        
        # Check time summary
        assert summary['time']['length'] == 5
        assert summary['time']['min'] == 0.0
        assert summary['time']['max'] == 4.0
        assert summary['time']['mean'] == 2.0
        
        # Check population summary
        assert summary['population']['length'] == 5
        assert summary['population']['min'] == 100.0
        assert summary['population']['max'] == 180.0
        assert summary['population']['mean'] == 140.0
        
        # Check empty array
        assert summary['empty']['length'] == 0
    
    def test_get_execution_summary_success(self):
        """Test execution summary for successful simulation."""
        data = {
            'time': np.array([0.0, 1.0, 2.0]),
            'value': np.array([10.0, 20.0, 30.0])
        }
        
        result = SimulationResult(
            model_name="TestModel",
            parameters={},
            timestamp=datetime.now(),
            execution_time=2.5,
            data=data,
            metadata={},
            success=True
        )
        
        summary = result.get_execution_summary()
        
        assert "Success" in summary
        assert "2.50s" in summary
        assert "6 data points" in summary  # 3 + 3 data points
    
    def test_get_execution_summary_failure(self):
        """Test execution summary for failed simulation."""
        result = SimulationResult(
            model_name="TestModel",
            parameters={},
            timestamp=datetime.now(),
            execution_time=0.1,
            data={},
            metadata={},
            success=False,
            error_message="Invalid parameters"
        )
        
        summary = result.get_execution_summary()
        
        assert "Failed" in summary
        assert "0.10s" in summary
        assert "Invalid parameters" in summary


class TestValidationResultExtended:
    """Extended tests for ValidationResult class methods."""
    
    def test_validation_result_with_none_lists(self):
        """Test ValidationResult handles None values for errors and warnings."""
        result = ValidationResult(is_valid=True, errors=None, warnings=None)
        
        # Post-init should convert None to empty lists
        assert result.errors == []
        assert result.warnings == []
        assert result.is_valid is True
    
    def test_add_multiple_errors_and_warnings(self):
        """Test adding multiple errors and warnings."""
        result = ValidationResult(is_valid=True, errors=[], warnings=[])
        
        result.add_error("Error 1")
        result.add_error("Error 2")
        result.add_warning("Warning 1")
        result.add_warning("Warning 2")
        
        assert not result.is_valid  # Should become invalid after adding errors
        assert len(result.errors) == 2
        assert len(result.warnings) == 2
        assert "Error 1" in result.errors
        assert "Error 2" in result.errors
        assert "Warning 1" in result.warnings
        assert "Warning 2" in result.warnings
    
    def test_merge_multiple_validation_results(self):
        """Test merging multiple validation results."""
        result1 = ValidationResult(is_valid=True, errors=[], warnings=["W1"])
        result2 = ValidationResult(is_valid=True, errors=[], warnings=["W2"])
        result3 = ValidationResult(is_valid=False, errors=["E1"], warnings=["W3"])
        
        # Chain merging
        merged = result1.merge(result2).merge(result3)
        
        assert not merged.is_valid
        assert len(merged.errors) == 1
        assert len(merged.warnings) == 3
        assert "E1" in merged.errors
        assert "W1" in merged.warnings
        assert "W2" in merged.warnings
        assert "W3" in merged.warnings
    
    def test_merge_preserves_original_results(self):
        """Test that merging doesn't modify original results."""
        result1 = ValidationResult(is_valid=True, errors=[], warnings=["W1"])
        result2 = ValidationResult(is_valid=False, errors=["E1"], warnings=[])
        
        original_result1_warnings = result1.warnings.copy()
        original_result2_errors = result2.errors.copy()
        
        merged = result1.merge(result2)
        
        # Original results should be unchanged
        assert result1.warnings == original_result1_warnings
        assert result2.errors == original_result2_errors
        assert result1.is_valid is True
        assert result2.is_valid is False
        
        # Merged result should have combined data
        assert not merged.is_valid
        assert len(merged.errors) == 1
        assert len(merged.warnings) == 1
    
    def test_get_summary_variations(self):
        """Test different summary message variations."""
        # Valid with no warnings
        result = ValidationResult(is_valid=True, errors=[], warnings=[])
        assert result.get_summary() == "Valid"
        
        # Valid with single warning
        result = ValidationResult(is_valid=True, errors=[], warnings=["Warning"])
        assert result.get_summary() == "Valid with 1 warning(s)"
        
        # Valid with multiple warnings
        result = ValidationResult(is_valid=True, errors=[], warnings=["W1", "W2", "W3"])
        assert result.get_summary() == "Valid with 3 warning(s)"
        
        # Invalid with single error, no warnings
        result = ValidationResult(is_valid=False, errors=["Error"], warnings=[])
        assert result.get_summary() == "Invalid: 1 error(s), 0 warning(s)"
        
        # Invalid with multiple errors and warnings
        result = ValidationResult(is_valid=False, errors=["E1", "E2"], warnings=["W1", "W2", "W3"])
        assert result.get_summary() == "Invalid: 2 error(s), 3 warning(s)"
    
    def test_validation_result_immutability_through_merge(self):
        """Test that ValidationResult merge creates new instances."""
        result1 = ValidationResult(is_valid=True, errors=[], warnings=["W1"])
        result2 = ValidationResult(is_valid=False, errors=["E1"], warnings=[])
        
        merged = result1.merge(result2)
        
        # Should be different objects
        assert merged is not result1
        assert merged is not result2
        
        # Modifying merged shouldn't affect originals
        merged.add_error("New Error")
        assert len(result1.errors) == 0
        assert len(result2.errors) == 1  # Original error count
        assert len(merged.errors) == 2  # Original + new error