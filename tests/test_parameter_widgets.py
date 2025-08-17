"""
Unit tests for parameter input widgets.
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from models.base import Parameter, ParameterType, ValidationResult

# Mock tkinter modules
tk_mock = MagicMock()
ttk_mock = MagicMock()

with patch.dict('sys.modules', {'tkinter': tk_mock, 'tkinter.ttk': ttk_mock}):
    from gui.parameter_widgets import (
        ToolTip, BaseParameterWidget, FloatParameterWidget, IntegerParameterWidget,
        BooleanParameterWidget, ChoiceParameterWidget, RangeParameterWidget,
        ParameterWidgetFactory, ParameterInputPanel
    )


class TestToolTip:
    """Test ToolTip class functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.widget = Mock()
        self.tooltip = ToolTip(self.widget, "Test tooltip text")
    
    def test_tooltip_creation(self):
        """Test tooltip creation and initialization."""
        assert self.tooltip.widget == self.widget
        assert self.tooltip.text == "Test tooltip text"
        assert self.tooltip.delay == 500
        assert self.tooltip.tooltip_window is None
    
    def test_tooltip_text_update(self):
        """Test updating tooltip text."""
        new_text = "Updated tooltip text"
        self.tooltip.update_text(new_text)
        assert self.tooltip.text == new_text


