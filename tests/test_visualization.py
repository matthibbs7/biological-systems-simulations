"""
Unit tests for visualization system.
"""
import unittest
from unittest.mock import Mock, patch, MagicMock
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from datetime import datetime

from models.base import SimulationResult
from gui.chart_factory import ChartFactory, ChartType

# Try to import tkinter components, skip GUI tests if not available
try:
    import tkinter as tk
    from gui.visualization import InteractiveChart, MultiSeriesChart
    TKINTER_AVAILABLE = True
except ImportError:
    TKINTER_AVAILABLE = False


class TestChartFactory(unittest.TestCase):
    """Test cases for ChartFactory class."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Create sample simulation result
        self.sample_result = SimulationResult(
            model_name="Test Model",
            parameters={'param1': 1.0, 'param2': 2.0},
            timestamp=datetime.now(),
            execution_time=1.5,
            data={
                'time': np.linspace(0, 10, 100),
                'population': np.exp(np.linspace(0, 2, 100)),
                'growth_rate': np.linspace(1, 0.5, 100),
                'carrying_capacity': np.full(100, 1000)
            },
            metadata={'test': True},
            success=True
        )
    
    def test_create_line_chart(self):
        """Test line chart creation."""
        fig = ChartFactory.create_chart(self.sample_result, ChartType.LINE)
        
        self.assertIsInstance(fig, Figure)
        self.assertEqual(len(fig.get_axes()), 1)
        
        ax = fig.get_axes()[0]
        self.assertTrue(len(ax.get_lines()) > 0)  # Should have plotted lines
        self.assertEqual(ax.get_xlabel(), 'Time')
        self.assertEqual(ax.get_ylabel(), 'Value')
        self.assertIn('Test Model', ax.get_title())
    
    def test_create_line_chart_with_specific_variables(self):
        """Test line chart creation with specific variables."""
        variables = ['population', 'growth_rate']
        fig = ChartFactory.create_chart(self.sample_result, ChartType.LINE, variables)
        
        ax = fig.get_axes()[0]
        lines = ax.get_lines()
        self.assertEqual(len(lines), 2)  # Should have 2 lines for 2 variables
    
    def test_create_scatter_chart(self):
        """Test scatter chart creation."""
        fig = ChartFactory.create_chart(self.sample_result, ChartType.SCATTER)
        
        self.assertIsInstance(fig, Figure)
        ax = fig.get_axes()[0]
        self.assertTrue(len(ax.collections) > 0)  # Should have scatter points
    
    def test_create_scatter_chart_with_variables(self):
        """Test scatter chart with specific variables."""
        variables = ['population', 'growth_rate']
        fig = ChartFactory.create_chart(self.sample_result, ChartType.SCATTER, variables)
        
        ax = fig.get_axes()[0]
        self.assertIn('Population', ax.get_xlabel())
        self.assertIn('Growth Rate', ax.get_ylabel())
    
    def test_create_bar_chart(self):
        """Test bar chart creation."""
        fig = ChartFactory.create_chart(self.sample_result, ChartType.BAR)
        
        self.assertIsInstance(fig, Figure)
        ax = fig.get_axes()[0]
        self.assertTrue(len(ax.patches) > 0)  # Should have bars
        self.assertEqual(ax.get_ylabel(), 'Final Value')
    
    def test_create_histogram_chart(self):
        """Test histogram chart creation."""
        fig = ChartFactory.create_chart(self.sample_result, ChartType.HISTOGRAM)
        
        self.assertIsInstance(fig, Figure)
        axes = fig.get_axes()
        self.assertTrue(len(axes) > 0)
        
        # Check that histograms were created
        for ax in axes:
            self.assertTrue(len(ax.patches) > 0)  # Should have histogram bars
    
    def test_create_phase_portrait(self):
        """Test phase portrait creation."""
        fig = ChartFactory.create_chart(self.sample_result, ChartType.PHASE_PORTRAIT)
        
        self.assertIsInstance(fig, Figure)
        ax = fig.get_axes()[0]
        self.assertTrue(len(ax.get_lines()) > 0)  # Should have trajectory line
        self.assertIn('Phase Portrait', ax.get_title())
    
    def test_create_heatmap_chart(self):
        """Test heatmap chart creation."""
        fig = ChartFactory.create_chart(self.sample_result, ChartType.HEATMAP)
        
        self.assertIsInstance(fig, Figure)
        ax = fig.get_axes()[0]
        self.assertTrue(len(ax.images) > 0)  # Should have heatmap image
        self.assertIn('Correlations', ax.get_title())
    
    def test_invalid_chart_type(self):
        """Test error handling for invalid chart type."""
        with self.assertRaises(ValueError):
            ChartFactory.create_chart(self.sample_result, "invalid_type")
    
    def test_find_time_variable(self):
        """Test time variable detection."""
        data_with_time = {'time': np.array([1, 2, 3]), 'value': np.array([4, 5, 6])}
        time_var = ChartFactory._find_time_variable(data_with_time)
        self.assertEqual(time_var, 'time')
        
        data_with_t = {'t': np.array([1, 2, 3]), 'value': np.array([4, 5, 6])}
        time_var = ChartFactory._find_time_variable(data_with_t)
        self.assertEqual(time_var, 't')
        
        data_without_time = {'value1': np.array([1, 2, 3]), 'value2': np.array([4, 5, 6])}
        time_var = ChartFactory._find_time_variable(data_without_time)
        self.assertIsNone(time_var)
    
    def test_get_suggested_chart_type(self):
        """Test chart type suggestion logic."""
        # Test phase portrait suggestion
        phase_result = SimulationResult(
            model_name="Lotka-Volterra Model",
            parameters={}, timestamp=datetime.now(), execution_time=1.0,
            data={'time': np.array([1, 2, 3]), 'prey': np.array([4, 5, 6])},
            metadata={}, success=True
        )
        suggested = ChartFactory.get_suggested_chart_type(phase_result)
        self.assertEqual(suggested, ChartType.PHASE_PORTRAIT)
        
        # Test default suggestion
        default_result = SimulationResult(
            model_name="Generic Model",
            parameters={}, timestamp=datetime.now(), execution_time=1.0,
            data={'time': np.array([1, 2, 3]), 'value': np.array([4, 5, 6])},
            metadata={}, success=True
        )
        suggested = ChartFactory.get_suggested_chart_type(default_result)
        self.assertEqual(suggested, ChartType.LINE)
    
    def test_line_chart_no_time_variable(self):
        """Test line chart creation when no time variable exists."""
        result_no_time = SimulationResult(
            model_name="Test Model",
            parameters={}, timestamp=datetime.now(), execution_time=1.0,
            data={'value1': np.array([1, 2, 3]), 'value2': np.array([4, 5, 6])},
            metadata={}, success=True
        )
        
        with self.assertRaises(ValueError):
            ChartFactory.create_chart(result_no_time, ChartType.LINE)
    
    def test_scatter_chart_insufficient_variables(self):
        """Test scatter chart creation with insufficient variables."""
        result_one_var = SimulationResult(
            model_name="Test Model",
            parameters={}, timestamp=datetime.now(), execution_time=1.0,
            data={'time': np.array([1, 2, 3]), 'value': np.array([4, 5, 6])},
            metadata={}, success=True
        )
        
        with self.assertRaises(ValueError):
            ChartFactory.create_chart(result_one_var, ChartType.SCATTER)
    
    def test_phase_portrait_insufficient_variables(self):
        """Test phase portrait creation with insufficient variables."""
        result_one_var = SimulationResult(
            model_name="Test Model",
            parameters={}, timestamp=datetime.now(), execution_time=1.0,
            data={'time': np.array([1, 2, 3]), 'value': np.array([4, 5, 6])},
            metadata={}, success=True
        )
        
        with self.assertRaises(ValueError):
            ChartFactory.create_chart(result_one_var, ChartType.PHASE_PORTRAIT)


@unittest.skipUnless(TKINTER_AVAILABLE, "Tkinter not available")
class TestInteractiveChart(unittest.TestCase):
    """Test cases for InteractiveChart class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.root = tk.Tk()
        self.root.withdraw()  # Hide the window during testing
        
        self.sample_result = SimulationResult(
            model_name="Test Model",
            parameters={'param1': 1.0},
            timestamp=datetime.now(),
            execution_time=1.5,
            data={
                'time': np.linspace(0, 10, 50),
                'population': np.exp(np.linspace(0, 2, 50)),
                'growth_rate': np.linspace(1, 0.5, 50)
            },
            metadata={},
            success=True
        )
    
    def tearDown(self):
        """Clean up after tests."""
        self.root.destroy()
    
    @patch('gui.visualization.FigureCanvasTkAgg')
    @patch('gui.visualization.NavigationToolbar2Tk')
    def test_interactive_chart_initialization(self, mock_toolbar, mock_canvas):
        """Test InteractiveChart initialization."""
        mock_canvas_instance = Mock()
        mock_canvas.return_value = mock_canvas_instance
        mock_canvas_instance.get_tk_widget.return_value = Mock()
        
        chart = InteractiveChart(self.root, self.sample_result)
        
        self.assertIsNotNone(chart.frame)
        self.assertIsNotNone(chart.figure)
        self.assertEqual(chart.chart_type_var.get(), ChartType.LINE)
        self.assertIn('population', chart.var_checkboxes)
        self.assertIn('growth_rate', chart.var_checkboxes)
        self.assertNotIn('time', chart.var_checkboxes)  # Time should be excluded
    
    @patch('gui.visualization.FigureCanvasTkAgg')
    @patch('gui.visualization.NavigationToolbar2Tk')
    def test_variable_toggle(self, mock_toolbar, mock_canvas):
        """Test variable visibility toggle."""
        mock_canvas_instance = Mock()
        mock_canvas.return_value = mock_canvas_instance
        mock_canvas_instance.get_tk_widget.return_value = Mock()
        
        chart = InteractiveChart(self.root, self.sample_result)
        
        # Initially all variables should be visible
        self.assertEqual(len(chart.visible_variables), 2)
        
        # Toggle off one variable
        chart.var_checkboxes['population'].set(False)
        chart._on_variable_toggled()
        
        self.assertNotIn('population', chart.visible_variables)
        self.assertIn('growth_rate', chart.visible_variables)
    
    @patch('gui.visualization.FigureCanvasTkAgg')
    @patch('gui.visualization.NavigationToolbar2Tk')
    def test_chart_type_change(self, mock_toolbar, mock_canvas):
        """Test chart type change functionality."""
        mock_canvas_instance = Mock()
        mock_canvas.return_value = mock_canvas_instance
        mock_canvas_instance.get_tk_widget.return_value = Mock()
        mock_canvas_instance.draw = Mock()
        
        chart = InteractiveChart(self.root, self.sample_result)
        
        # Change chart type
        chart.chart_type_var.set(ChartType.SCATTER)
        chart._on_chart_type_changed()
        
        # Verify canvas was redrawn
        mock_canvas_instance.draw.assert_called()
    
    @patch('gui.visualization.FigureCanvasTkAgg')
    @patch('gui.visualization.NavigationToolbar2Tk')
    def test_find_nearest_point(self, mock_toolbar, mock_canvas):
        """Test nearest point finding functionality."""
        mock_canvas_instance = Mock()
        mock_canvas.return_value = mock_canvas_instance
        mock_canvas_instance.get_tk_widget.return_value = Mock()
        
        chart = InteractiveChart(self.root, self.sample_result)
        
        # Test finding nearest point
        info = chart._find_nearest_point(5.0, 10.0)
        self.assertIsNotNone(info)
        self.assertIn('Time:', info)
        self.assertIn('population:', info)
    
    @patch('gui.visualization.FigureCanvasTkAgg')
    @patch('gui.visualization.NavigationToolbar2Tk')
    @patch('tkinter.filedialog.asksaveasfilename')
    @patch('matplotlib.figure.Figure.savefig')
    def test_export_data_image(self, mock_savefig, mock_filedialog, mock_toolbar, mock_canvas):
        """Test data export as image."""
        mock_canvas_instance = Mock()
        mock_canvas.return_value = mock_canvas_instance
        mock_canvas_instance.get_tk_widget.return_value = Mock()
        
        mock_filedialog.return_value = 'test_chart.png'
        
        chart = InteractiveChart(self.root, self.sample_result)
        chart._export_data()
        
        mock_savefig.assert_called_once_with('test_chart.png', dpi=300, bbox_inches='tight')
    
    @patch('gui.visualization.FigureCanvasTkAgg')
    @patch('gui.visualization.NavigationToolbar2Tk')
    @patch('tkinter.filedialog.asksaveasfilename')
    @patch('pandas.DataFrame.to_csv')
    def test_export_data_csv(self, mock_to_csv, mock_filedialog, mock_toolbar, mock_canvas):
        """Test data export as CSV."""
        mock_canvas_instance = Mock()
        mock_canvas.return_value = mock_canvas_instance
        mock_canvas_instance.get_tk_widget.return_value = Mock()
        
        mock_filedialog.return_value = 'test_data.csv'
        
        chart = InteractiveChart(self.root, self.sample_result)
        chart._export_data()
        
        mock_to_csv.assert_called_once_with('test_data.csv', index=False)


