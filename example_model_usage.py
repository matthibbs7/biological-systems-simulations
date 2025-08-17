#!/usr/bin/env python3
"""
Example script demonstrating the biological model registry and simulation models.
"""

from models import default_registry
import matplotlib.pyplot as plt
import numpy as np


def demonstrate_model_registry():
    """Demonstrate the model registry functionality."""
    print("=== Biological Model Registry Demo ===\n")
    
    # Show available models
    available_models = default_registry.get_available_models()
    print(f"Available models: {len(available_models)}")
    for model_name in available_models:
        print(f"  - {model_name}")
    
    print("\n" + "="*50 + "\n")
    
    # Demonstrate each model type
    demonstrate_logistic_growth()
    demonstrate_sir_model()
    demonstrate_michaelis_menten()


def demonstrate_logistic_growth():
    """Demonstrate logistic growth model."""
    print("=== Logistic Growth Model ===")
    
    # Get the model
    model = default_registry.get_model("Logistic Growth")
    print(f"Model: {model.get_name()}")
    print(f"Description: {model.get_description()}")
    
    # Set up parameters
    params = {
        "initial_population": 10.0,
        "growth_rate": 0.1,
        "carrying_capacity": 1000.0,
        "time_span": 50.0,
        "time_points": 500
    }
    
    # Validate parameters
    validation = model.validate_parameters(params)
    print(f"Parameters valid: {validation.is_valid}")
    if validation.warnings:
        print(f"Warnings: {validation.warnings}")
    
    # Run simulation
    print("Running simulation...")
    result = model.run_simulation(params)
    
    if result.success:
        print(f"Simulation completed in {result.execution_time:.3f}s")
        print(f"Final population: {result.data['population'][-1]:.1f}")
        print(f"Equilibrium population: {result.metadata['equilibrium_population']:.1f}")
    else:
        print(f"Simulation failed: {result.error_message}")
    
    print("\n" + "-"*30 + "\n")


def demonstrate_sir_model():
    """Demonstrate SIR epidemic model."""
    print("=== SIR Epidemic Model ===")
    
    # Get the model
    model = default_registry.get_model("SIR Epidemic Model")
    print(f"Model: {model.get_name()}")
    
    # Set up parameters for a typical epidemic
    params = {
        "total_population": 1000.0,
        "initial_infected": 1.0,
        "transmission_rate": 0.3,
        "recovery_rate": 0.1,
        "time_span": 100.0,
        "time_points": 1000
    }
    
    # Validate and run
    validation = model.validate_parameters(params)
    print(f"Parameters valid: {validation.is_valid}")
    
    print("Running epidemic simulation...")
    result = model.run_simulation(params)
    
    if result.success:
        print(f"Simulation completed in {result.execution_time:.3f}s")
        print(f"R₀ (Basic reproduction number): {result.metadata['basic_reproduction_number']:.2f}")
        print(f"Peak infected: {result.metadata['peak_infected_count']:.0f} at day {result.metadata['peak_infected_time']:.1f}")
        print(f"Final attack rate: {result.metadata['final_attack_rate']:.1%}")
    else:
        print(f"Simulation failed: {result.error_message}")
    
    print("\n" + "-"*30 + "\n")


def demonstrate_michaelis_menten():
    """Demonstrate Michaelis-Menten enzyme kinetics."""
    print("=== Michaelis-Menten Enzyme Kinetics ===")
    
    # Get the model
    model = default_registry.get_model("Michaelis-Menten Kinetics")
    print(f"Model: {model.get_name()}")
    
    # Set up parameters
    params = {
        "initial_substrate": 20.0,
        "enzyme_concentration": 1.0,
        "vmax": 5.0,
        "km": 10.0,
        "time_span": 5.0,
        "time_points": 500
    }
    
    # Validate and run
    validation = model.validate_parameters(params)
    print(f"Parameters valid: {validation.is_valid}")
    
    print("Running enzyme kinetics simulation...")
    result = model.run_simulation(params)
    
    if result.success:
        print(f"Simulation completed in {result.execution_time:.3f}s")
        print(f"Initial velocity: {result.metadata['initial_velocity']:.3f} mM/min")
        print(f"Catalytic efficiency (Vmax/Km): {result.metadata['catalytic_efficiency']:.3f}")
        print(f"Final conversion: {result.metadata['final_conversion']:.1f}%")
    else:
        print(f"Simulation failed: {result.error_message}")
    
    print("\n" + "-"*30 + "\n")


