"""
Unit tests for data export functionality.
"""
import unittest
import tempfile
import os
import json
import csv
from pathlib import Path
from unittest.mock import Mock, patch
import numpy as np
import pandas as pd
from matplotlib.figure import Figure
import matplotlib.pyplot as plt
from datetime import datetime

from models.base import SimulationResult
from gui.data_export import DataExporter, ComparisonExporter, ExportFormat


class TestDataExporter(unittest.TestCase):
    """Test cases for DataExporter class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.exporter = DataExporter()
        self.temp_dir = tempfile.mkdtemp()
        
        # Create sample simulation result
        self.sample_result = SimulationResult(
            model_name="Test Model",
            parameters={'param1': 1.0, 'param2': 2.0},
            timestamp=datetime(2023, 1, 1, 12, 0, 0),
            execution_time=1.5,
            data={
                'time': np.linspace(0, 10, 100),
                'population': np.exp(np.linspace(0, 2, 100)),
                'growth_rate': np.linspace(1, 0.5, 100)
            },
            metadata={'test': True},
            success=True
        )
    
    def tearDown(self):
        """Clean up after tests."""
        # Clean up temporary files
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_export_csv_with_metadata(self):
        """Test CSV export with metadata."""
        filepath = os.path.join(self.temp_dir, 'test_data.csv')
        
        success = self.exporter.export_simulation_data(
            self.sample_result, filepath, ExportFormat.CSV, include_metadata=True
        )
        
        self.assertTrue(success)
        self.assertTrue(os.path.exists(filepath))
        
        # Check file contents
        with open(filepath, 'r') as f:
            content = f.read()
            self.assertIn('# Model: Test Model', content)
            self.assertIn('#   param1: 1.0', content)
            self.assertIn('time,population,growth_rate', content)
    
    def test_export_csv_without_metadata(self):
        """Test CSV export without metadata."""
        filepath = os.path.join(self.temp_dir, 'test_data_no_meta.csv')
        
        success = self.exporter.export_simulation_data(
            self.sample_result, filepath, ExportFormat.CSV, include_metadata=False
        )
        
        self.assertTrue(success)
        self.assertTrue(os.path.exists(filepath))
        
        # Check that no metadata comments are present
        with open(filepath, 'r') as f:
            content = f.read()
            self.assertNotIn('# Model:', content)
            self.assertIn('time,population,growth_rate', content)
    
    def test_export_json_with_metadata(self):
        """Test JSON export with metadata."""
        filepath = os.path.join(self.temp_dir, 'test_data.json')
        
        success = self.exporter.export_simulation_data(
            self.sample_result, filepath, ExportFormat.JSON, include_metadata=True
        )
        
        self.assertTrue(success)
        self.assertTrue(os.path.exists(filepath))
        
        # Check file contents
        with open(filepath, 'r') as f:
            data = json.load(f)
            self.assertIn('data', data)
            self.assertIn('metadata', data)
            self.assertEqual(data['metadata']['model_name'], 'Test Model')
            self.assertIn('time', data['data'])
            self.assertIn('population', data['data'])
    
    def test_export_json_without_metadata(self):
        """Test JSON export without metadata."""
        filepath = os.path.join(self.temp_dir, 'test_data_no_meta.json')
        
        success = self.exporter.export_simulation_data(
            self.sample_result, filepath, ExportFormat.JSON, include_metadata=False
        )
        
        self.assertTrue(success)
        self.assertTrue(os.path.exists(filepath))
        
        # Check file contents
        with open(filepath, 'r') as f:
            data = json.load(f)
            self.assertIn('data', data)
            self.assertNotIn('metadata', data)
    
    def test_export_excel_with_metadata(self):
        """Test Excel export with metadata."""
        filepath = os.path.join(self.temp_dir, 'test_data.xlsx')
        
        success = self.exporter.export_simulation_data(
            self.sample_result, filepath, ExportFormat.EXCEL, include_metadata=True
        )
        
        self.assertTrue(success)
        self.assertTrue(os.path.exists(filepath))
        
        # Check file contents
        df_data = pd.read_excel(filepath, sheet_name='Data')
        self.assertIn('time', df_data.columns)
        self.assertIn('population', df_data.columns)
        
        df_metadata = pd.read_excel(filepath, sheet_name='Metadata')
        self.assertIn('Property', df_metadata.columns)
        self.assertIn('Value', df_metadata.columns)
    
    def test_export_excel_without_metadata(self):
        """Test Excel export without metadata."""
        filepath = os.path.join(self.temp_dir, 'test_data_no_meta.xlsx')
        
        success = self.exporter.export_simulation_data(
            self.sample_result, filepath, ExportFormat.EXCEL, include_metadata=False
        )
        
        self.assertTrue(success)
        self.assertTrue(os.path.exists(filepath))
        
        # Check that only data sheet exists
        with pd.ExcelFile(filepath) as xls:
            self.assertIn('Data', xls.sheet_names)
            self.assertNotIn('Metadata', xls.sheet_names)
    
    def test_export_chart_png(self):
        """Test chart export as PNG."""
        # Create a simple figure
        fig = Figure(figsize=(8, 6))
        ax = fig.add_subplot(111)
        ax.plot([1, 2, 3, 4], [1, 4, 2, 3])
        ax.set_title('Test Chart')
        
        filepath = os.path.join(self.temp_dir, 'test_chart.png')
        
        success = self.exporter.export_chart(fig, filepath, ExportFormat.PNG)
        
        self.assertTrue(success)
        self.assertTrue(os.path.exists(filepath))
    
    def test_export_chart_svg(self):
        """Test chart export as SVG."""
        # Create a simple figure
        fig = Figure(figsize=(8, 6))
        ax = fig.add_subplot(111)
        ax.plot([1, 2, 3, 4], [1, 4, 2, 3])
        ax.set_title('Test Chart')
        
        filepath = os.path.join(self.temp_dir, 'test_chart.svg')
        
        success = self.exporter.export_chart(fig, filepath, ExportFormat.SVG)
        
        self.assertTrue(success)
        self.assertTrue(os.path.exists(filepath))
    
    def test_export_chart_pdf(self):
        """Test chart export as PDF."""
        # Create a simple figure
        fig = Figure(figsize=(8, 6))
        ax = fig.add_subplot(111)
        ax.plot([1, 2, 3, 4], [1, 4, 2, 3])
        ax.set_title('Test Chart')
        
        filepath = os.path.join(self.temp_dir, 'test_chart.pdf')
        
        success = self.exporter.export_chart(fig, filepath, ExportFormat.PDF)
        
        self.assertTrue(success)
        self.assertTrue(os.path.exists(filepath))
    
    def test_batch_export_data(self):
        """Test batch export of multiple simulation results."""
        # Create multiple results
        results = []
        for i in range(3):
            result = SimulationResult(
                model_name=f"Model_{i}",
                parameters={'param': i},
                timestamp=datetime(2023, 1, 1, 12, i, 0),
                execution_time=1.0 + i,
                data={
                    'time': np.linspace(0, 10, 50),
                    'value': np.random.random(50)
                },
                metadata={},
                success=True
            )
            results.append(result)
        
        exported_files = self.exporter.batch_export_data(
            results, self.temp_dir, ExportFormat.CSV
        )
        
        self.assertEqual(len(exported_files), 3)
        for filepath in exported_files:
            self.assertTrue(os.path.exists(filepath))
    
    def test_batch_export_charts(self):
        """Test batch export of multiple charts."""
        # Create multiple figures
        figures = []
        for i in range(3):
            fig = Figure(figsize=(6, 4))
            ax = fig.add_subplot(111)
            ax.plot(np.random.random(10))
            ax.set_title(f'Chart {i}')
            figures.append((fig, f'chart_{i}'))
        
        exported_files = self.exporter.batch_export_charts(
            figures, self.temp_dir, ExportFormat.PNG
        )
        
        self.assertEqual(len(exported_files), 3)
        for filepath in exported_files:
            self.assertTrue(os.path.exists(filepath))
            self.assertTrue(filepath.endswith('.png'))
    
    def test_create_export_summary(self):
        """Test creation of export summary."""
        results = [self.sample_result]
        
        summary_path = self.exporter.create_export_summary(results, self.temp_dir)
        
        self.assertTrue(os.path.exists(summary_path))
        
        with open(summary_path, 'r') as f:
            summary = json.load(f)
            self.assertEqual(summary['total_results'], 1)
            self.assertIn('results_summary', summary)
            self.assertEqual(len(summary['results_summary']), 1)
    
    def test_get_supported_formats(self):
        """Test getting supported formats."""
        formats = self.exporter.get_supported_formats()
        
        self.assertIn('data', formats)
        self.assertIn('image', formats)
        self.assertIn(ExportFormat.CSV, formats['data'])
        self.assertIn(ExportFormat.PNG, formats['image'])
    
    def test_validate_export_path_valid(self):
        """Test export path validation with valid path."""
        filepath = os.path.join(self.temp_dir, 'valid_file.csv')
        
        is_valid, error_msg = self.exporter.validate_export_path(filepath, ExportFormat.CSV)
        
        self.assertTrue(is_valid)
        self.assertEqual(error_msg, "")
    
    def test_validate_export_path_invalid_format(self):
        """Test export path validation with invalid format."""
        filepath = os.path.join(self.temp_dir, 'file.csv')
        
        is_valid, error_msg = self.exporter.validate_export_path(filepath, "invalid_format")
        
        self.assertFalse(is_valid)
        self.assertIn("Unsupported format", error_msg)
    
    def test_validate_export_path_wrong_extension(self):
        """Test export path validation with wrong extension."""
        filepath = os.path.join(self.temp_dir, 'file.txt')
        
        is_valid, error_msg = self.exporter.validate_export_path(filepath, ExportFormat.CSV)
        
        self.assertFalse(is_valid)
        self.assertIn("File extension should be", error_msg)
    
    def test_export_invalid_format(self):
        """Test export with invalid format."""
        filepath = os.path.join(self.temp_dir, 'test.invalid')
        
        success = self.exporter.export_simulation_data(
            self.sample_result, filepath, "invalid_format"
        )
        
        self.assertFalse(success)
    
    def test_export_chart_invalid_format(self):
        """Test chart export with invalid format."""
        fig = Figure()
        filepath = os.path.join(self.temp_dir, 'test.invalid')
        
        success = self.exporter.export_chart(fig, filepath, "invalid_format")
        
        self.assertFalse(success)


class TestComparisonExporter(unittest.TestCase):
    """Test cases for ComparisonExporter class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.exporter = ComparisonExporter()
        self.temp_dir = tempfile.mkdtemp()
        
        # Create sample simulation results for comparison
        self.sample_results = []
        for i in range(3):
            result = SimulationResult(
                model_name=f"Model_{i}",
                parameters={'param1': i, 'param2': i * 2},
                timestamp=datetime(2023, 1, 1, 12, i, 0),
                execution_time=1.0 + i * 0.5,
                data={
                    'time': np.linspace(0, 10, 50),
                    'population': np.exp(np.linspace(0, 1 + i * 0.5, 50)),
                    'growth_rate': np.linspace(1, 0.5 + i * 0.1, 50)
                },
                metadata={},
                success=True
            )
            self.sample_results.append(result)
    
    def tearDown(self):
        """Clean up after tests."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_export_comparison_table_csv(self):
        """Test comparison table export as CSV."""
        filepath = os.path.join(self.temp_dir, 'comparison.csv')
        
        success = self.exporter.export_comparison_table(
            self.sample_results, filepath, format_type=ExportFormat.CSV
        )
        
        self.assertTrue(success)
        self.assertTrue(os.path.exists(filepath))
        
        # Check file contents
        df = pd.read_csv(filepath)
        self.assertEqual(len(df), 3)  # Three results
        self.assertIn('Model_Name', df.columns)
        self.assertIn('Execution_Time', df.columns)
    
    def test_export_comparison_table_excel(self):
        """Test comparison table export as Excel."""
        filepath = os.path.join(self.temp_dir, 'comparison.xlsx')
        
        success = self.exporter.export_comparison_table(
            self.sample_results, filepath, format_type=ExportFormat.EXCEL
        )
        
        self.assertTrue(success)
        self.assertTrue(os.path.exists(filepath))
        
        # Check file contents
        with pd.ExcelFile(filepath) as xls:
            self.assertIn('Summary', xls.sheet_names)
            self.assertIn('Statistics', xls.sheet_names)
    
    def test_export_comparison_table_json(self):
        """Test comparison table export as JSON."""
        filepath = os.path.join(self.temp_dir, 'comparison.json')
        
        success = self.exporter.export_comparison_table(
            self.sample_results, filepath, format_type=ExportFormat.JSON
        )
        
        self.assertTrue(success)
        self.assertTrue(os.path.exists(filepath))
        
        # Check file contents
        with open(filepath, 'r') as f:
            data = json.load(f)
            self.assertIn('metadata', data)
            self.assertIn('results', data)
            self.assertEqual(len(data['results']), 3)
    
    def test_export_parameter_comparison_csv(self):
        """Test parameter comparison export as CSV."""
        filepath = os.path.join(self.temp_dir, 'param_comparison.csv')
        
        success = self.exporter.export_parameter_comparison(
            self.sample_results, filepath, ExportFormat.CSV
        )
        
        self.assertTrue(success)
        self.assertTrue(os.path.exists(filepath))
        
        # Check file contents
        df = pd.read_csv(filepath)
        self.assertEqual(len(df), 3)
        self.assertIn('Model_Name', df.columns)
        self.assertIn('Param_param1', df.columns)
        self.assertIn('Param_param2', df.columns)
    
    def test_export_parameter_comparison_excel(self):
        """Test parameter comparison export as Excel."""
        filepath = os.path.join(self.temp_dir, 'param_comparison.xlsx')
        
        success = self.exporter.export_parameter_comparison(
            self.sample_results, filepath, ExportFormat.EXCEL
        )
        
        self.assertTrue(success)
        self.assertTrue(os.path.exists(filepath))
        
        # Check file contents
        df = pd.read_excel(filepath)
        self.assertEqual(len(df), 3)
        self.assertIn('Model_Name', df.columns)
    
    def test_export_parameter_comparison_json(self):
        """Test parameter comparison export as JSON."""
        filepath = os.path.join(self.temp_dir, 'param_comparison.json')
        
        success = self.exporter.export_parameter_comparison(
            self.sample_results, filepath, ExportFormat.JSON
        )
        
        self.assertTrue(success)
        self.assertTrue(os.path.exists(filepath))
        
        # Check file contents
        with open(filepath, 'r') as f:
            data = json.load(f)
            self.assertIn('Result_Index', data)
            self.assertIn('Model_Name', data)
    
    def test_export_comparison_with_specific_variables(self):
        """Test comparison export with specific variables."""
        filepath = os.path.join(self.temp_dir, 'specific_comparison.csv')
        
        success = self.exporter.export_comparison_table(
            self.sample_results, filepath, 
            comparison_variables=['population'], 
            format_type=ExportFormat.CSV
        )
        
        self.assertTrue(success)
        self.assertTrue(os.path.exists(filepath))
        
        # Check that only specified variables are included
        with open(filepath, 'r') as f:
            content = f.read()
            self.assertIn('Final_population', content)
            self.assertNotIn('Final_growth_rate', content)
    
    def test_export_comparison_empty_results(self):
        """Test comparison export with empty results list."""
        filepath = os.path.join(self.temp_dir, 'empty_comparison.csv')
        
        success = self.exporter.export_comparison_table(
            [], filepath, format_type=ExportFormat.CSV
        )
        
        # Should handle empty results gracefully
        self.assertFalse(success)
    
    def test_build_comparison_data(self):
        """Test building comparison data structure."""
        comparison_data = self.exporter._build_comparison_data(self.sample_results)
        
        self.assertIn('metadata', comparison_data)
        self.assertIn('results', comparison_data)
        self.assertEqual(len(comparison_data['results']), 3)
        
        # Check first result structure
        first_result = comparison_data['results'][0]
        self.assertIn('model_name', first_result)
        self.assertIn('parameters', first_result)
        self.assertIn('final_values', first_result)
        self.assertIn('statistics', first_result)


class TestExportIntegration(unittest.TestCase):
    """Integration tests for export functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.data_exporter = DataExporter()
        self.comparison_exporter = ComparisonExporter()
        
        # Create a comprehensive simulation result
        self.result = SimulationResult(
            model_name="Logistic Growth Model",
            parameters={
                'initial_population': 10,
                'growth_rate': 0.5,
                'carrying_capacity': 1000
            },
            timestamp=datetime(2023, 6, 15, 14, 30, 0),
            execution_time=2.5,
            data={
                'time': np.linspace(0, 20, 200),
                'population': 1000 / (1 + 99 * np.exp(-0.5 * np.linspace(0, 20, 200))),
                'growth_rate': 0.5 * (1 - (1000 / (1 + 99 * np.exp(-0.5 * np.linspace(0, 20, 200)))) / 1000)
            },
            metadata={'model_type': 'logistic'},
            success=True
        )
    
    def tearDown(self):
        """Clean up after tests."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_complete_export_workflow(self):
        """Test complete export workflow with all formats."""
        formats = [ExportFormat.CSV, ExportFormat.JSON, ExportFormat.EXCEL]
        
        for fmt in formats:
            extension = fmt if fmt != ExportFormat.EXCEL else 'xlsx'
            filepath = os.path.join(self.temp_dir, f'complete_test.{extension}')
            
            success = self.data_exporter.export_simulation_data(
                self.result, filepath, fmt, include_metadata=True
            )
            
            self.assertTrue(success, f"Export failed for format {fmt}")
            self.assertTrue(os.path.exists(filepath), f"File not created for format {fmt}")
    
    def test_data_integrity_csv(self):
        """Test data integrity in CSV export."""
        filepath = os.path.join(self.temp_dir, 'integrity_test.csv')
        
        success = self.data_exporter.export_simulation_data(
            self.result, filepath, ExportFormat.CSV, include_metadata=False
        )
        
        self.assertTrue(success)
        
        # Read back and verify data
        df = pd.read_csv(filepath)
        
        # Check data shape and columns
        self.assertEqual(len(df), 200)  # 200 time points
        self.assertIn('time', df.columns)
        self.assertIn('population', df.columns)
        self.assertIn('growth_rate', df.columns)
        
        # Check data values (first and last points)
        np.testing.assert_almost_equal(df['time'].iloc[0], 0.0, decimal=5)
        np.testing.assert_almost_equal(df['time'].iloc[-1], 20.0, decimal=5)
        
        # Population should start low and approach carrying capacity
        self.assertLess(df['population'].iloc[0], 50)  # Starts low
        self.assertGreater(df['population'].iloc[-1], 900)  # Approaches 1000
    
    def test_chart_and_data_export_consistency(self):
        """Test that chart and data exports are consistent."""
        # Export data
        data_filepath = os.path.join(self.temp_dir, 'consistency_data.csv')
        data_success = self.data_exporter.export_simulation_data(
            self.result, data_filepath, ExportFormat.CSV, include_metadata=False
        )
        
        # Create and export chart
        from gui.chart_factory import ChartFactory, ChartType
        fig = ChartFactory.create_chart(self.result, ChartType.LINE)
        chart_filepath = os.path.join(self.temp_dir, 'consistency_chart.png')
        chart_success = self.data_exporter.export_chart(fig, chart_filepath, ExportFormat.PNG)
        
        self.assertTrue(data_success)
        self.assertTrue(chart_success)
        
        # Verify both files exist
        self.assertTrue(os.path.exists(data_filepath))
        self.assertTrue(os.path.exists(chart_filepath))
        
        # Verify data consistency
        df = pd.read_csv(data_filepath)
        ax = fig.get_axes()[0]
        lines = ax.get_lines()
        
        # Should have lines for population and growth_rate (excluding time)
        self.assertGreaterEqual(len(lines), 1)
        
        # Check that plotted data matches exported data
        for line in lines:
            label = line.get_label()
            if 'Population' in label:
                plotted_y = line.get_ydata()
                np.testing.assert_array_almost_equal(plotted_y, df['population'].values)


if __name__ == '__main__':
    unittest.main()