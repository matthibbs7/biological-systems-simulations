"""
Integration tests for parameter input workflows in the biological simulation UI.
Tests the complete parameter input interface including validation, save/load, and UI interactions.
"""
import unittest
import tkinter as tk
from tkinter import ttk
import tempfile
import shutil
import os
from unittest.mock import Mock, patch, MagicMock
import json
from datetime import datetime

from gui.parameter_widgets import (
    ParameterInputPanel, FloatParameterWidget, IntegerParameterWidget,
    BooleanParameterWidget, ChoiceParameterWidget, RangeParameterWidget,
    ConfigurationSaveDialog, ConfigurationLoadDialog
)
from gui.main_window import MainWindow
from models.base import Parameter, ParameterType, ValidationResult, ModelRegistry
from models.population_dynamics import LogisticGrowthModel
from utils.parameter_manager import ParameterManager


class TestParameterInputIntegration(unittest.TestCase):
    """Integration tests for parameter input workflows."""
    
    def setUp(self):
        """Set up test environment."""
        self.root = tk.Tk()
        self.root.withdraw()  # Hide the window during testing
        
        # Create temporary directory for configurations
        self.temp_dir = tempfile.mkdtemp()
        
        # Create test parameters
        self.test_parameters = [
            Parameter(
                name="growth_rate",
                description="Population growth rate",
                parameter_type=ParameterType.FLOAT,
                default_value=0.1,
                min_value=0.0,
                max_value=1.0
            ),
            Parameter(
                name="carrying_capacity",
                description="Maximum population size",
                parameter_type=ParameterType.INTEGER,
                default_value=1000,
                min_value=1,
                max_value=10000
            ),
            Parameter(
                name="enable_stochasticity",
                description="Enable random fluctuations",
                parameter_type=ParameterType.BOOLEAN,
                default_value=False
            ),
            Parameter(
                name="integration_method",
                description="Numerical integration method",
                parameter_type=ParameterType.CHOICE,
                default_value="rk45",
                choices=["euler", "rk45", "dopri5"]
            ),
            Parameter(
                name="time_range",
                description="Simulation time range",
                parameter_type=ParameterType.RANGE,
                default_value=[0.0, 100.0],
                min_value=0.0,
                max_value=1000.0
            )
        ]
        
        # Create parameter manager
        self.parameter_manager = ParameterManager(self.temp_dir)
        
        # Create validation callback mock
        self.validation_callback = Mock()
    
    def tearDown(self):
        """Clean up test environment."""
        self.root.destroy()
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_parameter_input_panel_creation(self):
        """Test creation of parameter input panel with all widget types."""
        panel = ParameterInputPanel(
            self.root,
            self.test_parameters,
            self.validation_callback,
            self.parameter_manager
        )
        
        # Verify panel components exist
        self.assertIsNotNone(panel.main_frame)
        self.assertIsNotNone(panel.canvas)
        self.assertIsNotNone(panel.scrollable_frame)
        self.assertIsNotNone(panel.save_button)
        self.assertIsNotNone(panel.load_button)
        self.assertIsNotNone(panel.reset_button)
        
        # Verify all parameter widgets were created
        self.assertEqual(len(panel.widgets), len(self.test_parameters))
        
        # Verify widget types
        self.assertIsInstance(panel.widgets["growth_rate"], FloatParameterWidget)
        self.assertIsInstance(panel.widgets["carrying_capacity"], IntegerParameterWidget)
        self.assertIsInstance(panel.widgets["enable_stochasticity"], BooleanParameterWidget)
        self.assertIsInstance(panel.widgets["integration_method"], ChoiceParameterWidget)
        self.assertIsInstance(panel.widgets["time_range"], RangeParameterWidget)
    
    def test_parameter_validation_workflow(self):
        """Test real-time parameter validation workflow."""
        panel = ParameterInputPanel(
            self.root,
            self.test_parameters,
            self.validation_callback,
            self.parameter_manager
        )
        
        # Test valid parameter update
        growth_rate_widget = panel.widgets["growth_rate"]
        growth_rate_widget.set_value(0.5)
        
        # Verify validation callback was called
        self.validation_callback.assert_called()
        
        # Test invalid parameter update
        self.validation_callback.reset_mock()
        growth_rate_widget.set_value(2.0)  # Above maximum
        
        # Verify validation callback was called with error
        self.validation_callback.assert_called()
        call_args = self.validation_callback.call_args
        self.assertEqual(call_args[0][0], "growth_rate")
        self.assertFalse(call_args[0][1].is_valid)
        
        # Verify validation summary is updated
        self.assertGreater(len(panel.validation_errors), 0)
    
    def test_parameter_value_get_set(self):
        """Test getting and setting parameter values."""
        panel = ParameterInputPanel(
            self.root,
            self.test_parameters,
            self.validation_callback,
            self.parameter_manager
        )
        
        # Test getting default values
        values = panel.get_parameter_values()
        expected_values = {
            "growth_rate": 0.1,
            "carrying_capacity": 1000,
            "enable_stochasticity": False,
            "integration_method": "rk45",
            "time_range": [0.0, 100.0]
        }
        self.assertEqual(values, expected_values)
        
        # Test setting new values
        new_values = {
            "growth_rate": 0.2,
            "carrying_capacity": 2000,
            "enable_stochasticity": True,
            "integration_method": "euler",
            "time_range": [0.0, 50.0]
        }
        panel.set_parameter_values(new_values)
        
        # Force update of the GUI to ensure all widgets have processed the changes
        self.root.update_idletasks()
        
        # Verify values were set
        updated_values = panel.get_parameter_values()
        self.assertEqual(updated_values, new_values)
    
    def test_configuration_save_workflow(self):
        """Test configuration save workflow."""
        panel = ParameterInputPanel(
            self.root,
            self.test_parameters,
            self.validation_callback,
            self.parameter_manager
        )
        
        # Set some parameter values
        test_values = {
            "growth_rate": 0.3,
            "carrying_capacity": 1500,
            "enable_stochasticity": True
        }
        panel.set_parameter_values(test_values)
        
        # Mock the save dialog
        with patch('gui.parameter_widgets.ConfigurationSaveDialog') as mock_dialog:
            mock_dialog.return_value.result = ("test_config", "Test configuration")
            
            # Trigger save
            panel._save_configuration()
            
            # Verify dialog was created
            mock_dialog.assert_called_once()
        
        # Verify configuration was saved
        configs = self.parameter_manager.list_configurations()
        self.assertEqual(len(configs), 1)
        self.assertEqual(configs[0]['name'], "test_config")
    
    def test_configuration_load_workflow(self):
        """Test configuration load workflow."""
        # Save a test configuration first
        test_config = {
            "growth_rate": 0.4,
            "carrying_capacity": 800,
            "enable_stochasticity": True,
            "integration_method": "dopri5",
            "time_range": [0.0, 200.0]
        }
        self.parameter_manager.register_parameters(self.test_parameters)
        self.parameter_manager.save_configuration("test_load", "Test load config", test_config)
        
        # Create panel
        panel = ParameterInputPanel(
            self.root,
            self.test_parameters,
            self.validation_callback,
            self.parameter_manager
        )
        
        # Mock the load dialog
        with patch('gui.parameter_widgets.ConfigurationLoadDialog') as mock_dialog:
            mock_dialog.return_value.result = "test_load"
            
            # Trigger load
            panel._load_configuration()
            
            # Verify dialog was created
            mock_dialog.assert_called_once()
        
        # Verify configuration was loaded
        loaded_values = panel.get_parameter_values()
        for key, value in test_config.items():
            self.assertEqual(loaded_values[key], value)
    
    def test_reset_to_defaults_workflow(self):
        """Test reset to defaults workflow."""
        panel = ParameterInputPanel(
            self.root,
            self.test_parameters,
            self.validation_callback,
            self.parameter_manager
        )
        
        # Set some non-default values
        modified_values = {
            "growth_rate": 0.8,
            "carrying_capacity": 5000,
            "enable_stochasticity": True
        }
        panel.set_parameter_values(modified_values)
        
        # Mock the confirmation dialog
        with patch('tkinter.messagebox.askyesno', return_value=True):
            panel._reset_to_defaults()
        
        # Verify values were reset to defaults
        values = panel.get_parameter_values()
        expected_defaults = {
            "growth_rate": 0.1,
            "carrying_capacity": 1000,
            "enable_stochasticity": False,
            "integration_method": "rk45",
            "time_range": [0.0, 100.0]
        }
        self.assertEqual(values, expected_defaults)
    
    def test_validation_summary_updates(self):
        """Test validation summary updates with errors and warnings."""
        panel = ParameterInputPanel(
            self.root,
            self.test_parameters,
            self.validation_callback,
            self.parameter_manager
        )
        
        # Initially should be valid
        summary = panel.get_validation_summary()
        self.assertEqual(summary['error_count'], 0)
        self.assertEqual(summary['warning_count'], 0)
        
        # Introduce validation error
        panel._on_widget_validation("growth_rate", ValidationResult(
            is_valid=False,
            errors=["Value too high"],
            warnings=[]
        ))
        
        # Check summary updated
        summary = panel.get_validation_summary()
        self.assertEqual(summary['error_count'], 1)
        self.assertIn("growth_rate", summary['errors'])
        
        # Introduce warning
        panel._on_widget_validation("carrying_capacity", ValidationResult(
            is_valid=True,
            errors=[],
            warnings=["Value is very high"]
        ))
        
        # Check summary updated
        summary = panel.get_validation_summary()
        self.assertEqual(summary['warning_count'], 1)
        self.assertIn("carrying_capacity", summary['warnings'])
    
    def test_enable_disable_functionality(self):
        """Test enable/disable functionality for all widgets."""
        panel = ParameterInputPanel(
            self.root,
            self.test_parameters,
            self.validation_callback,
            self.parameter_manager
        )
        
        # Test disable all
        panel.disable_all()
        
        # Verify specific widget types are disabled
        # Float widget (Entry)
        float_widget = panel.widgets["growth_rate"]
        self.assertEqual(str(float_widget.entry.cget('state')), 'disabled')
        
        # Integer widget (Spinbox)
        int_widget = panel.widgets["carrying_capacity"]
        self.assertEqual(str(int_widget.spinbox.cget('state')), 'disabled')
        
        # Choice widget (Combobox)
        choice_widget = panel.widgets["integration_method"]
        self.assertEqual(str(choice_widget.combobox.cget('state')), 'disabled')
        
        # Range widget (Entry widgets)
        range_widget = panel.widgets["time_range"]
        self.assertEqual(str(range_widget.min_entry.cget('state')), 'disabled')
        self.assertEqual(str(range_widget.max_entry.cget('state')), 'disabled')
        
        # Verify buttons are disabled
        self.assertEqual(str(panel.save_button.cget('state')), 'disabled')
        self.assertEqual(str(panel.load_button.cget('state')), 'disabled')
        self.assertEqual(str(panel.reset_button.cget('state')), 'disabled')
        
        # Test enable all
        panel.enable_all()
        
        # Verify specific widget types are enabled
        # Float widget (Entry)
        self.assertEqual(str(float_widget.entry.cget('state')), 'normal')
        
        # Integer widget (Spinbox)
        self.assertEqual(str(int_widget.spinbox.cget('state')), 'normal')
        
        # Choice widget (Combobox) - should be readonly when enabled
        self.assertEqual(str(choice_widget.combobox.cget('state')), 'readonly')
        
        # Range widget (Entry widgets)
        self.assertEqual(str(range_widget.min_entry.cget('state')), 'normal')
        self.assertEqual(str(range_widget.max_entry.cget('state')), 'normal')
        
        # Verify buttons are enabled
        self.assertEqual(str(panel.save_button.cget('state')), 'normal')
        self.assertEqual(str(panel.load_button.cget('state')), 'normal')
        self.assertEqual(str(panel.reset_button.cget('state')), 'normal')