class TestParameterWidgets:
    """Test parameter widget classes."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.parent = Mock()
        self.validation_callback = Mock()
        
        # Create test parameters
        self.float_param = Parameter(
            name="test_float",
            description="Test float parameter",
            parameter_type=ParameterType.FLOAT,
            default_value=5.0,
            min_value=0.0,
            max_value=10.0
        )
        
        self.int_param = Parameter(
            name="test_int",
            description="Test integer parameter",
            parameter_type=ParameterType.INTEGER,
            default_value=50,
            min_value=1,
            max_value=100
        )
        
        self.bool_param = Parameter(
            name="test_bool",
            description="Test boolean parameter",
            parameter_type=ParameterType.BOOLEAN,
            default_value=True
        )
        
        self.choice_param = Parameter(
            name="test_choice",
            description="Test choice parameter",
            parameter_type=ParameterType.CHOICE,
            default_value="option1",
            choices=["option1", "option2", "option3"]
        )
        
        self.range_param = Parameter(
            name="test_range",
            description="Test range parameter",
            parameter_type=ParameterType.RANGE,
            default_value=[0.0, 10.0],
            min_value=0.0,
            max_value=100.0
        )
    
    @patch('gui.parameter_widgets.tk')
    def test_float_widget_creation(self, mock_tk):
        """Test FloatParameterWidget creation and initialization."""
        # Mock tkinter components
        mock_tk.StringVar.return_value.get.return_value = "5.0"
        mock_tk.DoubleVar.return_value.get.return_value = 5.0
        
        widget = FloatParameterWidget(self.parent, self.float_param, self.validation_callback)
        
        assert widget.parameter == self.float_param
        assert widget.validation_callback == self.validation_callback
        assert widget.get_value() == 5.0
    
    def test_float_widget_without_slider(self):
        """Test FloatParameterWidget without slider."""
        # Parameter without min/max values
        param_no_range = Parameter(
            name="test_float_no_range",
            description="Test float without range",
            parameter_type=ParameterType.FLOAT,
            default_value=3.14
        )
        
        widget = FloatParameterWidget(self.parent, param_no_range, use_slider=False)
        assert widget.use_slider is False
        assert not hasattr(widget, 'slider')
    
    def test_float_widget_value_setting(self):
        """Test setting values in FloatParameterWidget."""
        widget = FloatParameterWidget(self.parent, self.float_param, self.validation_callback)
        
        # Set valid value
        widget.set_value(7.5)
        assert widget.get_value() == 7.5
        assert widget.entry_var.get() == "7.5"
        assert widget.slider_var.get() == 7.5
    
    def test_float_widget_validation(self):
        """Test validation in FloatParameterWidget."""
        widget = FloatParameterWidget(self.parent, self.float_param, self.validation_callback)
        
        # Test valid value
        widget.entry_var.set("8.0")
        widget._on_entry_change()
        assert widget.get_value() == 8.0
        self.validation_callback.assert_called()
        
        # Test invalid value (out of range)
        widget.entry_var.set("15.0")
        widget._on_entry_change()
        # Value should not be updated for invalid input
        assert widget.get_value() == 8.0
    
    def test_integer_widget_creation(self):
        """Test IntegerParameterWidget creation and initialization."""
        widget = IntegerParameterWidget(self.parent, self.int_param, self.validation_callback)
        
        assert widget.parameter == self.int_param
        assert widget.get_value() == 50
        assert widget.spinbox_var.get() == "50"
        assert widget.slider_var.get() == 50
    
    def test_integer_widget_value_setting(self):
        """Test setting values in IntegerParameterWidget."""
        widget = IntegerParameterWidget(self.parent, self.int_param, self.validation_callback)
        
        # Set valid value
        widget.set_value(75)
        assert widget.get_value() == 75
        assert widget.spinbox_var.get() == "75"
        assert widget.slider_var.get() == 75
    
    def test_integer_widget_validation(self):
        """Test validation in IntegerParameterWidget."""
        widget = IntegerParameterWidget(self.parent, self.int_param, self.validation_callback)
        
        # Test valid value
        widget.spinbox_var.set("80")
        widget._on_spinbox_change()
        assert widget.get_value() == 80
        self.validation_callback.assert_called()
        
        # Test invalid value (out of range)
        widget.spinbox_var.set("150")
        widget._on_spinbox_change()
        # Value should not be updated for invalid input
        assert widget.get_value() == 80
    
    def test_boolean_widget_creation(self):
        """Test BooleanParameterWidget creation and initialization."""
        widget = BooleanParameterWidget(self.parent, self.bool_param, self.validation_callback)
        
        assert widget.parameter == self.bool_param
        assert widget.get_value() is True
        assert widget.checkbox_var.get() is True
    
    def test_boolean_widget_value_setting(self):
        """Test setting values in BooleanParameterWidget."""
        widget = BooleanParameterWidget(self.parent, self.bool_param, self.validation_callback)
        
        # Set value to False
        widget.set_value(False)
        assert widget.get_value() is False
        assert widget.checkbox_var.get() is False
    
    def test_boolean_widget_interaction(self):
        """Test user interaction with BooleanParameterWidget."""
        widget = BooleanParameterWidget(self.parent, self.bool_param, self.validation_callback)
        
        # Simulate checkbox click
        widget.checkbox_var.set(False)
        widget._on_checkbox_change()
        assert widget.get_value() is False
        self.validation_callback.assert_called()
    
    def test_choice_widget_creation(self):
        """Test ChoiceParameterWidget creation and initialization."""
        widget = ChoiceParameterWidget(self.parent, self.choice_param, self.validation_callback)
        
        assert widget.parameter == self.choice_param
        assert widget.get_value() == "option1"
        assert widget.combobox_var.get() == "option1"
        assert widget.combobox['values'] == ("option1", "option2", "option3")
    
    def test_choice_widget_value_setting(self):
        """Test setting values in ChoiceParameterWidget."""
        widget = ChoiceParameterWidget(self.parent, self.choice_param, self.validation_callback)
        
        # Set valid choice
        widget.set_value("option2")
        assert widget.get_value() == "option2"
        assert widget.combobox_var.get() == "option2"
    
    def test_choice_widget_selection(self):
        """Test selection in ChoiceParameterWidget."""
        widget = ChoiceParameterWidget(self.parent, self.choice_param, self.validation_callback)
        
        # Simulate selection
        widget.combobox_var.set("option3")
        # Create mock event
        mock_event = Mock()
        widget._on_combobox_change(mock_event)
        assert widget.get_value() == "option3"
        self.validation_callback.assert_called()
    
    def test_range_widget_creation(self):
        """Test RangeParameterWidget creation and initialization."""
        widget = RangeParameterWidget(self.parent, self.range_param, self.validation_callback)
        
        assert widget.parameter == self.range_param
        assert widget.get_value() == [0.0, 10.0]
        assert widget.min_var.get() == "0.0"
        assert widget.max_var.get() == "10.0"
    
    def test_range_widget_value_setting(self):
        """Test setting values in RangeParameterWidget."""
        widget = RangeParameterWidget(self.parent, self.range_param, self.validation_callback)
        
        # Set valid range
        widget.set_value([2.5, 7.5])
        assert widget.get_value() == [2.5, 7.5]
        assert widget.min_var.get() == "2.5"
        assert widget.max_var.get() == "7.5"
    
    def test_range_widget_validation(self):
        """Test validation in RangeParameterWidget."""
        widget = RangeParameterWidget(self.parent, self.range_param, self.validation_callback)
        
        # Test valid range
        widget.min_var.set("3.0")
        widget.max_var.set("8.0")
        widget._on_range_change()
        assert widget.get_value() == [3.0, 8.0]
        self.validation_callback.assert_called()
        
        # Test invalid range (min > max)
        widget.min_var.set("9.0")
        widget.max_var.set("5.0")
        widget._on_range_change()
        # Value should not be updated for invalid input
        assert widget.get_value() == [3.0, 8.0]
    
    def test_widget_enable_disable(self):
        """Test enabling and disabling widgets."""
        widgets = [
            FloatParameterWidget(self.parent, self.float_param),
            IntegerParameterWidget(self.parent, self.int_param),
            BooleanParameterWidget(self.parent, self.bool_param),
            ChoiceParameterWidget(self.parent, self.choice_param),
            RangeParameterWidget(self.parent, self.range_param)
        ]
        
        for widget in widgets:
            # Test disable
            widget.disable()
            # Note: Actual state checking would require widget to be packed and displayed
            
            # Test enable
            widget.enable()
            # Note: Actual state checking would require widget to be packed and displayed


class TestParameterWidgetFactory:
    """Test ParameterWidgetFactory class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.root = tk.Tk()
        self.root.withdraw()
        self.parent = tk.Frame(self.root)
    
    def teardown_method(self):
        """Clean up after tests."""
        self.root.destroy()
    
    def test_create_float_widget(self):
        """Test creating float widget through factory."""
        param = Parameter(
            name="test_float",
            description="Test float",
            parameter_type=ParameterType.FLOAT,
            default_value=1.0
        )
        
        widget = ParameterWidgetFactory.create_widget(self.parent, param)
        assert isinstance(widget, FloatParameterWidget)
        assert widget.parameter == param
    
    def test_create_integer_widget(self):
        """Test creating integer widget through factory."""
        param = Parameter(
            name="test_int",
            description="Test integer",
            parameter_type=ParameterType.INTEGER,
            default_value=10
        )
        
        widget = ParameterWidgetFactory.create_widget(self.parent, param)
        assert isinstance(widget, IntegerParameterWidget)
        assert widget.parameter == param
    
    def test_create_boolean_widget(self):
        """Test creating boolean widget through factory."""
        param = Parameter(
            name="test_bool",
            description="Test boolean",
            parameter_type=ParameterType.BOOLEAN,
            default_value=False
        )
        
        widget = ParameterWidgetFactory.create_widget(self.parent, param)
        assert isinstance(widget, BooleanParameterWidget)
        assert widget.parameter == param
    
    def test_create_choice_widget(self):
        """Test creating choice widget through factory."""
        param = Parameter(
            name="test_choice",
            description="Test choice",
            parameter_type=ParameterType.CHOICE,
            default_value="a",
            choices=["a", "b", "c"]
        )
        
        widget = ParameterWidgetFactory.create_widget(self.parent, param)
        assert isinstance(widget, ChoiceParameterWidget)
        assert widget.parameter == param
    
    def test_create_range_widget(self):
        """Test creating range widget through factory."""
        param = Parameter(
            name="test_range",
            description="Test range",
            parameter_type=ParameterType.RANGE,
            default_value=[0, 10]
        )
        
        widget = ParameterWidgetFactory.create_widget(self.parent, param)
        assert isinstance(widget, RangeParameterWidget)
        assert widget.parameter == param
    
    def test_create_widget_with_kwargs(self):
        """Test creating widget with additional kwargs."""
        param = Parameter(
            name="test_float",
            description="Test float",
            parameter_type=ParameterType.FLOAT,
            default_value=1.0,
            min_value=0.0,
            max_value=10.0
        )
        
        # Create widget without slider
        widget = ParameterWidgetFactory.create_widget(self.parent, param, use_slider=False)
        assert isinstance(widget, FloatParameterWidget)
        assert widget.use_slider is False
    
    def test_create_widget_unsupported_type(self):
        """Test creating widget with unsupported parameter type."""
        # Create parameter with invalid type (this would normally not happen)
        param = Parameter(
            name="test_invalid",
            description="Test invalid",
            parameter_type="invalid_type",  # This would cause an error
            default_value=None
        )
        
        with pytest.raises(ValueError, match="Unsupported parameter type"):
            ParameterWidgetFactory.create_widget(self.parent, param)


