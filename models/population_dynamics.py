"""
Population dynamics models for biological simulations.
"""
import numpy as np
from scipy.integrate import odeint
from typing import Dict, Any, List, Optional, Callable
from datetime import datetime

from .base import BiologicalModel, Parameter, ParameterType, ValidationResult, SimulationResult


class LogisticGrowthModel(BiologicalModel):
    """Logistic growth model for single species population dynamics."""
    
    def get_name(self) -> str:
        return "Logistic Growth"
    
    def get_description(self) -> str:
        return ("Single species population growth with carrying capacity. "
                "Models how populations grow exponentially initially but slow down "
                "as they approach environmental limits.")
    
    def get_parameters(self) -> List[Parameter]:
        return [
            Parameter(
                name="initial_population",
                description="Initial population size (N0)",
                parameter_type=ParameterType.FLOAT,
                default_value=10.0,
                min_value=0.1,
                max_value=1000.0
            ),
            Parameter(
                name="growth_rate",
                description="Intrinsic growth rate (r) - how fast the population grows",
                parameter_type=ParameterType.FLOAT,
                default_value=0.1,
                min_value=0.001,
                max_value=2.0
            ),
            Parameter(
                name="carrying_capacity",
                description="Carrying capacity (K) - maximum sustainable population",
                parameter_type=ParameterType.FLOAT,
                default_value=1000.0,
                min_value=1.0,
                max_value=10000.0
            ),
            Parameter(
                name="time_span",
                description="Total simulation time",
                parameter_type=ParameterType.FLOAT,
                default_value=50.0,
                min_value=1.0,
                max_value=200.0
            ),
            Parameter(
                name="time_points",
                description="Number of time points to simulate",
                parameter_type=ParameterType.INTEGER,
                default_value=1000,
                min_value=10,
                max_value=10000
            )
        ]
    
    def validate_parameters(self, params: Dict[str, Any]) -> ValidationResult:
        """Validate parameters for logistic growth model."""
        result = ValidationResult(is_valid=True, errors=[], warnings=[])
        
        # Validate each parameter individually
        for param in self.get_parameters():
            if param.name not in params:
                result.add_error(f"Missing required parameter: {param.name}")
            else:
                param_result = param.validate_value(params[param.name])
                result = result.merge(param_result)
        
        # Additional biological constraints
        if result.is_valid:
            if params["initial_population"] > params["carrying_capacity"]:
                result.add_warning("Initial population exceeds carrying capacity - population will decline")
            
            if params["growth_rate"] > 1.0:
                result.add_warning("Very high growth rate may lead to numerical instability")
        
        return result
    
    def _logistic_equation(self, N: float, t: float, r: float, K: float) -> float:
        """Logistic differential equation: dN/dt = rN(1 - N/K)"""
        return r * N * (1 - N / K)
    
    def run_simulation(self, params: Dict[str, Any], 
                      progress_callback: Optional[Callable[[float], None]] = None) -> SimulationResult:
        """Run logistic growth simulation."""
        start_time = datetime.now()
        
        try:
            # Extract parameters
            N0 = float(params["initial_population"])
            r = float(params["growth_rate"])
            K = float(params["carrying_capacity"])
            t_max = float(params["time_span"])
            n_points = int(params["time_points"])
            
            # Create time array
            t = np.linspace(0, t_max, n_points)
            
            if progress_callback:
                progress_callback(0.1)
            
            # Solve differential equation
            N = odeint(self._logistic_equation, N0, t, args=(r, K))
            
            if progress_callback:
                progress_callback(0.8)
            
            # Calculate additional metrics
            growth_rate_over_time = r * N.flatten() * (1 - N.flatten() / K)
            
            if progress_callback:
                progress_callback(1.0)
            
            execution_time = (datetime.now() - start_time).total_seconds()
            
            return SimulationResult(
                model_name=self.get_name(),
                parameters=params,
                timestamp=start_time,
                execution_time=execution_time,
                data={
                    "time": t,
                    "population": N.flatten(),
                    "growth_rate": growth_rate_over_time
                },
                metadata={
                    "equilibrium_population": float(K),
                    "max_growth_rate": float(r * K / 4),  # Maximum at N = K/2
                    "time_to_half_capacity": float(-np.log(N0 / (K - N0)) / r) if N0 < K else 0.0
                },
                success=True
            )
            
        except Exception as e:
            execution_time = (datetime.now() - start_time).total_seconds()
            return SimulationResult(
                model_name=self.get_name(),
                parameters=params,
                timestamp=start_time,
                execution_time=execution_time,
                data={},
                metadata={},
                success=False,
                error_message=str(e)
            )


