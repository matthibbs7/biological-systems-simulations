"""
Integration tests for the main window functionality.
"""
import unittest
import tkinter as tk
from unittest.mock import Mock, patch, MagicMock
import tempfile
import json
import os

from gui.main_window import MainWindow, ModelCatalogPanel
from models.base import ModelRegistry
from models.population_dynamics import LogisticGrowthModel


class TestModelCatalogPanel(unittest.TestCase):
    """Test cases for the ModelCatalogPanel."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.root = tk.Tk()
        self.root.withdraw()  # Hide the window during testing
        
        self.model_registry = ModelRegistry()
        self.model_registry.register_model(LogisticGrowthModel)
        
        self.on_model_selected = Mock()
        self.panel = ModelCatalogPanel(self.root, self.model_registry, self.on_model_selected)
    
    def tearDown(self):
        """Clean up test fixtures."""
        self.root.destroy()
    
    def test_panel_initialization(self):
        """Test that the panel initializes correctly."""
        self.assertIsNotNone(self.panel.model_listbox)
        self.assertIsNotNone(self.panel.description_text)
        self.assertIsNotNone(self.panel.select_button)
        self.assertEqual(self.panel.select_button['state'], 'disabled')
    
    def test_model_population(self):
        """Test that models are populated in the listbox."""
        models = self.panel.model_listbox.get(0, tk.END)
        self.assertIn("Logistic Growth", models)
    
    def test_model_selection(self):
        """Test model selection functionality."""
        # Simulate selecting the first model
        self.panel.model_listbox.selection_set(0)
        self.panel._on_model_selection(Mock())
        
        self.assertIsNotNone(self.panel.selected_model)
        self.assertEqual(self.panel.select_button['state'], 'normal')
    
    def test_select_model_callback(self):
        """Test that selecting a model calls the callback."""
        # Select a model first
        self.panel.model_listbox.selection_set(0)
        self.panel._on_model_selection(Mock())
        
        # Click select button
        self.panel._select_model()
        
        self.on_model_selected.assert_called_once()


class TestMainWindow(unittest.TestCase):
    """Test cases for the MainWindow."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Create a mock root to avoid showing actual windows during testing
        self.patcher = patch('gui.main_window.tk.Tk')
        self.mock_tk = self.patcher.start()
        self.mock_root = Mock()
        self.mock_tk.return_value = self.mock_root
        
        # Mock ttk.Style to avoid theme issues in testing
        with patch('gui.main_window.ttk.Style'):
            self.main_window = MainWindow()
    
    def tearDown(self):
        """Clean up test fixtures."""
        self.patcher.stop()
    
    def test_window_initialization(self):
        """Test that the main window initializes correctly."""
        self.mock_root.title.assert_called_with("Biological Simulation UI")
        self.mock_root.geometry.assert_called()
        self.mock_root.minsize.assert_called_with(800, 600)
    
    def test_model_registry_setup(self):
        """Test that models are registered correctly."""
        available_models = self.main_window.model_registry.get_available_models()
        
        # Check that expected models are registered
        expected_models = [
            "Logistic Growth",
            "Lotka-Volterra Predator-Prey", 
            "SIR Epidemic Model",
            "Michaelis-Menten Kinetics",
            "Competitive Inhibition",
            "Allosteric Enzyme (Hill Model)"
        ]
        
        for model in expected_models:
            self.assertIn(model, available_models)
    
    def test_application_state_initialization(self):
        """Test that application state is initialized correctly."""
        state = self.main_window.get_application_state()
        
        self.assertIsNone(state['selected_model'])
        self.assertEqual(state['parameters'], {})
        self.assertEqual(state['simulation_results'], [])
    
    @patch('gui.main_window.messagebox')
    def test_new_session(self, mock_messagebox):
        """Test new session functionality."""
        mock_messagebox.askyesno.return_value = True
        
        # Set some initial state
        self.main_window.application_state['selected_model'] = "Test Model"
        self.main_window.application_state['parameters'] = {'test': 'value'}
        
        # Call new session
        self.main_window._new_session()
        
        # Check that state is reset
        state = self.main_window.get_application_state()
        self.assertIsNone(state['selected_model'])
        self.assertEqual(state['parameters'], {})
        self.assertEqual(state['simulation_results'], [])
    
    @patch('gui.main_window.filedialog')
    @patch('gui.main_window.messagebox')
    def test_save_configuration(self, mock_messagebox, mock_filedialog):
        """Test configuration saving."""
        # Set up mocks
        mock_filedialog.asksaveasfilename.return_value = "test_config.json"
        
        # Set up application state
        self.main_window.current_model = Mock()
        self.main_window.application_state['selected_model'] = "Test Model"
        self.main_window.application_state['parameters'] = {'param1': 'value1'}
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as tmp_file:
            mock_filedialog.asksaveasfilename.return_value = tmp_file.name
            
            # Call save configuration
            self.main_window._save_configuration()
            
            # Verify file was created and contains expected data
            self.assertTrue(os.path.exists(tmp_file.name))
            
            with open(tmp_file.name, 'r') as f:
                saved_config = json.load(f)
            
            self.assertEqual(saved_config['model_name'], "Test Model")
            self.assertEqual(saved_config['parameters'], {'param1': 'value1'})
            
            # Clean up
            os.unlink(tmp_file.name)
    
    @patch('gui.main_window.filedialog')
    @patch('gui.main_window.messagebox')
    def test_load_configuration(self, mock_messagebox, mock_filedialog):
        """Test configuration loading."""
        # Create a temporary config file
        config_data = {
            'model_name': 'Logistic Growth',
            'parameters': {'initial_population': 20.0}
        }
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as tmp_file:
            json.dump(config_data, tmp_file)
            tmp_file.flush()
            
            mock_filedialog.askopenfilename.return_value = tmp_file.name
            
            # Mock the model selection method
            with patch.object(self.main_window, '_on_model_selected') as mock_select:
                self.main_window._load_configuration()
                
                # Verify model was selected and parameters were loaded
                mock_select.assert_called_once_with('Logistic Growth')
                self.assertEqual(self.main_window.application_state['parameters'], 
                               {'initial_population': 20.0})
            
            # Clean up
            os.unlink(tmp_file.name)
    
    def test_model_selection_updates_state(self):
        """Test that model selection updates application state."""
        # Mock the model catalog and current model
        with patch.object(self.main_window, 'model_registry') as mock_registry:
            mock_model = Mock()
            mock_model.get_description.return_value = "Test description"
            mock_registry.get_model.return_value = mock_model
            
            # Call model selection
            self.main_window._on_model_selected("Test Model")
            
            # Verify state was updated
            self.assertEqual(self.main_window.application_state['selected_model'], "Test Model")
            self.assertEqual(self.main_window.current_model, mock_model)
    
    def test_status_message_setting(self):
        """Test setting status messages."""
        with patch.object(self.main_window, 'status_label') as mock_status:
            self.main_window.set_status("Test message")
            mock_status.config.assert_called_with(text="Test message")


