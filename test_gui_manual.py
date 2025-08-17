#!/usr/bin/env python3
"""
Manual test script for the GUI components.
Run this to test the GUI functionality interactively.
"""
import tkinter as tk
from gui.main_window import MainWindow, ModelCatalogPanel
from models.base import ModelRegistry
from models.population_dynamics import LogisticGrowthModel, LotkaVolterraModel
from models.enzyme_kinetics import MichaelisMentenModel


def test_model_catalog():
    """Test the model catalog panel."""
    print("Testing ModelCatalogPanel...")
    
    root = tk.Tk()
    root.title("Model Catalog Test")
    root.geometry("600x500")
    
    # Set up model registry
    registry = ModelRegistry()
    registry.register_model(LogisticGrowthModel)
    registry.register_model(LotkaVolterraModel)
    registry.register_model(MichaelisMentenModel)
    
    def on_model_selected(model_name):
        print(f"Model selected: {model_name}")
        # You can close the window after selection for automated testing
        # root.after(2000, root.destroy)  # Close after 2 seconds
    
    # Create the catalog panel
    catalog = ModelCatalogPanel(root, registry, on_model_selected)
    catalog.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    print("Model catalog panel created successfully!")
    print("Available models:", registry.get_available_models())
    
    # For automated testing, you can uncomment this line:
    # root.after(5000, root.destroy)  # Auto-close after 5 seconds
    
    root.mainloop()


def test_main_window():
    """Test the main window."""
    print("Testing MainWindow...")
    
    try:
        app = MainWindow()
        print("MainWindow created successfully!")
        print("Available models:", app.model_registry.get_available_models())
        
        # For automated testing, you can uncomment this line:
        # app.root.after(5000, app.root.destroy)  # Auto-close after 5 seconds
        
        app.run()
        
    except Exception as e:
        print(f"Error creating MainWindow: {e}")
        import traceback
        traceback.print_exc()


def test_components():
    """Test individual components without GUI."""
    print("Testing components without GUI...")
    
    # Test model registry
    registry = ModelRegistry()
    registry.register_model(LogisticGrowthModel)
    registry.register_model(LotkaVolterraModel)
    registry.register_model(MichaelisMentenModel)
    
    print("Registered models:", registry.get_available_models())
    
    # Test model info
    for model_name in registry.get_available_models():
        info = registry.get_model_info(model_name)
        print(f"\n{model_name}:")
        print(f"  Description: {info['description'][:100]}...")
        print(f"  Parameters: {len(info['parameters'])}")
    
    print("\nComponent tests passed!")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        test_type = sys.argv[1]
        if test_type == "catalog":
            test_model_catalog()
        elif test_type == "main":
            test_main_window()
        elif test_type == "components":
            test_components()
        else:
            print("Usage: python test_gui_manual.py [catalog|main|components]")
    else:
        print("Choose a test:")
        print("1. Test model catalog panel")
        print("2. Test main window")
        print("3. Test components (no GUI)")
        
        choice = input("Enter choice (1-3): ").strip()
        
        if choice == "1":
            test_model_catalog()
        elif choice == "2":
            test_main_window()
        elif choice == "3":
            test_components()
        else:
            print("Invalid choice")