class LotkaVolterraModel(BiologicalModel):
    """Lotka-Volterra predator-prey dynamics model."""
    
    def get_name(self) -> str:
        return "Lotka-Volterra Predator-Prey"
    
    def get_description(self) -> str:
        return ("Classic predator-prey model showing oscillatory dynamics. "
                "Models the interaction between predator and prey populations "
                "where prey growth is limited by predation and predator growth "
                "depends on prey availability.")
    
    def get_parameters(self) -> List[Parameter]:
        return [
            Parameter(
                name="initial_prey",
                description="Initial prey population size",
                parameter_type=ParameterType.FLOAT,
                default_value=40.0,
                min_value=1.0,
                max_value=1000.0
            ),
            Parameter(
                name="initial_predator",
                description="Initial predator population size",
                parameter_type=ParameterType.FLOAT,
                default_value=9.0,
                min_value=1.0,
                max_value=1000.0
            ),
            Parameter(
                name="prey_growth_rate",
                description="Prey intrinsic growth rate (α)",
                parameter_type=ParameterType.FLOAT,
                default_value=1.0,
                min_value=0.1,
                max_value=5.0
            ),
            Parameter(
                name="predation_rate",
                description="Predation rate coefficient (β)",
                parameter_type=ParameterType.FLOAT,
                default_value=0.075,
                min_value=0.001,
                max_value=1.0
            ),
            Parameter(
                name="predator_efficiency",
                description="Predator conversion efficiency (γ)",
                parameter_type=ParameterType.FLOAT,
                default_value=0.05,
                min_value=0.001,
                max_value=1.0
            ),
            Parameter(
                name="predator_death_rate",
                description="Predator death rate (δ)",
                parameter_type=ParameterType.FLOAT,
                default_value=0.5,
                min_value=0.01,
                max_value=2.0
            ),
            Parameter(
                name="time_span",
                description="Total simulation time",
                parameter_type=ParameterType.FLOAT,
                default_value=20.0,
                min_value=1.0,
                max_value=100.0
            ),
            Parameter(
                name="time_points",
                description="Number of time points to simulate",
                parameter_type=ParameterType.INTEGER,
                default_value=2000,
                min_value=100,
                max_value=10000
            )
        ]
    
    def validate_parameters(self, params: Dict[str, Any]) -> ValidationResult:
        """Validate parameters for Lotka-Volterra model."""
        result = ValidationResult(is_valid=True, errors=[], warnings=[])
        
        # Validate each parameter individually
        for param in self.get_parameters():
            if param.name not in params:
                result.add_error(f"Missing required parameter: {param.name}")
            else:
                param_result = param.validate_value(params[param.name])
                result = result.merge(param_result)
        
        # Additional biological constraints
        if result.is_valid:
            if params["predator_efficiency"] > params["predation_rate"]:
                result.add_warning("Predator efficiency higher than predation rate - check biological realism")
            
            if params["prey_growth_rate"] < params["predator_death_rate"]:
                result.add_warning("Low prey growth rate relative to predator death rate may lead to extinction")
        
        return result
    
    def _lotka_volterra_equations(self, populations: List[float], t: float, 
                                 alpha: float, beta: float, gamma: float, delta: float) -> List[float]:
        """Lotka-Volterra differential equations.
        
        dx/dt = αx - βxy  (prey equation)
        dy/dt = γβxy - δy  (predator equation)
        """
        x, y = populations
        dxdt = alpha * x - beta * x * y
        dydt = gamma * beta * x * y - delta * y
        return [dxdt, dydt]
    
    def run_simulation(self, params: Dict[str, Any], 
                      progress_callback: Optional[Callable[[float], None]] = None) -> SimulationResult:
        """Run Lotka-Volterra simulation."""
        start_time = datetime.now()
        
        try:
            # Extract parameters
            x0 = float(params["initial_prey"])
            y0 = float(params["initial_predator"])
            alpha = float(params["prey_growth_rate"])
            beta = float(params["predation_rate"])
            gamma = float(params["predator_efficiency"])
            delta = float(params["predator_death_rate"])
            t_max = float(params["time_span"])
            n_points = int(params["time_points"])
            
            # Create time array
            t = np.linspace(0, t_max, n_points)
            
            if progress_callback:
                progress_callback(0.1)
            
            # Solve differential equations
            initial_conditions = [x0, y0]
            solution = odeint(self._lotka_volterra_equations, initial_conditions, t, 
                            args=(alpha, beta, gamma, delta))
            
            if progress_callback:
                progress_callback(0.8)
            
            prey_population = solution[:, 0]
            predator_population = solution[:, 1]
            
            # Calculate phase space trajectory and conserved quantity
            # H = γβx + δln(x) + βy + αln(y) (approximately conserved)
            conserved_quantity = (gamma * beta * prey_population + delta * np.log(prey_population) + 
                                beta * predator_population + alpha * np.log(predator_population))
            
            if progress_callback:
                progress_callback(1.0)
            
            execution_time = (datetime.now() - start_time).total_seconds()
            
            return SimulationResult(
                model_name=self.get_name(),
                parameters=params,
                timestamp=start_time,
                execution_time=execution_time,
                data={
                    "time": t,
                    "prey_population": prey_population,
                    "predator_population": predator_population,
                    "conserved_quantity": conserved_quantity
                },
                metadata={
                    "equilibrium_prey": float(delta / (gamma * beta)),
                    "equilibrium_predator": float(alpha / beta),
                    "period_estimate": float(2 * np.pi / np.sqrt(alpha * delta)),
                    "max_prey": float(np.max(prey_population)),
                    "max_predator": float(np.max(predator_population))
                },
                success=True
            )
            
        except Exception as e:
            execution_time = (datetime.now() - start_time).total_seconds()
            return SimulationResult(
                model_name=self.get_name(),
                parameters=params,
                timestamp=start_time,
                execution_time=execution_time,
                data={},
                metadata={},
                success=False,
                error_message=str(e)
            )


