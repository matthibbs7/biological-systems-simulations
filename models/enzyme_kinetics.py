"""
Enzyme kinetics models for biological simulations.
"""
import numpy as np
from scipy.integrate import odeint
from typing import Dict, Any, List, Optional, Callable
from datetime import datetime

from .base import BiologicalModel, Parameter, ParameterType, ValidationResult, SimulationResult


class MichaelisMentenModel(BiologicalModel):
    """Michaelis-Menten enzyme kinetics model."""
    
    def get_name(self) -> str:
        return "Michaelis-Menten Kinetics"
    
    def get_description(self) -> str:
        return ("Classic enzyme kinetics model describing the rate of enzymatic reactions. "
                "Models the relationship between reaction velocity and substrate concentration "
                "with saturation kinetics.")
    
    def get_parameters(self) -> List[Parameter]:
        return [
            Parameter(
                name="initial_substrate",
                description="Initial substrate concentration [S]₀ (mM)",
                parameter_type=ParameterType.FLOAT,
                default_value=10.0,
                min_value=0.1,
                max_value=1000.0
            ),
            Parameter(
                name="enzyme_concentration",
                description="Total enzyme concentration [E]₀ (μM)",
                parameter_type=ParameterType.FLOAT,
                default_value=1.0,
                min_value=0.001,
                max_value=100.0
            ),
            Parameter(
                name="vmax",
                description="Maximum reaction velocity Vₘₐₓ (mM/min)",
                parameter_type=ParameterType.FLOAT,
                default_value=2.0,
                min_value=0.01,
                max_value=1000.0
            ),
            Parameter(
                name="km",
                description="Michaelis constant Kₘ (mM) - substrate concentration at half Vₘₐₓ",
                parameter_type=ParameterType.FLOAT,
                default_value=5.0,
                min_value=0.01,
                max_value=1000.0
            ),
            Parameter(
                name="time_span",
                description="Total simulation time (minutes)",
                parameter_type=ParameterType.FLOAT,
                default_value=10.0,
                min_value=0.1,
                max_value=100.0
            ),
            Parameter(
                name="time_points",
                description="Number of time points to simulate",
                parameter_type=ParameterType.INTEGER,
                default_value=1000,
                min_value=50,
                max_value=10000
            )
        ]
    
    def validate_parameters(self, params: Dict[str, Any]) -> ValidationResult:
        """Validate parameters for Michaelis-Menten model."""
        result = ValidationResult(is_valid=True, errors=[], warnings=[])
        
        # Validate each parameter individually
        for param in self.get_parameters():
            if param.name not in params:
                result.add_error(f"Missing required parameter: {param.name}")
            else:
                param_result = param.validate_value(params[param.name])
                result = result.merge(param_result)
        
        # Additional biochemical constraints
        if result.is_valid:
            # Check if Km is reasonable relative to initial substrate
            if params["km"] > 10 * params["initial_substrate"]:
                result.add_warning("Km much larger than initial substrate - reaction may be very slow")
            
            # Check if Vmax is reasonable relative to enzyme concentration
            # Typical kcat values are 1-10^6 s^-1, so Vmax = kcat * [E]
            expected_vmax_range = [0.001 * params["enzyme_concentration"], 
                                 1000 * params["enzyme_concentration"]]
            if params["vmax"] < expected_vmax_range[0]:
                result.add_warning("Vmax seems low relative to enzyme concentration")
            elif params["vmax"] > expected_vmax_range[1]:
                result.add_warning("Vmax seems high relative to enzyme concentration")
        
        return result
    
    def _michaelis_menten_equation(self, concentrations: List[float], t: float, 
                                  vmax: float, km: float) -> List[float]:
        """Michaelis-Menten differential equation.
        
        d[S]/dt = -Vmax * [S] / (Km + [S])
        d[P]/dt = Vmax * [S] / (Km + [S])
        """
        S, P = concentrations
        reaction_rate = vmax * S / (km + S)
        dSdt = -reaction_rate
        dPdt = reaction_rate
        return [dSdt, dPdt]
    
    def run_simulation(self, params: Dict[str, Any], 
                      progress_callback: Optional[Callable[[float], None]] = None) -> SimulationResult:
        """Run Michaelis-Menten simulation."""
        start_time = datetime.now()
        
        try:
            # Extract parameters
            S0 = float(params["initial_substrate"])
            E0 = float(params["enzyme_concentration"])
            vmax = float(params["vmax"])
            km = float(params["km"])
            t_max = float(params["time_span"])
            n_points = int(params["time_points"])
            
            # Create time array
            t = np.linspace(0, t_max, n_points)
            
            if progress_callback:
                progress_callback(0.1)
            
            # Solve differential equations
            initial_conditions = [S0, 0.0]  # [S]₀, [P]₀ = 0
            solution = odeint(self._michaelis_menten_equation, initial_conditions, t, 
                            args=(vmax, km))
            
            if progress_callback:
                progress_callback(0.8)
            
            substrate = solution[:, 0]
            product = solution[:, 1]
            
            # Calculate reaction velocity over time
            velocity = vmax * substrate / (km + substrate)
            
            # Calculate additional metrics
            initial_velocity = vmax * S0 / (km + S0)
            half_saturation_time = None
            
            # Find time when substrate reaches Km (if it does)
            km_indices = np.where(substrate <= km)[0]
            if len(km_indices) > 0:
                half_saturation_time = t[km_indices[0]]
            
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
                    "substrate_concentration": substrate,
                    "product_concentration": product,
                    "reaction_velocity": velocity
                },
                metadata={
                    "initial_velocity": float(initial_velocity),
                    "vmax": float(vmax),
                    "km": float(km),
                    "enzyme_concentration": float(E0),
                    "half_saturation_time": float(half_saturation_time) if half_saturation_time else None,
                    "final_conversion": float(product[-1] / S0 * 100),  # Percentage conversion
                    "catalytic_efficiency": float(vmax / km)  # kcat/Km approximation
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


class CompetitiveInhibitionModel(BiologicalModel):
    """Competitive inhibition enzyme kinetics model."""
    
    def get_name(self) -> str:
        return "Competitive Inhibition"
    
    def get_description(self) -> str:
        return ("Enzyme kinetics with competitive inhibition. Models how inhibitors "
                "that compete with substrate for the enzyme active site affect "
                "reaction kinetics by increasing the apparent Km.")
    
    def get_parameters(self) -> List[Parameter]:
        return [
            Parameter(
                name="initial_substrate",
                description="Initial substrate concentration [S]₀ (mM)",
                parameter_type=ParameterType.FLOAT,
                default_value=10.0,
                min_value=0.1,
                max_value=1000.0
            ),
            Parameter(
                name="inhibitor_concentration",
                description="Inhibitor concentration [I] (mM)",
                parameter_type=ParameterType.FLOAT,
                default_value=2.0,
                min_value=0.0,
                max_value=1000.0
            ),
            Parameter(
                name="enzyme_concentration",
                description="Total enzyme concentration [E]₀ (μM)",
                parameter_type=ParameterType.FLOAT,
                default_value=1.0,
                min_value=0.001,
                max_value=100.0
            ),
            Parameter(
                name="vmax",
                description="Maximum reaction velocity Vₘₐₓ (mM/min)",
                parameter_type=ParameterType.FLOAT,
                default_value=2.0,
                min_value=0.01,
                max_value=1000.0
            ),
            Parameter(
                name="km",
                description="Michaelis constant Kₘ (mM)",
                parameter_type=ParameterType.FLOAT,
                default_value=5.0,
                min_value=0.01,
                max_value=1000.0
            ),
            Parameter(
                name="ki",
                description="Inhibition constant Kᵢ (mM) - inhibitor binding affinity",
                parameter_type=ParameterType.FLOAT,
                default_value=1.0,
                min_value=0.001,
                max_value=1000.0
            ),
            Parameter(
                name="time_span",
                description="Total simulation time (minutes)",
                parameter_type=ParameterType.FLOAT,
                default_value=10.0,
                min_value=0.1,
                max_value=100.0
            ),
            Parameter(
                name="time_points",
                description="Number of time points to simulate",
                parameter_type=ParameterType.INTEGER,
                default_value=1000,
                min_value=50,
                max_value=10000
            )
        ]
    
    def validate_parameters(self, params: Dict[str, Any]) -> ValidationResult:
        """Validate parameters for competitive inhibition model."""
        result = ValidationResult(is_valid=True, errors=[], warnings=[])
        
        # Validate each parameter individually
        for param in self.get_parameters():
            if param.name not in params:
                result.add_error(f"Missing required parameter: {param.name}")
            else:
                param_result = param.validate_value(params[param.name])
                result = result.merge(param_result)
        
        # Additional biochemical constraints
        if result.is_valid:
            # Check inhibition strength
            inhibition_ratio = params["inhibitor_concentration"] / params["ki"]
            if inhibition_ratio < 0.1:
                result.add_warning("Low inhibitor concentration relative to Ki - minimal inhibition expected")
            elif inhibition_ratio > 100:
                result.add_warning("Very high inhibitor concentration - near complete inhibition")
            
            # Check if Ki is reasonable relative to Km
            if params["ki"] > 100 * params["km"]:
                result.add_warning("Ki much larger than Km - inhibitor may be very weak")
        
        return result
    
    def _competitive_inhibition_equation(self, concentrations: List[float], t: float, 
                                       vmax: float, km: float, ki: float, I: float) -> List[float]:
        """Competitive inhibition differential equation.
        
        d[S]/dt = -Vmax * [S] / (Km * (1 + [I]/Ki) + [S])
        d[P]/dt = Vmax * [S] / (Km * (1 + [I]/Ki) + [S])
        """
        S, P = concentrations
        apparent_km = km * (1 + I / ki)  # Apparent Km increases with inhibitor
        reaction_rate = vmax * S / (apparent_km + S)
        dSdt = -reaction_rate
        dPdt = reaction_rate
        return [dSdt, dPdt]
    
    def run_simulation(self, params: Dict[str, Any], 
                      progress_callback: Optional[Callable[[float], None]] = None) -> SimulationResult:
        """Run competitive inhibition simulation."""
        start_time = datetime.now()
        
        try:
            # Extract parameters
            S0 = float(params["initial_substrate"])
            I = float(params["inhibitor_concentration"])
            E0 = float(params["enzyme_concentration"])
            vmax = float(params["vmax"])
            km = float(params["km"])
            ki = float(params["ki"])
            t_max = float(params["time_span"])
            n_points = int(params["time_points"])
            
            # Create time array
            t = np.linspace(0, t_max, n_points)
            
            if progress_callback:
                progress_callback(0.1)
            
            # Solve differential equations
            initial_conditions = [S0, 0.0]  # [S]₀, [P]₀ = 0
            solution = odeint(self._competitive_inhibition_equation, initial_conditions, t, 
                            args=(vmax, km, ki, I))
            
            if progress_callback:
                progress_callback(0.8)
            
            substrate = solution[:, 0]
            product = solution[:, 1]
            
            # Calculate apparent kinetic parameters
            apparent_km = km * (1 + I / ki)
            
            # Calculate reaction velocity over time
            velocity = vmax * substrate / (apparent_km + substrate)
            
            # Calculate inhibition metrics
            inhibition_factor = 1 + I / ki
            percent_inhibition = (1 - 1/inhibition_factor) * 100
            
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
                    "substrate_concentration": substrate,
                    "product_concentration": product,
                    "reaction_velocity": velocity
                },
                metadata={
                    "apparent_km": float(apparent_km),
                    "inhibition_factor": float(inhibition_factor),
                    "percent_inhibition": float(percent_inhibition),
                    "ki": float(ki),
                    "inhibitor_concentration": float(I),
                    "final_conversion": float(product[-1] / S0 * 100),
                    "initial_velocity_inhibited": float(vmax * S0 / (apparent_km + S0)),
                    "initial_velocity_uninhibited": float(vmax * S0 / (km + S0))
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


class AllostericModel(BiologicalModel):
    """Allosteric enzyme model with cooperative binding (Hill equation)."""
    
    def get_name(self) -> str:
        return "Allosteric Enzyme (Hill Model)"
    
    def get_description(self) -> str:
        return ("Allosteric enzyme kinetics with cooperative substrate binding. "
                "Models enzymes that show sigmoidal kinetics due to cooperative "
                "effects, often seen in regulatory enzymes.")
    
    def get_parameters(self) -> List[Parameter]:
        return [
            Parameter(
                name="initial_substrate",
                description="Initial substrate concentration [S]₀ (mM)",
                parameter_type=ParameterType.FLOAT,
                default_value=10.0,
                min_value=0.1,
                max_value=1000.0
            ),
            Parameter(
                name="enzyme_concentration",
                description="Total enzyme concentration [E]₀ (μM)",
                parameter_type=ParameterType.FLOAT,
                default_value=1.0,
                min_value=0.001,
                max_value=100.0
            ),
            Parameter(
                name="vmax",
                description="Maximum reaction velocity Vₘₐₓ (mM/min)",
                parameter_type=ParameterType.FLOAT,
                default_value=2.0,
                min_value=0.01,
                max_value=1000.0
            ),
            Parameter(
                name="k_half",
                description="Substrate concentration at half Vₘₐₓ (K₀.₅) (mM)",
                parameter_type=ParameterType.FLOAT,
                default_value=5.0,
                min_value=0.01,
                max_value=1000.0
            ),
            Parameter(
                name="hill_coefficient",
                description="Hill coefficient (n) - degree of cooperativity",
                parameter_type=ParameterType.FLOAT,
                default_value=2.0,
                min_value=0.5,
                max_value=10.0
            ),
            Parameter(
                name="time_span",
                description="Total simulation time (minutes)",
                parameter_type=ParameterType.FLOAT,
                default_value=10.0,
                min_value=0.1,
                max_value=100.0
            ),
            Parameter(
                name="time_points",
                description="Number of time points to simulate",
                parameter_type=ParameterType.INTEGER,
                default_value=1000,
                min_value=50,
                max_value=10000
            )
        ]
    
    def validate_parameters(self, params: Dict[str, Any]) -> ValidationResult:
        """Validate parameters for allosteric model."""
        result = ValidationResult(is_valid=True, errors=[], warnings=[])
        
        # Validate each parameter individually
        for param in self.get_parameters():
            if param.name not in params:
                result.add_error(f"Missing required parameter: {param.name}")
            else:
                param_result = param.validate_value(params[param.name])
                result = result.merge(param_result)
        
        # Additional biochemical constraints
        if result.is_valid:
            hill_coeff = params["hill_coefficient"]
            if hill_coeff < 1.0:
                result.add_warning("Hill coefficient < 1 indicates negative cooperativity")
            elif hill_coeff == 1.0:
                result.add_warning("Hill coefficient = 1 reduces to Michaelis-Menten kinetics")
            elif hill_coeff > 4.0:
                result.add_warning("Very high Hill coefficient - check if biologically realistic")
        
        return result
    
    def _allosteric_equation(self, concentrations: List[float], t: float, 
                           vmax: float, k_half: float, n: float) -> List[float]:
        """Allosteric (Hill) differential equation.
        
        d[S]/dt = -Vmax * [S]ⁿ / (K₀.₅ⁿ + [S]ⁿ)
        d[P]/dt = Vmax * [S]ⁿ / (K₀.₅ⁿ + [S]ⁿ)
        """
        S, P = concentrations
        S_power_n = np.power(S, n)
        k_half_power_n = np.power(k_half, n)
        reaction_rate = vmax * S_power_n / (k_half_power_n + S_power_n)
        dSdt = -reaction_rate
        dPdt = reaction_rate
        return [dSdt, dPdt]
    
    def run_simulation(self, params: Dict[str, Any], 
                      progress_callback: Optional[Callable[[float], None]] = None) -> SimulationResult:
        """Run allosteric enzyme simulation."""
        start_time = datetime.now()
        
        try:
            # Extract parameters
            S0 = float(params["initial_substrate"])
            E0 = float(params["enzyme_concentration"])
            vmax = float(params["vmax"])
            k_half = float(params["k_half"])
            n = float(params["hill_coefficient"])
            t_max = float(params["time_span"])
            n_points = int(params["time_points"])
            
            # Create time array
            t = np.linspace(0, t_max, n_points)
            
            if progress_callback:
                progress_callback(0.1)
            
            # Solve differential equations
            initial_conditions = [S0, 0.0]  # [S]₀, [P]₀ = 0
            solution = odeint(self._allosteric_equation, initial_conditions, t, 
                            args=(vmax, k_half, n))
            
            if progress_callback:
                progress_callback(0.8)
            
            substrate = solution[:, 0]
            product = solution[:, 1]
            
            # Calculate reaction velocity over time using Hill equation
            substrate_power_n = np.power(substrate, n)
            k_half_power_n = np.power(k_half, n)
            velocity = vmax * substrate_power_n / (k_half_power_n + substrate_power_n)
            
            # Calculate cooperativity metrics
            initial_velocity = vmax * np.power(S0, n) / (np.power(k_half, n) + np.power(S0, n))
            
            # Calculate the range where velocity changes from 10% to 90% of Vmax
            s_10_percent = k_half * np.power(0.1/0.9, 1/n)  # [S] at 10% Vmax
            s_90_percent = k_half * np.power(0.9/0.1, 1/n)  # [S] at 90% Vmax
            transition_range = s_90_percent / s_10_percent
            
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
                    "substrate_concentration": substrate,
                    "product_concentration": product,
                    "reaction_velocity": velocity
                },
                metadata={
                    "hill_coefficient": float(n),
                    "k_half": float(k_half),
                    "initial_velocity": float(initial_velocity),
                    "cooperativity_type": "positive" if n > 1 else "negative" if n < 1 else "none",
                    "transition_range_ratio": float(transition_range),
                    "final_conversion": float(product[-1] / S0 * 100),
                    "s_10_percent_vmax": float(s_10_percent),
                    "s_90_percent_vmax": float(s_90_percent)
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