class TestMainWindowIntegration(unittest.TestCase):
    """Integration tests for main window with real Tkinter widgets."""
    
    def setUp(self):
        """Set up test fixtures with real Tkinter."""
        self.root = tk.Tk()
        self.root.withdraw()  # Hide window during testing
        
        # Patch the MainWindow's root creation to use our test root
        with patch('gui.main_window.tk.Tk', return_value=self.root):
            with patch('gui.main_window.ttk.Style'):
                self.main_window = MainWindow()
    
    def tearDown(self):
        """Clean up test fixtures."""
        self.root.destroy()
    
    def test_model_catalog_real_interaction(self):
        """Test real interaction with model catalog."""
        catalog = self.main_window.model_catalog
        
        # Verify models are populated
        models = catalog.model_listbox.get(0, tk.END)
        self.assertGreater(len(models), 0)
        
        # Test selecting a model
        catalog.model_listbox.selection_set(0)
        catalog._on_model_selection(Mock())
        
        self.assertIsNotNone(catalog.selected_model)
        self.assertEqual(catalog.select_button['state'], 'normal')
    
    def test_window_lifecycle_methods(self):
        """Test window lifecycle methods don't crash."""
        # These should not raise exceptions
        self.main_window._on_window_configure(Mock(widget=self.root))
        
        # Test closing with no results (should not show dialog)
        with patch('gui.main_window.messagebox.askyesno') as mock_dialog:
            self.main_window._on_closing()
            mock_dialog.assert_not_called()


if __name__ == '__main__':
    # Run tests with minimal GUI interaction
    unittest.main(verbosity=2)