"""
Unit tests for population dynamics models.
"""
import pytest
import numpy as np
from models.population_dynamics import LogisticGrowthModel, LotkaVolterraModel, SIRModel
from models.base import ValidationResult


class TestLogisticGrowthModel:
    """Test cases for the LogisticGrowthModel."""
    
    def test_model_interface(self):
        """Test that the model implements the interface correctly."""
        model = LogisticGrowthModel()
        
        assert model.get_name() == "Logistic Growth"
        assert "carrying capacity" in model.get_description().lower()
        
        params = model.get_parameters()
        param_names = [p.name for p in params]
        expected_params = ["initial_population", "growth_rate", "carrying_capacity", "time_span", "time_points"]
        
        for expected in expected_params:
            assert expected in param_names
    
    def test_parameter_validation_valid(self):
        """Test parameter validation with valid parameters."""
        model = LogisticGrowthModel()
        params = {
            "initial_population": 10.0,
            "growth_rate": 0.1,
            "carrying_capacity": 1000.0,
            "time_span": 50.0,
            "time_points": 1000
        }
        
        result = model.validate_parameters(params)
        assert result.is_valid
        assert len(result.errors) == 0
    
    def test_parameter_validation_missing(self):
        """Test parameter validation with missing parameters."""
        model = LogisticGrowthModel()
        params = {"initial_population": 10.0}  # Missing other required params
        
        result = model.validate_parameters(params)
        assert not result.is_valid
        assert len(result.errors) > 0
    
    def test_parameter_validation_warnings(self):
        """Test parameter validation warnings."""
        model = LogisticGrowthModel()
        params = {
            "initial_population": 1500.0,  # Above carrying capacity
            "growth_rate": 0.1,
            "carrying_capacity": 1000.0,
            "time_span": 50.0,
            "time_points": 1000
        }
        
        result = model.validate_parameters(params)
        assert result.is_valid  # Still valid, just warnings
        assert len(result.warnings) > 0
        assert "exceeds carrying capacity" in result.warnings[0]
    
    def test_simulation_basic(self):
        """Test basic simulation execution."""
        model = LogisticGrowthModel()
        params = {
            "initial_population": 10.0,
            "growth_rate": 0.1,
            "carrying_capacity": 1000.0,
            "time_span": 50.0,
            "time_points": 100
        }
        
        result = model.run_simulation(params)
        
        assert result.success
        assert result.model_name == "Logistic Growth"
        assert "time" in result.data
        assert "population" in result.data
        assert len(result.data["time"]) == 100
        assert len(result.data["population"]) == 100
    
    def test_simulation_mathematical_accuracy(self):
        """Test mathematical accuracy of logistic growth."""
        model = LogisticGrowthModel()
        params = {
            "initial_population": 10.0,
            "growth_rate": 0.1,
            "carrying_capacity": 1000.0,
            "time_span": 100.0,
            "time_points": 1000
        }
        
        result = model.run_simulation(params)
        
        assert result.success
        
        # Test initial condition
        assert abs(result.data["population"][0] - 10.0) < 0.1
        
        # Test that population approaches carrying capacity
        final_population = result.data["population"][-1]
        assert abs(final_population - 1000.0) < 10.0  # Within 1% of carrying capacity
        
        # Test that population is monotonically increasing (for this case)
        population = result.data["population"]
        assert np.all(np.diff(population) >= 0)
        
        # Test metadata
        assert "equilibrium_population" in result.metadata
        assert abs(result.metadata["equilibrium_population"] - 1000.0) < 0.1
    
    def test_progress_callback(self):
        """Test that progress callback is called."""
        model = LogisticGrowthModel()
        params = {
            "initial_population": 10.0,
            "growth_rate": 0.1,
            "carrying_capacity": 1000.0,
            "time_span": 10.0,
            "time_points": 100
        }
        
        progress_values = []
        def progress_callback(progress):
            progress_values.append(progress)
        
        result = model.run_simulation(params, progress_callback)
        
        assert result.success
        assert len(progress_values) > 0
        assert 1.0 in progress_values  # Should reach 100%


class TestLotkaVolterraModel:
    """Test cases for the LotkaVolterraModel."""
    
    def test_model_interface(self):
        """Test that the model implements the interface correctly."""
        model = LotkaVolterraModel()
        
        assert model.get_name() == "Lotka-Volterra Predator-Prey"
        assert "predator" in model.get_description().lower()
        assert "prey" in model.get_description().lower()
        
        params = model.get_parameters()
        param_names = [p.name for p in params]
        expected_params = ["initial_prey", "initial_predator", "prey_growth_rate", 
                          "predation_rate", "predator_efficiency", "predator_death_rate"]
        
        for expected in expected_params:
            assert expected in param_names
    
    def test_parameter_validation_valid(self):
        """Test parameter validation with valid parameters."""
        model = LotkaVolterraModel()
        params = {
            "initial_prey": 40.0,
            "initial_predator": 9.0,
            "prey_growth_rate": 1.0,
            "predation_rate": 0.075,
            "predator_efficiency": 0.05,
            "predator_death_rate": 0.5,
            "time_span": 20.0,
            "time_points": 1000
        }
        
        result = model.validate_parameters(params)
        assert result.is_valid
    
    def test_simulation_basic(self):
        """Test basic simulation execution."""
        model = LotkaVolterraModel()
        params = {
            "initial_prey": 40.0,
            "initial_predator": 9.0,
            "prey_growth_rate": 1.0,
            "predation_rate": 0.075,
            "predator_efficiency": 0.05,
            "predator_death_rate": 0.5,
            "time_span": 20.0,
            "time_points": 1000
        }
        
        result = model.run_simulation(params)
        
        assert result.success
        assert result.model_name == "Lotka-Volterra Predator-Prey"
        assert "time" in result.data
        assert "prey_population" in result.data
        assert "predator_population" in result.data
        assert len(result.data["time"]) == 1000
    
    def test_simulation_oscillatory_behavior(self):
        """Test that the model produces oscillatory behavior."""
        model = LotkaVolterraModel()
        params = {
            "initial_prey": 40.0,
            "initial_predator": 9.0,
            "prey_growth_rate": 1.0,
            "predation_rate": 0.075,
            "predator_efficiency": 0.05,
            "predator_death_rate": 0.5,
            "time_span": 30.0,
            "time_points": 3000
        }
        
        result = model.run_simulation(params)
        
        assert result.success
        
        # Test initial conditions
        assert abs(result.data["prey_population"][0] - 40.0) < 0.1
        assert abs(result.data["predator_population"][0] - 9.0) < 0.1
        
        # Test oscillatory behavior - populations should have multiple peaks
        prey = result.data["prey_population"]
        predator = result.data["predator_population"]
        
        # Find peaks (local maxima)
        prey_peaks = []
        predator_peaks = []
        
        for i in range(1, len(prey) - 1):
            if prey[i] > prey[i-1] and prey[i] > prey[i+1]:
                prey_peaks.append(i)
            if predator[i] > predator[i-1] and predator[i] > predator[i+1]:
                predator_peaks.append(i)
        
        # Should have multiple oscillations
        assert len(prey_peaks) >= 2
        assert len(predator_peaks) >= 2
        
        # Test equilibrium values in metadata
        assert "equilibrium_prey" in result.metadata
        assert "equilibrium_predator" in result.metadata


