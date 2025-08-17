"""
Integration tests for results display workflows.
"""
import unittest
import tkinter as tk
from tkinter import ttk
import tempfile
import os
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock
import numpy as np

from gui.results_panel import ResultsPanel, ResultNavigationPanel, ChartDisplayPanel, DataTablePanel
from models.base import SimulationResult
from gui.chart_factory import ChartType


class TestResultNavigationPanel(unittest.TestCase):
    """Test the result navigation panel."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.root = tk.Tk()
        self.root.withdraw()  # Hide the window during testing
        
        self.callback_called = False
        self.callback_index = None
        
        def mock_callback(index):
            self.callback_called = True
            self.callback_index = index
        
        self.panel = ResultNavigationPanel(self.root, mock_callback)
        self.panel.pack()
    
    def tearDown(self):
        """Clean up test fixtures."""
        self.root.destroy()
    
    def create_mock_result(self, model_name="Test Model", success=True):
        """Create a mock simulation result."""
        return SimulationResult(
            model_name=model_name,
            parameters={'param1': 1.0, 'param2': 2.0},
            timestamp=datetime.now(),
            execution_time=1.5,
            data={'time': np.linspace(0, 10, 100), 'value': np.random.random(100)},
            metadata={},
            success=success,
            error_message=None if success else "Test error"
        )
    
    def test_add_result(self):
        """Test adding a simulation result."""
        result = self.create_mock_result()
        
        # Add result
        self.panel.add_result(result)
        
        # Check that result was added
        self.assertEqual(len(self.panel.results), 1)
        self.assertEqual(self.panel.results[0], result)
        
        # Check listbox was updated
        self.assertEqual(self.panel.results_listbox.size(), 1)
        
        # Check that result is auto-selected
        self.assertEqual(self.panel.selected_index, 0)
    
    def test_add_multiple_results(self):
        """Test adding multiple simulation results."""
        results = [
            self.create_mock_result("Model 1"),
            self.create_mock_result("Model 2"),
            self.create_mock_result("Model 3", success=False)
        ]
        
        for result in results:
            self.panel.add_result(result)
        
        # Check all results were added
        self.assertEqual(len(self.panel.results), 3)
        self.assertEqual(self.panel.results_listbox.size(), 3)
        
        # Check last result is selected
        self.assertEqual(self.panel.selected_index, 2)
    
    def test_clear_results(self):
        """Test clearing all results."""
        # Add some results
        for i in range(3):
            self.panel.add_result(self.create_mock_result(f"Model {i}"))
        
        # Clear results
        self.panel.clear_results()
        
        # Check results were cleared
        self.assertEqual(len(self.panel.results), 0)
        self.assertEqual(self.panel.results_listbox.size(), 0)
        self.assertEqual(self.panel.selected_index, -1)
    
    def test_result_selection_callback(self):
        """Test that selection callback is called."""
        result = self.create_mock_result()
        self.panel.add_result(result)
        
        # Simulate clicking view button
        self.panel._view_selected()
        
        # Check callback was called
        self.assertTrue(self.callback_called)
        self.assertEqual(self.callback_index, 0)
    
    def test_button_states(self):
        """Test button state management."""
        # Initially no selection
        self.assertEqual(self.panel.view_button['state'], 'disabled')
        self.assertEqual(self.panel.compare_button['state'], 'disabled')
        self.assertEqual(self.panel.delete_button['state'], 'disabled')
        
        # Add one result
        self.panel.add_result(self.create_mock_result())
        
        # Should enable view and delete, but not compare
        self.assertEqual(self.panel.view_button['state'], 'normal')
        self.assertEqual(self.panel.compare_button['state'], 'disabled')
        self.assertEqual(self.panel.delete_button['state'], 'normal')
    
    def test_delete_result(self):
        """Test deleting a selected result."""
        results = [
            self.create_mock_result("Model 1"),
            self.create_mock_result("Model 2")
        ]
        
        for result in results:
            self.panel.add_result(result)
        
        # Select first result
        self.panel.results_listbox.selection_clear(0, tk.END)
        self.panel.results_listbox.selection_set(0)
        self.panel._on_selection_changed()
        
        # Mock the messagebox to return True (yes, delete)
        with patch('tkinter.messagebox.askyesno', return_value=True):
            self.panel._delete_selected()
        
        # Check result was deleted
        self.assertEqual(len(self.panel.results), 1)
        self.assertEqual(self.panel.results[0].model_name, "Model 2")


class TestChartDisplayPanel(unittest.TestCase):
    """Test the chart display panel."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.root = tk.Tk()
        self.root.withdraw()  # Hide the window during testing
        
        self.panel = ChartDisplayPanel(self.root)
        self.panel.pack()
    
    def tearDown(self):
        """Clean up test fixtures."""
        self.root.destroy()
    
    def create_mock_result(self):
        """Create a mock simulation result with realistic data."""
        time_data = np.linspace(0, 10, 100)
        return SimulationResult(
            model_name="Test Model",
            parameters={'param1': 1.0},
            timestamp=datetime.now(),
            execution_time=1.5,
            data={
                'time': time_data,
                'population': 100 * (1 - np.exp(-0.5 * time_data)),
                'growth_rate': 0.5 * np.exp(-0.5 * time_data)
            },
            metadata={},
            success=True,
            error_message=None
        )
    
    def test_display_result(self):
        """Test displaying a simulation result."""
        result = self.create_mock_result()
        
        # Display result
        self.panel.display_result(result)
        
        # Check result was set
        self.assertEqual(self.panel.current_result, result)
        
        # Check export button is enabled
        self.assertEqual(self.panel.export_button['state'], 'normal')
        
        # Check variable controls were created
        self.assertTrue(len(self.panel.var_checkboxes) > 0)
    
    def test_clear_display(self):
        """Test clearing the display."""
        result = self.create_mock_result()
        self.panel.display_result(result)
        
        # Clear display
        self.panel.clear_display()
        
        # Check display was cleared
        self.assertIsNone(self.panel.current_result)
        self.assertEqual(self.panel.export_button['state'], 'disabled')
        self.assertEqual(len(self.panel.var_checkboxes), 0)
    
    def test_chart_type_change(self):
        """Test changing chart type."""
        result = self.create_mock_result()
        self.panel.display_result(result)
        
        # Change chart type
        self.panel.chart_type_var.set(ChartType.SCATTER)
        self.panel._on_chart_type_changed()
        
        # Check that chart was updated (no exception thrown)
        self.assertEqual(self.panel.chart_type_var.get(), ChartType.SCATTER)
    
    def test_variable_toggle(self):
        """Test toggling variable visibility."""
        result = self.create_mock_result()
        self.panel.display_result(result)
        
        # Toggle a variable off
        if self.panel.var_checkboxes:
            first_var = list(self.panel.var_checkboxes.keys())[0]
            self.panel.var_checkboxes[first_var].set(False)
            self.panel._on_variable_toggled()
            
            # Check that chart was updated (no exception thrown)
            self.assertFalse(self.panel.var_checkboxes[first_var].get())
    
    @patch('tkinter.filedialog.asksaveasfilename')
    @patch('gui.data_export.DataExporter.export_chart')
    def test_export_chart(self, mock_export, mock_dialog):
        """Test exporting a chart."""
        result = self.create_mock_result()
        self.panel.display_result(result)
        
        # Mock file dialog and export
        mock_dialog.return_value = "test_chart.png"
        mock_export.return_value = True
        
        # Export chart
        self.panel._export_chart()
        
        # Check export was called
        mock_export.assert_called_once()


