"""
Unit tests for enzyme kinetics models.
"""
import pytest
import numpy as np
from models.enzyme_kinetics import MichaelisMentenModel, CompetitiveInhibitionModel, AllostericModel
from models.base import ValidationResult


class TestMichaelisMentenModel:
    """Test cases for the MichaelisMentenModel."""
    
    def test_model_interface(self):
        """Test that the model implements the interface correctly."""
        model = MichaelisMentenModel()
        
        assert model.get_name() == "Michaelis-Menten Kinetics"
        assert "enzyme" in model.get_description().lower()
        assert "kinetics" in model.get_description().lower()
        
        params = model.get_parameters()
        param_names = [p.name for p in params]
        expected_params = ["initial_substrate", "enzyme_concentration", "vmax", "km"]
        
        for expected in expected_params:
            assert expected in param_names
    
    def test_parameter_validation_valid(self):
        """Test parameter validation with valid parameters."""
        model = MichaelisMentenModel()
        params = {
            "initial_substrate": 10.0,
            "enzyme_concentration": 1.0,
            "vmax": 2.0,
            "km": 5.0,
            "time_span": 10.0,
            "time_points": 1000
        }
        
        result = model.validate_parameters(params)
        assert result.is_valid
        assert len(result.errors) == 0
    
    def test_parameter_validation_warnings(self):
        """Test parameter validation warnings."""
        model = MichaelisMentenModel()
        params = {
            "initial_substrate": 1.0,
            "enzyme_concentration": 1.0,
            "vmax": 2.0,
            "km": 50.0,  # Much larger than substrate
            "time_span": 10.0,
            "time_points": 1000
        }
        
        result = model.validate_parameters(params)
        assert result.is_valid
        assert len(result.warnings) > 0
        assert "much larger than initial substrate" in result.warnings[0]
    
    def test_simulation_basic(self):
        """Test basic simulation execution."""
        model = MichaelisMentenModel()
        params = {
            "initial_substrate": 10.0,
            "enzyme_concentration": 1.0,
            "vmax": 2.0,
            "km": 5.0,
            "time_span": 10.0,
            "time_points": 100
        }
        
        result = model.run_simulation(params)
        
        assert result.success
        assert result.model_name == "Michaelis-Menten Kinetics"
        assert "time" in result.data
        assert "substrate_concentration" in result.data
        assert "product_concentration" in result.data
        assert "reaction_velocity" in result.data
        assert len(result.data["time"]) == 100
    
    def test_simulation_conservation(self):
        """Test mass conservation in the simulation."""
        model = MichaelisMentenModel()
        params = {
            "initial_substrate": 10.0,
            "enzyme_concentration": 1.0,
            "vmax": 2.0,
            "km": 5.0,
            "time_span": 20.0,
            "time_points": 1000
        }
        
        result = model.run_simulation(params)
        
        assert result.success
        
        # Test mass conservation: [S] + [P] should equal initial [S]
        substrate = result.data["substrate_concentration"]
        product = result.data["product_concentration"]
        total_mass = substrate + product
        
        # Should conserve mass within numerical precision
        assert np.all(np.abs(total_mass - 10.0) < 0.01)
        
        # Test initial conditions
        assert abs(substrate[0] - 10.0) < 0.01
        assert abs(product[0] - 0.0) < 0.01
        
        # Test that substrate decreases and product increases
        assert substrate[-1] < substrate[0]
        assert product[-1] > product[0]
    
    def test_simulation_kinetic_behavior(self):
        """Test kinetic behavior matches Michaelis-Menten expectations."""
        model = MichaelisMentenModel()
        params = {
            "initial_substrate": 20.0,  # High substrate (>> Km)
            "enzyme_concentration": 1.0,
            "vmax": 2.0,
            "km": 1.0,  # Low Km
            "time_span": 5.0,
            "time_points": 1000
        }
        
        result = model.run_simulation(params)
        
        assert result.success
        
        # At high substrate concentrations, initial velocity should approach Vmax
        initial_velocity = result.data["reaction_velocity"][0]
        expected_initial_v = 2.0 * 20.0 / (1.0 + 20.0)  # Vmax * S0 / (Km + S0)
        assert abs(initial_velocity - expected_initial_v) < 0.1
        
        # Test metadata
        assert "initial_velocity" in result.metadata
        assert "catalytic_efficiency" in result.metadata
        assert abs(result.metadata["catalytic_efficiency"] - 2.0) < 0.1  # Vmax/Km