class TestMainWindowParameterIntegration(unittest.TestCase):
    """Integration tests for parameter input in main window."""
    
    def setUp(self):
        """Set up test environment."""
        self.temp_dir = tempfile.mkdtemp()
        
        # Create a mock main window with the necessary components
        self.main_window = Mock()
        self.main_window.model_registry = ModelRegistry()
        self.main_window.model_registry.register_model(LogisticGrowthModel)
        self.main_window.current_model = None
        self.main_window.application_state = {}
        
        # Mock GUI components
        self.main_window.right_panel_content = Mock()
        self.main_window.right_panel_content.winfo_children.return_value = []
        self.main_window.model_status_label = Mock()
        self.main_window.status_label = Mock()
        self.main_window.edit_menu = Mock()
        
        # Import the actual methods we want to test
        from gui.main_window import MainWindow
        self.main_window._on_model_selected = MainWindow._on_model_selected.__get__(self.main_window)
        self.main_window._create_parameter_interface = MainWindow._create_parameter_interface.__get__(self.main_window)
        self.main_window._on_parameter_validation = MainWindow._on_parameter_validation.__get__(self.main_window)
        self.main_window._reset_parameters = MainWindow._reset_parameters.__get__(self.main_window)
        self.main_window._save_configuration = MainWindow._save_configuration.__get__(self.main_window)
        self.main_window._load_configuration = MainWindow._load_configuration.__get__(self.main_window)
    
    def tearDown(self):
        """Clean up test environment."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_model_selection_creates_parameter_interface(self):
        """Test that selecting a model creates parameter input interface."""
        # Mock the parameter input panel creation
        with patch('gui.parameter_widgets.ParameterInputPanel') as mock_panel, \
             patch('utils.parameter_manager.ParameterManager') as mock_manager:
            
            self.main_window._on_model_selected("Logistic Growth")
            
            # Verify parameter input panel was created
            mock_panel.assert_called_once()
            mock_manager.assert_called_once()
            
            # Verify model was set
            self.assertIsNotNone(self.main_window.current_model)
            self.assertEqual(self.main_window.current_model.get_name(), "Logistic Growth")
    
    def test_parameter_validation_callback(self):
        """Test parameter validation callback in main window."""
        # Set up main window with model
        self.main_window.current_model = LogisticGrowthModel()
        self.main_window.parameter_input_panel = Mock()
        self.main_window.parameter_input_panel.get_parameter_values.return_value = {"test": "value"}
        
        # Test valid parameter
        valid_result = ValidationResult(is_valid=True, errors=[], warnings=[])
        self.main_window._on_parameter_validation("test_param", valid_result)
        
        # Verify status was updated
        self.main_window.status_label.config.assert_called()
        
        # Test invalid parameter
        invalid_result = ValidationResult(is_valid=False, errors=["Test error"], warnings=[])
        self.main_window._on_parameter_validation("test_param", invalid_result)
        
        # Verify status was updated with error
        self.main_window.status_label.config.assert_called()
    
    def test_reset_parameters_integration(self):
        """Test reset parameters integration with parameter input panel."""
        # Set up main window with parameter panel
        self.main_window.current_model = LogisticGrowthModel()
        self.main_window.parameter_input_panel = Mock()
        
        # Mock confirmation dialog
        with patch('tkinter.messagebox.askyesno', return_value=True):
            self.main_window._reset_parameters()
        
        # Verify parameter panel reset was called
        self.main_window.parameter_input_panel._reset_to_defaults.assert_called_once()
    
    def test_save_load_configuration_integration(self):
        """Test save/load configuration integration with parameter input panel."""
        # Set up main window with parameter panel
        self.main_window.current_model = LogisticGrowthModel()
        self.main_window.parameter_input_panel = Mock()
        
        # Test save configuration
        self.main_window._save_configuration()
        self.main_window.parameter_input_panel._save_configuration.assert_called_once()
        
        # Test load configuration
        self.main_window._load_configuration()
        self.main_window.parameter_input_panel._load_configuration.assert_called_once()


class TestConfigurationDialogs(unittest.TestCase):
    """Test configuration save/load dialogs."""
    
    def setUp(self):
        """Set up test environment."""
        self.root = tk.Tk()
        self.root.withdraw()  # Hide the window during testing
    
    def tearDown(self):
        """Clean up test environment."""
        self.root.destroy()
    
    def test_configuration_save_dialog_creation(self):
        """Test configuration save dialog can be created."""
        # Test that the dialog class exists and can be imported
        from gui.parameter_widgets import ConfigurationSaveDialog
        self.assertTrue(hasattr(ConfigurationSaveDialog, '__init__'))
        self.assertTrue(hasattr(ConfigurationSaveDialog, '_save'))
        self.assertTrue(hasattr(ConfigurationSaveDialog, '_cancel'))
    
    def test_configuration_load_dialog_creation(self):
        """Test configuration load dialog can be created."""
        # Test that the dialog class exists and can be imported
        from gui.parameter_widgets import ConfigurationLoadDialog
        self.assertTrue(hasattr(ConfigurationLoadDialog, '__init__'))
        self.assertTrue(hasattr(ConfigurationLoadDialog, '_load'))
        self.assertTrue(hasattr(ConfigurationLoadDialog, '_cancel'))
        self.assertTrue(hasattr(ConfigurationLoadDialog, '_delete'))


if __name__ == '__main__':
    # Run tests with minimal GUI interaction
    unittest.main(verbosity=2)