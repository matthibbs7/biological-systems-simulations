#!/usr/bin/env python3
"""
Launch the Biological Simulation UI application.
"""
import sys
import os

# Add the project root to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from gui.main_window import MainWindow
    
    def main():
        """Launch the main application."""
        print("🧬 Starting Biological Simulation UI...")
        print("\nFeatures available:")
        print("1. Select biological models from the catalog")
        print("2. Configure model parameters with real-time validation")
        print("3. Run simulations with progress tracking")
        print("4. Control simulations (start/stop/cancel)")
        print("5. View simulation results")
        print("\nClose the window to exit the application.")
        
        # Create and run the main application
        app = MainWindow()
        app.run()
        
        print("✅ Application closed successfully!")
    
    if __name__ == "__main__":
        main()
        
except ImportError as e:
    print(f"❌ Error importing application components: {str(e)}")
    print("Make sure all required dependencies are installed.")
    sys.exit(1)
except Exception as e:
    print(f"❌ Application error: {str(e)}")
    import traceback
    traceback.print_exc()
    sys.exit(1)