class TestCompetitiveInhibitionModel:
    """Test cases for the CompetitiveInhibitionModel."""
    
    def test_model_interface(self):
        """Test that the model implements the interface correctly."""
        model = CompetitiveInhibitionModel()
        
        assert model.get_name() == "Competitive Inhibition"
        assert "inhibition" in model.get_description().lower()
        assert "competitive" in model.get_description().lower()
        
        params = model.get_parameters()
        param_names = [p.name for p in params]
        expected_params = ["initial_substrate", "inhibitor_concentration", "vmax", "km", "ki"]
        
        for expected in expected_params:
            assert expected in param_names
    
    def test_parameter_validation_valid(self):
        """Test parameter validation with valid parameters."""
        model = CompetitiveInhibitionModel()
        params = {
            "initial_substrate": 10.0,
            "inhibitor_concentration": 2.0,
            "enzyme_concentration": 1.0,
            "vmax": 2.0,
            "km": 5.0,
            "ki": 1.0,
            "time_span": 10.0,
            "time_points": 1000
        }
        
        result = model.validate_parameters(params)
        assert result.is_valid
    
    def test_simulation_basic(self):
        """Test basic simulation execution."""
        model = CompetitiveInhibitionModel()
        params = {
            "initial_substrate": 10.0,
            "inhibitor_concentration": 2.0,
            "enzyme_concentration": 1.0,
            "vmax": 2.0,
            "km": 5.0,
            "ki": 1.0,
            "time_span": 10.0,
            "time_points": 100
        }
        
        result = model.run_simulation(params)
        
        assert result.success
        assert result.model_name == "Competitive Inhibition"
        assert "substrate_concentration" in result.data
        assert "product_concentration" in result.data
        assert "reaction_velocity" in result.data
    
    def test_inhibition_effect(self):
        """Test that inhibitor reduces reaction rate."""
        model = CompetitiveInhibitionModel()
        
        # Run simulation without inhibitor
        params_no_inhibitor = {
            "initial_substrate": 10.0,
            "inhibitor_concentration": 0.0,  # No inhibitor
            "enzyme_concentration": 1.0,
            "vmax": 2.0,
            "km": 5.0,
            "ki": 1.0,
            "time_span": 5.0,
            "time_points": 1000
        }
        
        result_no_inhibitor = model.run_simulation(params_no_inhibitor)
        
        # Run simulation with inhibitor
        params_with_inhibitor = params_no_inhibitor.copy()
        params_with_inhibitor["inhibitor_concentration"] = 5.0  # Strong inhibition
        
        result_with_inhibitor = model.run_simulation(params_with_inhibitor)
        
        assert result_no_inhibitor.success
        assert result_with_inhibitor.success
        
        # With inhibitor, less product should be formed
        product_no_inhibitor = result_no_inhibitor.data["product_concentration"][-1]
        product_with_inhibitor = result_with_inhibitor.data["product_concentration"][-1]
        
        assert product_with_inhibitor < product_no_inhibitor
        
        # Test apparent Km increase
        assert "apparent_km" in result_with_inhibitor.metadata
        assert result_with_inhibitor.metadata["apparent_km"] > 5.0  # Should be > original Km
        
        # Test inhibition metrics
        assert "percent_inhibition" in result_with_inhibitor.metadata
        assert result_with_inhibitor.metadata["percent_inhibition"] > 0