class TestDataTablePanel(unittest.TestCase):
    """Test the data table panel."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.root = tk.Tk()
        self.root.withdraw()  # Hide the window during testing
        
        self.panel = DataTablePanel(self.root)
        self.panel.pack()
    
    def tearDown(self):
        """Clean up test fixtures."""
        self.root.destroy()
    
    def create_mock_result(self):
        """Create a mock simulation result."""
        return SimulationResult(
            model_name="Test Model",
            parameters={'param1': 1.0},
            timestamp=datetime.now(),
            execution_time=1.5,
            data={
                'time': np.linspace(0, 10, 50),
                'value1': np.random.random(50),
                'value2': np.random.random(50)
            },
            metadata={},
            success=True,
            error_message=None
        )
    
    def test_display_result(self):
        """Test displaying a simulation result."""
        result = self.create_mock_result()
        
        # Display result
        self.panel.display_result(result)
        
        # Check result was set
        self.assertEqual(self.panel.current_result, result)
        
        # Check buttons are enabled
        self.assertEqual(self.panel.export_button['state'], 'normal')
        self.assertEqual(self.panel.stats_button['state'], 'normal')
        
        # Check tree has data
        self.assertTrue(len(self.panel.tree.get_children()) > 0)
    
    def test_clear_display(self):
        """Test clearing the display."""
        result = self.create_mock_result()
        self.panel.display_result(result)
        
        # Clear display
        self.panel.clear_display()
        
        # Check display was cleared
        self.assertIsNone(self.panel.current_result)
        self.assertEqual(self.panel.export_button['state'], 'disabled')
        self.assertEqual(self.panel.stats_button['state'], 'disabled')
        self.assertEqual(len(self.panel.tree.get_children()), 0)
    
    @patch('tkinter.filedialog.asksaveasfilename')
    @patch('gui.data_export.DataExporter.export_simulation_data')
    def test_export_data(self, mock_export, mock_dialog):
        """Test exporting data."""
        result = self.create_mock_result()
        self.panel.display_result(result)
        
        # Mock file dialog and export
        mock_dialog.return_value = "test_data.csv"
        mock_export.return_value = True
        
        # Export data
        self.panel._export_data()
        
        # Check export was called
        mock_export.assert_called_once()
    
    def test_show_statistics(self):
        """Test showing statistics window."""
        result = self.create_mock_result()
        self.panel.display_result(result)
        
        # Show statistics (should not raise exception)
        self.panel._show_statistics()
        
        # Check that a new window was created
        # Note: In a real test, we might check for the window's existence


class TestResultsPanel(unittest.TestCase):
    """Test the main results panel integration."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.root = tk.Tk()
        self.root.withdraw()  # Hide the window during testing
        
        self.update_called = False
        
        def mock_update():
            self.update_called = True
        
        self.panel = ResultsPanel(self.root, on_result_update=mock_update)
        self.panel.pack()
    
    def tearDown(self):
        """Clean up test fixtures."""
        self.root.destroy()
    
    def create_mock_result(self, model_name="Test Model"):
        """Create a mock simulation result."""
        return SimulationResult(
            model_name=model_name,
            parameters={'param1': 1.0},
            timestamp=datetime.now(),
            execution_time=1.5,
            data={
                'time': np.linspace(0, 10, 100),
                'value': np.random.random(100)
            },
            metadata={},
            success=True,
            error_message=None
        )
    
    def test_add_result(self):
        """Test adding a simulation result."""
        result = self.create_mock_result()
        
        # Add result
        self.panel.add_result(result)
        
        # Check result was added
        self.assertEqual(len(self.panel.results), 1)
        self.assertTrue(self.update_called)
        
        # Check navigation panel was updated
        self.assertEqual(len(self.panel.navigation_panel.results), 1)
    
    def test_add_multiple_results_enables_comparison(self):
        """Test that adding multiple results enables comparison tab."""
        # Initially comparison tab should be disabled
        self.assertEqual(self.panel.notebook.tab(2, 'state'), 'disabled')
        
        # Add first result
        self.panel.add_result(self.create_mock_result("Model 1"))
        self.assertEqual(self.panel.notebook.tab(2, 'state'), 'disabled')
        
        # Add second result
        self.panel.add_result(self.create_mock_result("Model 2"))
        self.assertEqual(self.panel.notebook.tab(2, 'state'), 'normal')
    
    def test_clear_results(self):
        """Test clearing all results."""
        # Add some results
        for i in range(3):
            self.panel.add_result(self.create_mock_result(f"Model {i}"))
        
        # Clear results
        self.panel.clear_results()
        
        # Check results were cleared
        self.assertEqual(len(self.panel.results), 0)
        self.assertEqual(len(self.panel.navigation_panel.results), 0)
        
        # Check comparison tab is disabled
        self.assertEqual(self.panel.notebook.tab(2, 'state'), 'disabled')
    
    def test_result_selection_updates_displays(self):
        """Test that selecting a result updates chart and data displays."""
        result = self.create_mock_result()
        self.panel.add_result(result)
        
        # Simulate result selection
        self.panel._on_result_selected(0)
        
        # Check that displays were updated
        self.assertEqual(self.panel.chart_panel.current_result, result)
        self.assertEqual(self.panel.data_panel.current_result, result)
    
    @patch('tkinter.filedialog.askdirectory')
    @patch('gui.data_export.DataExporter.batch_export_data')
    @patch('gui.data_export.DataExporter.create_export_summary')
    def test_export_all_results(self, mock_summary, mock_export, mock_dialog):
        """Test exporting all results."""
        # Add some results
        results = [self.create_mock_result(f"Model {i}") for i in range(3)]
        for result in results:
            self.panel.add_result(result)
        
        # Mock dialogs and export
        mock_dialog.return_value = "/tmp/export"
        mock_export.return_value = ["file1.csv", "file2.csv", "file3.csv"]
        mock_summary.return_value = "/tmp/export/summary.json"
        
        # Export all results
        self.panel.export_all_results()
        
        # Check export was called
        mock_export.assert_called_once()
        mock_summary.assert_called_once()