class TestSIRModel:
    """Test cases for the SIR epidemic model."""
    
    def test_model_interface(self):
        """Test that the model implements the interface correctly."""
        model = SIRModel()
        
        assert model.get_name() == "SIR Epidemic Model"
        assert "epidemic" in model.get_description().lower()
        
        params = model.get_parameters()
        param_names = [p.name for p in params]
        expected_params = ["total_population", "initial_infected", "transmission_rate", "recovery_rate"]
        
        for expected in expected_params:
            assert expected in param_names
    
    def test_parameter_validation_valid(self):
        """Test parameter validation with valid parameters."""
        model = SIRModel()
        params = {
            "total_population": 1000.0,
            "initial_infected": 1.0,
            "transmission_rate": 0.3,
            "recovery_rate": 0.1,
            "time_span": 200.0,
            "time_points": 1000
        }
        
        result = model.validate_parameters(params)
        assert result.is_valid
    
    def test_parameter_validation_r0_warning(self):
        """Test R0 calculation and warnings."""
        model = SIRModel()
        params = {
            "total_population": 1000.0,
            "initial_infected": 1.0,
            "transmission_rate": 0.05,  # Low transmission rate
            "recovery_rate": 0.1,       # R0 = 0.5 < 1
            "time_span": 200.0,
            "time_points": 1000
        }
        
        result = model.validate_parameters(params)
        assert result.is_valid
        assert len(result.warnings) > 0
        assert "R0" in result.warnings[0]
    
    def test_simulation_basic(self):
        """Test basic simulation execution."""
        model = SIRModel()
        params = {
            "total_population": 1000.0,
            "initial_infected": 1.0,
            "transmission_rate": 0.3,
            "recovery_rate": 0.1,
            "time_span": 200.0,
            "time_points": 1000
        }
        
        result = model.run_simulation(params)
        
        assert result.success
        assert result.model_name == "SIR Epidemic Model"
        assert "time" in result.data
        assert "susceptible" in result.data
        assert "infected" in result.data
        assert "recovered" in result.data
        assert len(result.data["time"]) == 1000
    
    def test_simulation_conservation(self):
        """Test that total population is conserved."""
        model = SIRModel()
        params = {
            "total_population": 1000.0,
            "initial_infected": 5.0,
            "transmission_rate": 0.3,
            "recovery_rate": 0.1,
            "time_span": 200.0,
            "time_points": 1000
        }
        
        result = model.run_simulation(params)
        
        assert result.success
        
        # Test population conservation
        S = result.data["susceptible"]
        I = result.data["infected"]
        R = result.data["recovered"]
        total_pop = S + I + R
        
        # Total population should remain constant (within numerical precision)
        assert np.all(np.abs(total_pop - 1000.0) < 0.1)
        
        # Test initial conditions
        assert abs(S[0] - 995.0) < 0.1  # 1000 - 5 initial infected
        assert abs(I[0] - 5.0) < 0.1
        assert abs(R[0] - 0.0) < 0.1
    
    def test_simulation_epidemic_dynamics(self):
        """Test epidemic dynamics behavior."""
        model = SIRModel()
        params = {
            "total_population": 1000.0,
            "initial_infected": 1.0,
            "transmission_rate": 0.5,  # R0 = 5.0 > 1, should cause epidemic
            "recovery_rate": 0.1,
            "time_span": 100.0,
            "time_points": 1000
        }
        
        result = model.run_simulation(params)
        
        assert result.success
        
        I = result.data["infected"]
        R = result.data["recovered"]
        
        # Infected should initially increase, then decrease
        peak_idx = np.argmax(I)
        assert peak_idx > 10  # Peak should not be at the beginning
        assert peak_idx < len(I) - 10  # Peak should not be at the end
        
        # Final recovered should be > initial infected (epidemic occurred)
        assert R[-1] > 10.0  # Significant portion of population infected
        
        # Test metadata
        assert "basic_reproduction_number" in result.metadata
        assert abs(result.metadata["basic_reproduction_number"] - 5.0) < 0.1
        assert "peak_infected_count" in result.metadata
        assert result.metadata["peak_infected_count"] > 1.0


if __name__ == "__main__":
    pytest.main([__file__])