class TestAllostericModel:
    """Test cases for the AllostericModel."""
    
    def test_model_interface(self):
        """Test that the model implements the interface correctly."""
        model = AllostericModel()
        
        assert model.get_name() == "Allosteric Enzyme (Hill Model)"
        assert "allosteric" in model.get_description().lower()
        assert "cooperative" in model.get_description().lower()
        
        params = model.get_parameters()
        param_names = [p.name for p in params]
        expected_params = ["initial_substrate", "vmax", "k_half", "hill_coefficient"]
        
        for expected in expected_params:
            assert expected in param_names
    
    def test_parameter_validation_valid(self):
        """Test parameter validation with valid parameters."""
        model = AllostericModel()
        params = {
            "initial_substrate": 10.0,
            "enzyme_concentration": 1.0,
            "vmax": 2.0,
            "k_half": 5.0,
            "hill_coefficient": 2.0,
            "time_span": 10.0,
            "time_points": 1000
        }
        
        result = model.validate_parameters(params)
        assert result.is_valid
    
    def test_parameter_validation_warnings(self):
        """Test parameter validation warnings for Hill coefficient."""
        model = AllostericModel()
        params = {
            "initial_substrate": 10.0,
            "enzyme_concentration": 1.0,
            "vmax": 2.0,
            "k_half": 5.0,
            "hill_coefficient": 0.8,  # Negative cooperativity
            "time_span": 10.0,
            "time_points": 1000
        }
        
        result = model.validate_parameters(params)
        assert result.is_valid
        assert len(result.warnings) > 0
        assert "negative cooperativity" in result.warnings[0]
    
    def test_simulation_basic(self):
        """Test basic simulation execution."""
        model = AllostericModel()
        params = {
            "initial_substrate": 10.0,
            "enzyme_concentration": 1.0,
            "vmax": 2.0,
            "k_half": 5.0,
            "hill_coefficient": 2.0,
            "time_span": 10.0,
            "time_points": 100
        }
        
        result = model.run_simulation(params)
        
        assert result.success
        assert result.model_name == "Allosteric Enzyme (Hill Model)"
        assert "substrate_concentration" in result.data
        assert "product_concentration" in result.data
        assert "reaction_velocity" in result.data
    
    def test_cooperativity_effect(self):
        """Test that Hill coefficient affects kinetic behavior."""
        model = AllostericModel()
        
        # Test with Hill coefficient = 1 (Michaelis-Menten-like)
        params_n1 = {
            "initial_substrate": 10.0,
            "enzyme_concentration": 1.0,
            "vmax": 2.0,
            "k_half": 5.0,
            "hill_coefficient": 1.0,
            "time_span": 10.0,
            "time_points": 1000
        }
        
        result_n1 = model.run_simulation(params_n1)
        
        # Test with Hill coefficient = 3 (strong positive cooperativity)
        params_n3 = params_n1.copy()
        params_n3["hill_coefficient"] = 3.0
        
        result_n3 = model.run_simulation(params_n3)
        
        assert result_n1.success
        assert result_n3.success
        
        # With higher Hill coefficient, the transition should be sharper
        # This is reflected in the transition range ratio
        assert "transition_range_ratio" in result_n1.metadata
        assert "transition_range_ratio" in result_n3.metadata
        
        # Higher Hill coefficient should have smaller transition range (sharper transition)
        assert result_n3.metadata["transition_range_ratio"] < result_n1.metadata["transition_range_ratio"]
        
        # Test cooperativity classification
        assert result_n1.metadata["cooperativity_type"] == "none"
        assert result_n3.metadata["cooperativity_type"] == "positive"
    
    def test_hill_equation_accuracy(self):
        """Test that the Hill equation is implemented correctly."""
        model = AllostericModel()
        params = {
            "initial_substrate": 5.0,  # Equal to K_half
            "enzyme_concentration": 1.0,
            "vmax": 2.0,
            "k_half": 5.0,
            "hill_coefficient": 2.0,
            "time_span": 0.1,  # Very short time to test initial velocity
            "time_points": 10
        }
        
        result = model.run_simulation(params)
        
        assert result.success
        
        # At [S] = K_half, velocity should be Vmax/2 regardless of Hill coefficient
        initial_velocity = result.data["reaction_velocity"][0]
        expected_velocity = 2.0 / 2  # Vmax / 2
        
        assert abs(initial_velocity - expected_velocity) < 0.1
        
        # Test metadata values
        assert abs(result.metadata["k_half"] - 5.0) < 0.01
        assert abs(result.metadata["hill_coefficient"] - 2.0) < 0.01


if __name__ == "__main__":
    pytest.main([__file__])