class TestResultsDisplayWorkflows(unittest.TestCase):
    """Integration tests for complete result display workflows."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.root = tk.Tk()
        self.root.withdraw()  # Hide the window during testing
        
        self.panel = ResultsPanel(self.root)
        self.panel.pack()
    
    def tearDown(self):
        """Clean up test fixtures."""
        self.root.destroy()
    
    def create_realistic_result(self, model_name, model_type="population"):
        """Create a realistic simulation result."""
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
    
    def test_complete_workflow_single_result(self):
        """Test complete workflow with a single result."""
        # Create and add result
        result = self.create_realistic_result("Logistic Growth", "population")
        self.panel.add_result(result)
        
        # Verify result appears in navigation
        self.assertEqual(len(self.panel.navigation_panel.results), 1)
        
        # Simulate selecting the result
        self.panel._on_result_selected(0)
        
        # Verify displays are updated
        self.assertEqual(self.panel.chart_panel.current_result, result)
        self.assertEqual(self.panel.data_panel.current_result, result)
        
        # Verify chart is created
        self.assertIsNotNone(self.panel.chart_panel.current_figure)
        
        # Verify data table is populated
        self.assertTrue(len(self.panel.data_panel.tree.get_children()) > 0)
    
    def test_complete_workflow_multiple_results(self):
        """Test complete workflow with multiple results."""
        # Create and add multiple results
        results = [
            self.create_realistic_result("Logistic Growth", "population"),
            self.create_realistic_result("Lotka-Volterra", "predator_prey"),
            self.create_realistic_result("Michaelis-Menten", "enzyme")
        ]
        
        for result in results:
            self.panel.add_result(result)
        
        # Verify all results appear in navigation
        self.assertEqual(len(self.panel.navigation_panel.results), 3)
        
        # Verify comparison tab is enabled
        self.assertEqual(self.panel.notebook.tab(2, 'state'), 'normal')
        
        # Test selecting different results
        for i in range(3):
            self.panel._on_result_selected(i)
            self.assertEqual(self.panel.chart_panel.current_result, results[i])
            self.assertEqual(self.panel.data_panel.current_result, results[i])
    
    def test_workflow_with_failed_result(self):
        """Test workflow with a failed simulation result."""
        # Create a failed result
        failed_result = SimulationResult(
            model_name="Failed Model",
            parameters={'param1': 1.0},
            timestamp=datetime.now(),
            execution_time=0.1,
            data={},
            metadata={},
            success=False,
            error_message="Simulation failed due to invalid parameters"
        )
        
        # Add failed result
        self.panel.add_result(failed_result)
        
        # Verify result appears in navigation with failure indicator
        self.assertEqual(len(self.panel.navigation_panel.results), 1)
        
        # Simulate selecting the failed result
        self.panel._on_result_selected(0)
        
        # Verify displays handle the failed result gracefully
        self.assertEqual(self.panel.chart_panel.current_result, failed_result)
        self.assertEqual(self.panel.data_panel.current_result, failed_result)
    
    def test_chart_type_switching_workflow(self):
        """Test switching between different chart types."""
        result = self.create_realistic_result("Test Model", "population")
        self.panel.add_result(result)
        self.panel._on_result_selected(0)
        
        # Test switching between chart types
        chart_types = [ChartType.LINE, ChartType.SCATTER, ChartType.BAR, ChartType.HISTOGRAM]
        
        for chart_type in chart_types:
            self.panel.chart_panel.chart_type_var.set(chart_type)
            self.panel.chart_panel._on_chart_type_changed()
            
            # Verify chart was updated (no exception thrown)
            self.assertEqual(self.panel.chart_panel.chart_type_var.get(), chart_type)
    
    def test_variable_visibility_workflow(self):
        """Test toggling variable visibility in charts."""
        result = self.create_realistic_result("Test Model", "population")
        self.panel.add_result(result)
        self.panel._on_result_selected(0)
        
        # Get variable checkboxes
        var_checkboxes = self.panel.chart_panel.var_checkboxes
        
        if var_checkboxes:
            # Toggle each variable off and on
            for var_name, checkbox in var_checkboxes.items():
                # Toggle off
                checkbox.set(False)
                self.panel.chart_panel._on_variable_toggled()
                
                # Toggle back on
                checkbox.set(True)
                self.panel.chart_panel._on_variable_toggled()
                
                # Verify no exceptions were thrown
                self.assertTrue(checkbox.get())
    
    @patch('tkinter.filedialog.asksaveasfilename')
    @patch('gui.data_export.DataExporter.export_chart')
    @patch('gui.data_export.DataExporter.export_simulation_data')
    def test_export_workflow(self, mock_export_data, mock_export_chart, mock_dialog):
        """Test the complete export workflow."""
        result = self.create_realistic_result("Test Model", "population")
        self.panel.add_result(result)
        self.panel._on_result_selected(0)
        
        # Mock successful exports
        mock_dialog.return_value = "test_export.png"
        mock_export_chart.return_value = True
        mock_export_data.return_value = True
        
        # Test chart export
        self.panel.chart_panel._export_chart()
        mock_export_chart.assert_called_once()
        
        # Test data export
        mock_dialog.return_value = "test_export.csv"
        self.panel.data_panel._export_data()
        mock_export_data.assert_called_once()


if __name__ == '__main__':
    # Run tests with minimal GUI interaction
    unittest.main(verbosity=2)