def plot_example_results():
    """Create example plots for each model type."""
    print("=== Creating Example Plots ===")
    
    fig, axes = plt.subplots(2, 2, figsize=(12, 10))
    fig.suptitle('Biological Simulation Models Examples', fontsize=16)
    
    # Logistic Growth
    model = default_registry.get_model("Logistic Growth")
    params = {"initial_population": 10.0, "growth_rate": 0.1, "carrying_capacity": 1000.0, 
              "time_span": 50.0, "time_points": 500}
    result = model.run_simulation(params)
    
    if result.success:
        axes[0, 0].plot(result.data["time"], result.data["population"], 'b-', linewidth=2)
        axes[0, 0].axhline(y=1000, color='r', linestyle='--', alpha=0.7, label='Carrying Capacity')
        axes[0, 0].set_title('Logistic Growth')
        axes[0, 0].set_xlabel('Time')
        axes[0, 0].set_ylabel('Population')
        axes[0, 0].legend()
        axes[0, 0].grid(True, alpha=0.3)
    
    # SIR Model
    model = default_registry.get_model("SIR Epidemic Model")
    params = {"total_population": 1000.0, "initial_infected": 1.0, "transmission_rate": 0.3,
              "recovery_rate": 0.1, "time_span": 100.0, "time_points": 1000}
    result = model.run_simulation(params)
    
    if result.success:
        axes[0, 1].plot(result.data["time"], result.data["susceptible"], 'b-', label='Susceptible')
        axes[0, 1].plot(result.data["time"], result.data["infected"], 'r-', label='Infected')
        axes[0, 1].plot(result.data["time"], result.data["recovered"], 'g-', label='Recovered')
        axes[0, 1].set_title('SIR Epidemic Model')
        axes[0, 1].set_xlabel('Time (days)')
        axes[0, 1].set_ylabel('Population')
        axes[0, 1].legend()
        axes[0, 1].grid(True, alpha=0.3)
    
    # Michaelis-Menten
    model = default_registry.get_model("Michaelis-Menten Kinetics")
    params = {"initial_substrate": 20.0, "enzyme_concentration": 1.0, "vmax": 5.0,
              "km": 10.0, "time_span": 5.0, "time_points": 500}
    result = model.run_simulation(params)
    
    if result.success:
        axes[1, 0].plot(result.data["time"], result.data["substrate_concentration"], 'b-', label='Substrate')
        axes[1, 0].plot(result.data["time"], result.data["product_concentration"], 'r-', label='Product')
        axes[1, 0].set_title('Michaelis-Menten Kinetics')
        axes[1, 0].set_xlabel('Time (min)')
        axes[1, 0].set_ylabel('Concentration (mM)')
        axes[1, 0].legend()
        axes[1, 0].grid(True, alpha=0.3)
    
    # Lotka-Volterra
    model = default_registry.get_model("Lotka-Volterra Predator-Prey")
    params = {"initial_prey": 40.0, "initial_predator": 9.0, "prey_growth_rate": 1.0,
              "predation_rate": 0.075, "predator_efficiency": 0.05, "predator_death_rate": 0.5,
              "time_span": 20.0, "time_points": 2000}
    result = model.run_simulation(params)
    
    if result.success:
        axes[1, 1].plot(result.data["time"], result.data["prey_population"], 'b-', label='Prey')
        axes[1, 1].plot(result.data["time"], result.data["predator_population"], 'r-', label='Predator')
        axes[1, 1].set_title('Lotka-Volterra Predator-Prey')
        axes[1, 1].set_xlabel('Time')
        axes[1, 1].set_ylabel('Population')
        axes[1, 1].legend()
        axes[1, 1].grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig('biological_models_examples.png', dpi=300, bbox_inches='tight')
    print("Example plots saved as 'biological_models_examples.png'")


if __name__ == "__main__":
    demonstrate_model_registry()
    
    # Uncomment the following line to generate example plots
    # plot_example_results()