@unittest.skipUnless(TKINTER_AVAILABLE, "Tkinter not available")
class TestMultiSeriesChart(unittest.TestCase):
    """Test cases for MultiSeriesChart class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.root = tk.Tk()
        self.root.withdraw()  # Hide the window during testing
        
        self.sample_results = [
            SimulationResult(
                model_name="Model A",
                parameters={'param1': 1.0},
                timestamp=datetime.now(),
                execution_time=1.0,
                data={
                    'time': np.linspace(0, 10, 50),
                    'population': np.exp(np.linspace(0, 1, 50))
                },
                metadata={},
                success=True
            ),
            SimulationResult(
                model_name="Model B",
                parameters={'param1': 2.0},
                timestamp=datetime.now(),
                execution_time=1.5,
                data={
                    'time': np.linspace(0, 10, 50),
                    'population': np.exp(np.linspace(0, 1.5, 50))
                },
                metadata={},
                success=True
            )
        ]
    
    def tearDown(self):
        """Clean up after tests."""
        self.root.destroy()
    
    @patch('gui.visualization.FigureCanvasTkAgg')
    @patch('gui.visualization.NavigationToolbar2Tk')
    def test_multi_series_chart_initialization(self, mock_toolbar, mock_canvas):
        """Test MultiSeriesChart initialization."""
        mock_canvas_instance = Mock()
        mock_canvas.return_value = mock_canvas_instance
        mock_canvas_instance.get_tk_widget.return_value = Mock()
        
        chart = MultiSeriesChart(self.root, self.sample_results)
        
        self.assertIsNotNone(chart.frame)
        self.assertIsNotNone(chart.figure)
        self.assertEqual(len(chart.result_checkboxes), 2)
        self.assertEqual(len(chart.visible_results), 2)
    
    @patch('gui.visualization.FigureCanvasTkAgg')
    @patch('gui.visualization.NavigationToolbar2Tk')
    def test_result_toggle(self, mock_toolbar, mock_canvas):
        """Test result visibility toggle."""
        mock_canvas_instance = Mock()
        mock_canvas.return_value = mock_canvas_instance
        mock_canvas_instance.get_tk_widget.return_value = Mock()
        mock_canvas_instance.draw = Mock()
        
        chart = MultiSeriesChart(self.root, self.sample_results)
        
        # Initially both results should be visible
        self.assertEqual(len(chart.visible_results), 2)
        
        # Toggle off one result
        chart.result_checkboxes[0].set(False)
        chart._on_result_toggled()
        
        self.assertNotIn(0, chart.visible_results)
        self.assertIn(1, chart.visible_results)
    
    @patch('gui.visualization.FigureCanvasTkAgg')
    @patch('gui.visualization.NavigationToolbar2Tk')
    def test_chart_type_change_multi_series(self, mock_toolbar, mock_canvas):
        """Test chart type change in multi-series chart."""
        mock_canvas_instance = Mock()
        mock_canvas.return_value = mock_canvas_instance
        mock_canvas_instance.get_tk_widget.return_value = Mock()
        mock_canvas_instance.draw = Mock()
        
        chart = MultiSeriesChart(self.root, self.sample_results)
        
        # Change chart type
        chart.chart_type_var.set(ChartType.SCATTER)
        chart._on_chart_type_changed()
        
        # Verify canvas was redrawn
        mock_canvas_instance.draw.assert_called()


class TestChartIntegration(unittest.TestCase):
    """Integration tests for chart functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.sample_result = SimulationResult(
            model_name="Integration Test Model",
            parameters={'param1': 1.0, 'param2': 2.0},
            timestamp=datetime.now(),
            execution_time=2.0,
            data={
                'time': np.linspace(0, 20, 200),
                'population': 1000 / (1 + 9 * np.exp(-0.5 * np.linspace(0, 20, 200))),  # Logistic growth
                'growth_rate': 0.5 * (1 - (1000 / (1 + 9 * np.exp(-0.5 * np.linspace(0, 20, 200)))) / 1000),
                'carrying_capacity': np.full(200, 1000)
            },
            metadata={'model_type': 'logistic_growth'},
            success=True
        )
    
    def test_chart_creation_pipeline(self):
        """Test the complete chart creation pipeline."""
        # Test all chart types can be created
        chart_types = [ChartType.LINE, ChartType.SCATTER, ChartType.BAR, 
                      ChartType.HISTOGRAM, ChartType.PHASE_PORTRAIT, ChartType.HEATMAP]
        
        for chart_type in chart_types:
            try:
                fig = ChartFactory.create_chart(self.sample_result, chart_type)
                self.assertIsInstance(fig, Figure)
                self.assertTrue(len(fig.get_axes()) > 0)
            except ValueError as e:
                # Some chart types may not be applicable to all data
                if "Need at least" in str(e):
                    continue  # Expected for scatter/phase portrait with insufficient variables
                else:
                    raise
    
    def test_chart_data_integrity(self):
        """Test that chart data matches original simulation data."""
        fig = ChartFactory.create_chart(self.sample_result, ChartType.LINE)
        ax = fig.get_axes()[0]
        
        # Check that plotted data matches original data
        lines = ax.get_lines()
        self.assertTrue(len(lines) > 0)
        
        # Find the population line
        population_line = None
        for line in lines:
            if 'Population' in line.get_label():
                population_line = line
                break
        
        if population_line:
            plotted_x = population_line.get_xdata()
            plotted_y = population_line.get_ydata()
            
            # Data should match (allowing for floating point precision)
            np.testing.assert_array_almost_equal(plotted_x, self.sample_result.data['time'])
            np.testing.assert_array_almost_equal(plotted_y, self.sample_result.data['population'])
    
    def test_chart_visual_elements(self):
        """Test that charts have proper visual elements."""
        fig = ChartFactory.create_chart(self.sample_result, ChartType.LINE)
        ax = fig.get_axes()[0]
        
        # Check labels and title
        self.assertIsNotNone(ax.get_xlabel())
        self.assertIsNotNone(ax.get_ylabel())
        self.assertIsNotNone(ax.get_title())
        
        # Check legend
        legend = ax.get_legend()
        if legend:
            self.assertTrue(len(legend.get_texts()) > 0)
        
        # Check grid
        self.assertTrue(ax.get_gridlines() or ax.xaxis.get_gridlines() or ax.yaxis.get_gridlines())


if __name__ == '__main__':
    unittest.main()