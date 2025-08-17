"""
Main entry point for the Biological Simulation UI application.
"""
from gui.main_window import MainWindow


def main():
    """Main application entry point."""
    try:
        app = MainWindow()
        app.run()
    except Exception as e:
        print(f"Error starting application: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()