class SIRModel(BiologicalModel):
    """SIR (Susceptible-Infected-Recovered) epidemic model."""
    
    def get_name(self) -> str:
        return "SIR Epidemic Model"
    
    def get_description(self) -> str:
        return ("Compartmental model for infectious disease spread. "
                "Tracks the flow of individuals between Susceptible, Infected, "
                "and Recovered compartments in a population.")
    
    def get_parameters(self) -> List[Parameter]:
        return [
            Parameter(
                name="total_population",
                description="Total population size (N)",
                parameter_type=ParameterType.FLOAT,
                default_value=1000.0,
                min_value=100.0,
                max_value=1000000.0
            ),
            Parameter(
                name="initial_infected",
                description="Initial number of infected individuals",
                parameter_type=ParameterType.FLOAT,
                default_value=1.0,
                min_value=1.0,
                max_value=1000.0
            ),
            Parameter(
                name="transmission_rate",
                description="Transmission rate (β) - contacts per day × probability of transmission",
                parameter_type=ParameterType.FLOAT,
                default_value=0.3,
                min_value=0.01,
                max_value=2.0
            ),
            Parameter(
                name="recovery_rate",
                description="Recovery rate (γ) - 1/infectious period in days",
                parameter_type=ParameterType.FLOAT,
                default_value=0.1,
                min_value=0.01,
                max_value=1.0
            ),
            Parameter(
                name="time_span",
                description="Total simulation time (days)",
                parameter_type=ParameterType.FLOAT,
                default_value=200.0,
                min_value=10.0,
                max_value=1000.0
            ),
            Parameter(
                name="time_points",
                description="Number of time points to simulate",
                parameter_type=ParameterType.INTEGER,
                default_value=2000,
                min_value=100,
                max_value=10000
            )
        ]
    
    def validate_parameters(self, params: Dict[str, Any]) -> ValidationResult:
        """Validate parameters for SIR model."""
        result = ValidationResult(is_valid=True, errors=[], warnings=[])
        
        # Validate each parameter individually
        for param in self.get_parameters():
            if param.name not in params:
                result.add_error(f"Missing required parameter: {param.name}")
            else:
                param_result = param.validate_value(params[param.name])
                result = result.merge(param_result)
        
        # Additional biological constraints
        if result.is_valid:
            if params["initial_infected"] >= params["total_population"]:
                result.add_error("Initial infected cannot exceed total population")
            
            # Calculate basic reproduction number R0
            R0 = params["transmission_rate"] / params["recovery_rate"]
            if R0 <= 1.0:
                result.add_warning(f"R0 = {R0:.2f} ≤ 1: epidemic may not occur")
            elif R0 > 10.0:
                result.add_warning(f"R0 = {R0:.2f} is very high - may indicate unrealistic parameters")
        
        return result
    
    def _sir_equations(self, compartments: List[float], t: float, 
                      beta: float, gamma: float, N: float) -> List[float]:
        """SIR differential equations.
        
        dS/dt = -βSI/N
        dI/dt = βSI/N - γI
        dR/dt = γI
        """
        S, I, R = compartments
        dSdt = -beta * S * I / N
        dIdt = beta * S * I / N - gamma * I
        dRdt = gamma * I
        return [dSdt, dIdt, dRdt]
    
    def run_simulation(self, params: Dict[str, Any], 
                      progress_callback: Optional[Callable[[float], None]] = None) -> SimulationResult:
        """Run SIR epidemic simulation."""
        start_time = datetime.now()
        
        try:
            # Extract parameters
            N = float(params["total_population"])
            I0 = float(params["initial_infected"])
            S0 = N - I0  # Initially all susceptible except infected
            R0 = 0.0     # Initially no recovered
            beta = float(params["transmission_rate"])
            gamma = float(params["recovery_rate"])
            t_max = float(params["time_span"])
            n_points = int(params["time_points"])
            
            # Create time array
            t = np.linspace(0, t_max, n_points)
            
            if progress_callback:
                progress_callback(0.1)
            
            # Solve differential equations
            initial_conditions = [S0, I0, R0]
            solution = odeint(self._sir_equations, initial_conditions, t, args=(beta, gamma, N))
            
            if progress_callback:
                progress_callback(0.8)
            
            S = solution[:, 0]
            I = solution[:, 1]
            R = solution[:, 2]
            
            # Calculate additional metrics
            basic_reproduction_number = beta / gamma
            herd_immunity_threshold = 1 - 1/basic_reproduction_number if basic_reproduction_number > 1 else 0
            peak_infected_idx = np.argmax(I)
            peak_infected_time = t[peak_infected_idx]
            peak_infected_count = I[peak_infected_idx]
            final_attack_rate = R[-1] / N
            
            if progress_callback:
                progress_callback(1.0)
            
            execution_time = (datetime.now() - start_time).total_seconds()
            
            return SimulationResult(
                model_name=self.get_name(),
                parameters=params,
                timestamp=start_time,
                execution_time=execution_time,
                data={
                    "time": t,
                    "susceptible": S,
                    "infected": I,
                    "recovered": R,
                    "incidence": beta * S * I / N  # New infections per day
                },
                metadata={
                    "basic_reproduction_number": float(basic_reproduction_number),
                    "herd_immunity_threshold": float(herd_immunity_threshold),
                    "peak_infected_time": float(peak_infected_time),
                    "peak_infected_count": float(peak_infected_count),
                    "final_attack_rate": float(final_attack_rate),
                    "total_infected": float(R[-1])
                },
                success=True
            )
            
        except Exception as e:
            execution_time = (datetime.now() - start_time).total_seconds()
            return SimulationResult(
                model_name=self.get_name(),
                parameters=params,
                timestamp=start_time,
                execution_time=execution_time,
                data={},
                metadata={},
                success=False,
                error_message=str(e)
            )