class TestParameterInputPanel:
    """Test ParameterInputPanel class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.root = tk.Tk()
        self.root.withdraw()
        self.parent = tk.Frame(self.root)
        self.validation_callback = Mock()
        
        # Create test parameters
        self.parameters = [
            Parameter(
                name="param1",
                description="First parameter",
                parameter_type=ParameterType.FLOAT,
                default_value=1.0,
                min_value=0.0,
                max_value=10.0
            ),
            Parameter(
                name="param2",
                description="Second parameter",
                parameter_type=ParameterType.INTEGER,
                default_value=5,
                min_value=1,
                max_value=100
            ),
            Parameter(
                name="param3",
                description="Third parameter",
                parameter_type=ParameterType.BOOLEAN,
                default_value=True
            )
        ]
    
    def teardown_method(self):
        """Clean up after tests."""
        self.root.destroy()
    
    def test_panel_creation(self):
        """Test ParameterInputPanel creation."""
        panel = ParameterInputPanel(self.parent, self.parameters, self.validation_callback)
        
        assert len(panel.widgets) == 3
        assert "param1" in panel.widgets
        assert "param2" in panel.widgets
        assert "param3" in panel.widgets
        
        # Check widget types
        assert isinstance(panel.widgets["param1"], FloatParameterWidget)
        assert isinstance(panel.widgets["param2"], IntegerParameterWidget)
        assert isinstance(panel.widgets["param3"], BooleanParameterWidget)
    
    def test_get_parameter_values(self):
        """Test getting all parameter values from panel."""
        panel = ParameterInputPanel(self.parent, self.parameters, self.validation_callback)
        
        values = panel.get_parameter_values()
        assert values["param1"] == 1.0
        assert values["param2"] == 5
        assert values["param3"] is True
    
    def test_set_parameter_values(self):
        """Test setting parameter values in panel."""
        panel = ParameterInputPanel(self.parent, self.parameters, self.validation_callback)
        
        new_values = {
            "param1": 3.5,
            "param2": 25,
            "param3": False
        }
        
        panel.set_parameter_values(new_values)
        
        # Verify values were set
        values = panel.get_parameter_values()
        assert values["param1"] == 3.5
        assert values["param2"] == 25
        assert values["param3"] is False
    
    def test_get_widget(self):
        """Test getting specific widget from panel."""
        panel = ParameterInputPanel(self.parent, self.parameters, self.validation_callback)
        
        widget = panel.get_widget("param1")
        assert isinstance(widget, FloatParameterWidget)
        assert widget.parameter.name == "param1"
        
        # Test non-existent widget
        widget = panel.get_widget("non_existent")
        assert widget is None
    
    def test_enable_disable_all(self):
        """Test enabling and disabling all widgets in panel."""
        panel = ParameterInputPanel(self.parent, self.parameters, self.validation_callback)
        
        # Test disable all
        panel.disable_all()
        # Note: Actual state checking would require widgets to be packed and displayed
        
        # Test enable all
        panel.enable_all()
        # Note: Actual state checking would require widgets to be packed and displayed
    
    def test_panel_with_empty_parameters(self):
        """Test panel creation with empty parameter list."""
        panel = ParameterInputPanel(self.parent, [], self.validation_callback)
        
        assert len(panel.widgets) == 0
        assert panel.get_parameter_values() == {}


class TestParameterWidgetIntegration:
    """Integration tests for parameter widgets with realistic scenarios."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.root = tk.Tk()
        self.root.withdraw()
        self.parent = tk.Frame(self.root)
        
        # Create realistic biological parameters
        self.bio_parameters = [
            Parameter(
                name="growth_rate",
                description="Population growth rate (per year)",
                parameter_type=ParameterType.FLOAT,
                default_value=0.1,
                min_value=0.001,
                max_value=2.0
            ),
            Parameter(
                name="carrying_capacity",
                description="Maximum sustainable population",
                parameter_type=ParameterType.INTEGER,
                default_value=1000,
                min_value=1,
                max_value=100000
            ),
            Parameter(
                name="enable_stochasticity",
                description="Include random environmental effects",
                parameter_type=ParameterType.BOOLEAN,
                default_value=False
            ),
            Parameter(
                name="model_type",
                description="Type of population model to use",
                parameter_type=ParameterType.CHOICE,
                default_value="logistic",
                choices=["exponential", "logistic", "gompertz"]
            ),
            Parameter(
                name="temperature_range",
                description="Temperature range for simulation (°C)",
                parameter_type=ParameterType.RANGE,
                default_value=[15.0, 25.0],
                min_value=0.0,
                max_value=50.0
            )
        ]
    
    def teardown_method(self):
        """Clean up after tests."""
        self.root.destroy()
    
    def test_realistic_parameter_panel(self):
        """Test parameter panel with realistic biological parameters."""
        validation_results = []
        
        def validation_callback(param_name, result):
            validation_results.append((param_name, result))
        
        panel = ParameterInputPanel(self.parent, self.bio_parameters, validation_callback)
        
        # Test initial values
        values = panel.get_parameter_values()
        assert values["growth_rate"] == 0.1
        assert values["carrying_capacity"] == 1000
        assert values["enable_stochasticity"] is False
        assert values["model_type"] == "logistic"
        assert values["temperature_range"] == [15.0, 25.0]
        
        # Test setting realistic scenario values
        scenario_values = {
            "growth_rate": 0.05,
            "carrying_capacity": 2500,
            "enable_stochasticity": True,
            "model_type": "gompertz",
            "temperature_range": [18.0, 22.0]
        }
        
        panel.set_parameter_values(scenario_values)
        updated_values = panel.get_parameter_values()
        
        for param_name, expected_value in scenario_values.items():
            assert updated_values[param_name] == expected_value
    
    def test_parameter_validation_feedback(self):
        """Test real-time validation feedback in widgets."""
        validation_results = []
        
        def validation_callback(param_name, result):
            validation_results.append((param_name, result))
        
        # Create single widget for detailed testing
        growth_param = self.bio_parameters[0]  # growth_rate parameter
        widget = FloatParameterWidget(self.parent, growth_param, validation_callback)
        
        # Test valid value
        widget.entry_var.set("0.5")
        widget._on_entry_change()
        
        # Check that validation callback was called
        assert len(validation_results) > 0
        last_result = validation_results[-1]
        assert last_result[0] == "growth_rate"
        assert last_result[1].is_valid
        
        # Test invalid value (out of range)
        validation_results.clear()
        widget.entry_var.set("5.0")  # Above max value of 2.0
        widget._on_entry_change()
        
        # Check validation failure
        assert len(validation_results) > 0
        last_result = validation_results[-1]
        assert last_result[0] == "growth_rate"
        assert not last_result[1].is_valid
        assert "above maximum" in last_result[1].errors[0]
    
    def test_widget_interaction_workflow(self):
        """Test complete workflow of widget interactions."""
        panel = ParameterInputPanel(self.parent, self.bio_parameters)
        
        # Simulate user changing growth rate
        growth_widget = panel.get_widget("growth_rate")
        growth_widget.set_value(0.8)
        assert growth_widget.get_value() == 0.8
        
        # Simulate user changing model type
        model_widget = panel.get_widget("model_type")
        model_widget.set_value("exponential")
        assert model_widget.get_value() == "exponential"
        
        # Simulate user enabling stochasticity
        stoch_widget = panel.get_widget("enable_stochasticity")
        stoch_widget.set_value(True)
        assert stoch_widget.get_value() is True
        
        # Simulate user adjusting temperature range
        temp_widget = panel.get_widget("temperature_range")
        temp_widget.set_value([20.0, 30.0])
        assert temp_widget.get_value() == [20.0, 30.0]
        
        # Verify all changes are reflected in panel values
        final_values = panel.get_parameter_values()
        assert final_values["growth_rate"] == 0.8
        assert final_values["model_type"] == "exponential"
        assert final_values["enable_stochasticity"] is True
        assert final_values["temperature_range"] == [20.0, 30.0]