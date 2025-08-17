"""
Biological simulation models package.

This package contains the base interfaces and implementations for various
biological simulation models including population dynamics and enzyme kinetics.
"""

from .base import (
    BiologicalModel, ModelRegistry, Parameter, ParameterType, 
    ValidationResult, SimulationResult
)
from .population_dynamics import LogisticGrowthModel, LotkaVolterraModel, SIRModel
from .enzyme_kinetics import MichaelisMentenModel, CompetitiveInhibitionModel, AllostericModel

# Create a default registry with all available models
default_registry = ModelRegistry()

# Register population dynamics models
default_registry.register_model(LogisticGrowthModel)
default_registry.register_model(LotkaVolterraModel)
default_registry.register_model(SIRModel)

# Register enzyme kinetics models
default_registry.register_model(MichaelisMentenModel)
default_registry.register_model(CompetitiveInhibitionModel)
default_registry.register_model(AllostericModel)

__all__ = [
    'BiologicalModel', 'ModelRegistry', 'Parameter', 'ParameterType',
    'ValidationResult', 'SimulationResult',
    'LogisticGrowthModel', 'LotkaVolterraModel', 'SIRModel',
    'MichaelisMentenModel', 'CompetitiveInhibitionModel', 'AllostericModel',
    'default_registry'
]