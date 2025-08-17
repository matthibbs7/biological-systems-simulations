#!/usr/bin/env python3
"""
Test script for results display and visualization interface.
"""
import tkinter as tk
from tkinter import ttk
import numpy as np
from datetime import datetime
import time

from gui.main_window import MainWindow
from models.base import SimulationResult


def create_test_result(model_name, model_type="population"):
    """Create a test simulation result."""
    time_data = np.linspace(0, 20, 200)
    
    if model_type == "population":
        data = {
            'time': time_data,
            'population': 1000 / (1 + 9 * np.exp(-0.3 * time_data)),
            'growth_rate': 0.3 * (1 - (1000 / (1 + 9 * np.exp(-0.3 * time_data))) / 1000)
        }
    elif model_type == "predator_prey":
        data = {
            'time': time_data,
            'prey_population': 50 + 30 * np.sin(0.5 * time_data),
            'predator_population': 20 + 15 * np.sin(0.5 * time_data + np.pi/4)
        }
    else:  # enzyme
        data = {
            'time': time_data,
            'substrate_concentration': 10 * np.exp(-0.2 * time_data),
            'product_concentration': 10 * (1 - np.exp(-0.2 * time_data)),
            'reaction_velocity': 2 * np.exp(-0.2 * time_data)
        }
    
    return SimulationResult(
        model_name=model_name,
        parameters={'param1': 1.0, 'param2': 2.0},
        timestamp=datetime.now(),
        execution_time=2.5,
        data=data,
        metadata={'notes': f'Test {model_type} simulation'},
        success=True,
        error_message=None
    )


def test_results_display():
    """Test the results display functionality."""
    print("Testing Results Display and Visualization Interface...")
    
    # Create main window
    main_window = MainWindow()
    
    # Select a model to enable the interface
    main_window._on_model_selected("Logistic Growth Model")
    
    # Wait a moment for UI to update
    main_window.root.update()
    time.sleep(0.1)
    
    # Create test results
    results = [
        create_test_result("Logistic Growth", "population"),
        create_test_result("Lotka-Volterra", "predator_prey"),
        create_test_result("Michaelis-Menten", "enzyme")
    ]
    
    # Add results to the interface
    for i, result in enumerate(results):
        print(f"Adding result {i+1}: {result.model_name}")
        main_window._on_simulation_complete(result)
        main_window.root.update()
        time.sleep(0.5)  # Brief pause to see the updates
    
    print(f"Added {len(results)} test results to the interface")
    print("Results display interface is ready!")
    print("\nYou can now:")
    print("1. View different results by selecting them in the navigation panel")
    print("2. Switch between Charts and Data tabs")
    print("3. Change chart types and toggle variables")
    print("4. Export charts and data")
    print("5. View statistics")
    print("\nClose the window when done testing.")
    
    # Start the main loop
    main_window.run()


if __name__ == "__main__":
    test_results_display()