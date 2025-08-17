"""
Data export functionality for simulation results and charts.
"""
import os
import csv
import json
from pathlib import Path
from typing import Dict, List, Any, Optional, Union, Tuple
from datetime import datetime
import numpy as np
import pandas as pd
from matplotlib.figure import Figure
import matplotlib.pyplot as plt

from models.base import SimulationResult


class ExportFormat:
    """Enumeration of supported export formats."""
    CSV = "csv"
    JSON = "json"
    EXCEL = "excel"
    PNG = "png"
    SVG = "svg"
    PDF = "pdf"


class DataExporter:
    """
    Handles exporting simulation data and charts in various formats.
    """
    
    def __init__(self):
        """Initialize the data exporter."""
        self.supported_data_formats = [ExportFormat.CSV, ExportFormat.JSON, ExportFormat.EXCEL]
        self.supported_image_formats = [ExportFormat.PNG, ExportFormat.SVG, ExportFormat.PDF]
    
    def export_simulation_data(self, 
                              result: SimulationResult, 
                              filepath: str,
                              format_type: str = ExportFormat.CSV,
                              include_metadata: bool = True) -> bool:
        """
        Export simulation data to file.
        
        Args:
            result: SimulationResult to export
            filepath: Output file path
            format_type: Export format (csv, json, excel)
            include_metadata: Whether to include metadata in export
            
        Returns:
            True if export successful, False otherwise
        """
        try:
            if format_type == ExportFormat.CSV:
                return self._export_csv(result, filepath, include_metadata)
            elif format_type == ExportFormat.JSON:
                return self._export_json(result, filepath, include_metadata)
            elif format_type == ExportFormat.EXCEL:
                return self._export_excel(result, filepath, include_metadata)
            else:
                raise ValueError(f"Unsupported data format: {format_type}")
        
        except Exception as e:
            print(f"Export error: {str(e)}")
            return False
    
    def export_chart(self, 
                    figure: Figure, 
                    filepath: str,
                    format_type: str = ExportFormat.PNG,
                    dpi: int = 300,
                    **kwargs) -> bool:
        """
        Export chart/figure to image file.
        
        Args:
            figure: Matplotlib Figure to export
            filepath: Output file path
            format_type: Image format (png, svg, pdf)
            dpi: Resolution for raster formats
            **kwargs: Additional arguments for savefig
            
        Returns:
            True if export successful, False otherwise
        """
        try:
            if format_type not in self.supported_image_formats:
                raise ValueError(f"Unsupported image format: {format_type}")
            
            # Set default savefig parameters
            save_params = {
                'dpi': dpi,
                'bbox_inches': 'tight',
                'facecolor': 'white',
                'edgecolor': 'none'
            }
            save_params.update(kwargs)
            
            figure.savefig(filepath, format=format_type, **save_params)
            return True
        
        except Exception as e:
            print(f"Chart export error: {str(e)}")
            return False
    
    def batch_export_data(self, 
                         results: List[SimulationResult],
                         output_dir: str,
                         format_type: str = ExportFormat.CSV,
                         filename_template: str = "{model_name}_{timestamp}") -> List[str]:
        """
        Export multiple simulation results to separate files.
        
        Args:
            results: List of SimulationResult objects
            output_dir: Output directory
            format_type: Export format
            filename_template: Template for filenames (supports {model_name}, {timestamp}, {index})
            
        Returns:
            List of successfully exported file paths
        """
        exported_files = []
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        for i, result in enumerate(results):
            try:
                # Generate filename
                timestamp_str = result.timestamp.strftime("%Y%m%d_%H%M%S")
                filename = filename_template.format(
                    model_name=result.model_name.replace(' ', '_'),
                    timestamp=timestamp_str,
                    index=i
                )
                
                # Add extension
                extension = f".{format_type}"
                if format_type == ExportFormat.EXCEL:
                    extension = ".xlsx"
                
                filepath = output_path / f"{filename}{extension}"
                
                # Export the data
                if self.export_simulation_data(result, str(filepath), format_type):
                    exported_files.append(str(filepath))
            
            except Exception as e:
                print(f"Error exporting result {i}: {str(e)}")
                continue
        
        return exported_files
    
    def batch_export_charts(self, 
                           figures: List[Tuple[Figure, str]],
                           output_dir: str,
                           format_type: str = ExportFormat.PNG,
                           dpi: int = 300) -> List[str]:
        """
        Export multiple charts to image files.
        
        Args:
            figures: List of (Figure, filename) tuples
            output_dir: Output directory
            format_type: Image format
            dpi: Resolution for raster formats
            
        Returns:
            List of successfully exported file paths
        """
        exported_files = []
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        for figure, filename in figures:
            try:
                # Add extension if not present
                if not filename.endswith(f'.{format_type}'):
                    filename = f"{filename}.{format_type}"
                
                filepath = output_path / filename
                
                if self.export_chart(figure, str(filepath), format_type, dpi):
                    exported_files.append(str(filepath))
            
            except Exception as e:
                print(f"Error exporting chart {filename}: {str(e)}")
                continue
        
        return exported_files
    
    def create_export_summary(self, 
                             results: List[SimulationResult],
                             output_dir: str) -> str:
        """
        Create a summary file for batch exports.
        
        Args:
            results: List of exported SimulationResult objects
            output_dir: Output directory
            
        Returns:
            Path to the summary file
        """
        summary_data = {
            'export_timestamp': datetime.now().isoformat(),
            'total_results': len(results),
            'results_summary': []
        }
        
        for i, result in enumerate(results):
            result_summary = {
                'index': i,
                'model_name': result.model_name,
                'timestamp': result.timestamp.isoformat(),
                'execution_time': result.execution_time,
                'success': result.success,
                'parameters': result.parameters,
                'data_variables': list(result.data.keys()),
                'data_points': {var: len(data) for var, data in result.data.items()}
            }
            summary_data['results_summary'].append(result_summary)
        
        # Write summary file
        summary_path = Path(output_dir) / "export_summary.json"
        with open(summary_path, 'w') as f:
            json.dump(summary_data, f, indent=2)
        
        return str(summary_path)
    
    def _export_csv(self, result: SimulationResult, filepath: str, include_metadata: bool) -> bool:
        """Export simulation data as CSV."""
        with open(filepath, 'w', newline='') as csvfile:
            # Write metadata as comments if requested
            if include_metadata:
                csvfile.write(f"# Model: {result.model_name}\n")
                csvfile.write(f"# Timestamp: {result.timestamp.isoformat()}\n")
                csvfile.write(f"# Execution Time: {result.execution_time:.4f}s\n")
                csvfile.write(f"# Success: {result.success}\n")
                
                # Write parameters
                csvfile.write("# Parameters:\n")
                for key, value in result.parameters.items():
                    csvfile.write(f"#   {key}: {value}\n")
                
                csvfile.write("#\n")
            
            # Create DataFrame and write data
            df = pd.DataFrame(result.data)
            df.to_csv(csvfile, index=False)
        
        return True
    
    def _export_json(self, result: SimulationResult, filepath: str, include_metadata: bool) -> bool:
        """Export simulation data as JSON."""
        export_data = {
            'data': {key: array.tolist() for key, array in result.data.items()}
        }
        
        if include_metadata:
            export_data['metadata'] = {
                'model_name': result.model_name,
                'timestamp': result.timestamp.isoformat(),
                'execution_time': result.execution_time,
                'success': result.success,
                'parameters': result.parameters,
                'simulation_metadata': result.metadata
            }
        
        with open(filepath, 'w') as f:
            json.dump(export_data, f, indent=2)
        
        return True
    
    def _export_excel(self, result: SimulationResult, filepath: str, include_metadata: bool) -> bool:
        """Export simulation data as Excel file."""
        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            # Data sheet
            df = pd.DataFrame(result.data)
            df.to_excel(writer, sheet_name='Data', index=False)
            
            # Metadata sheet if requested
            if include_metadata:
                metadata_data = {
                    'Property': ['Model Name', 'Timestamp', 'Execution Time (s)', 'Success'],
                    'Value': [
                        result.model_name,
                        result.timestamp.isoformat(),
                        result.execution_time,
                        result.success
                    ]
                }
                
                # Add parameters
                for key, value in result.parameters.items():
                    metadata_data['Property'].append(f'Parameter: {key}')
                    metadata_data['Value'].append(str(value))
                
                metadata_df = pd.DataFrame(metadata_data)
                metadata_df.to_excel(writer, sheet_name='Metadata', index=False)
        
        return True
    
    def get_supported_formats(self) -> Dict[str, List[str]]:
        """
        Get supported export formats.
        
        Returns:
            Dictionary with 'data' and 'image' format lists
        """
        return {
            'data': self.supported_data_formats,
            'image': self.supported_image_formats
        }
    
    def validate_export_path(self, filepath: str, format_type: str) -> Tuple[bool, str]:
        """
        Validate export file path and format.
        
        Args:
            filepath: Proposed file path
            format_type: Export format
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        try:
            path = Path(filepath)
            
            # Check if directory exists or can be created
            if not path.parent.exists():
                try:
                    path.parent.mkdir(parents=True, exist_ok=True)
                except Exception as e:
                    return False, f"Cannot create directory: {str(e)}"
            
            # Check format support
            all_formats = self.supported_data_formats + self.supported_image_formats
            if format_type not in all_formats:
                return False, f"Unsupported format: {format_type}"
            
            # Check file extension matches format
            expected_ext = format_type
            if format_type == ExportFormat.EXCEL:
                expected_ext = "xlsx"
            
            if not filepath.lower().endswith(f'.{expected_ext}'):
                return False, f"File extension should be .{expected_ext} for {format_type} format"
            
            return True, ""
        
        except Exception as e:
            return False, f"Invalid file path: {str(e)}"


class ComparisonExporter:
    """
    Specialized exporter for comparison data between multiple simulation results.
    """
    
    def __init__(self):
        """Initialize the comparison exporter."""
        self.data_exporter = DataExporter()
    
    def export_comparison_table(self, 
                               results: List[SimulationResult],
                               filepath: str,
                               comparison_variables: Optional[List[str]] = None,
                               format_type: str = ExportFormat.CSV) -> bool:
        """
        Export a comparison table of multiple simulation results.
        
        Args:
            results: List of SimulationResult objects to compare
            filepath: Output file path
            comparison_variables: Variables to include in comparison (None for all)
            format_type: Export format
            
        Returns:
            True if export successful, False otherwise
        """
        try:
            # Build comparison data
            comparison_data = self._build_comparison_data(results, comparison_variables)
            
            if format_type == ExportFormat.CSV:
                return self._export_comparison_csv(comparison_data, filepath)
            elif format_type == ExportFormat.EXCEL:
                return self._export_comparison_excel(comparison_data, filepath)
            elif format_type == ExportFormat.JSON:
                return self._export_comparison_json(comparison_data, filepath)
            else:
                raise ValueError(f"Unsupported format for comparison: {format_type}")
        
        except Exception as e:
            print(f"Comparison export error: {str(e)}")
            return False
    
    def export_parameter_comparison(self, 
                                   results: List[SimulationResult],
                                   filepath: str,
                                   format_type: str = ExportFormat.CSV) -> bool:
        """
        Export parameter comparison between simulation results.
        
        Args:
            results: List of SimulationResult objects
            filepath: Output file path
            format_type: Export format
            
        Returns:
            True if export successful, False otherwise
        """
        try:
            # Collect all parameter names
            all_params = set()
            for result in results:
                all_params.update(result.parameters.keys())
            
            # Build parameter comparison table
            param_data = {
                'Result_Index': list(range(len(results))),
                'Model_Name': [r.model_name for r in results],
                'Timestamp': [r.timestamp.isoformat() for r in results],
                'Execution_Time': [r.execution_time for r in results]
            }
            
            # Add parameter columns
            for param in sorted(all_params):
                param_data[f'Param_{param}'] = [
                    result.parameters.get(param, 'N/A') for result in results
                ]
            
            # Export based on format
            if format_type == ExportFormat.CSV:
                df = pd.DataFrame(param_data)
                df.to_csv(filepath, index=False)
            elif format_type == ExportFormat.EXCEL:
                df = pd.DataFrame(param_data)
                df.to_excel(filepath, index=False)
            elif format_type == ExportFormat.JSON:
                with open(filepath, 'w') as f:
                    json.dump(param_data, f, indent=2)
            
            return True
        
        except Exception as e:
            print(f"Parameter comparison export error: {str(e)}")
            return False
    
    def _build_comparison_data(self, 
                              results: List[SimulationResult],
                              comparison_variables: Optional[List[str]] = None) -> Dict[str, Any]:
        """Build comparison data structure."""
        if not results:
            return {}
        
        # Determine variables to compare
        if comparison_variables is None:
            # Use variables common to all results
            common_vars = set(results[0].data.keys())
            for result in results[1:]:
                common_vars &= set(result.data.keys())
            comparison_variables = list(common_vars)
        
        comparison_data = {
            'metadata': {
                'comparison_timestamp': datetime.now().isoformat(),
                'num_results': len(results),
                'variables': comparison_variables
            },
            'results': []
        }
        
        for i, result in enumerate(results):
            result_data = {
                'index': i,
                'model_name': result.model_name,
                'timestamp': result.timestamp.isoformat(),
                'execution_time': result.execution_time,
                'success': result.success,
                'parameters': result.parameters,
                'final_values': {},
                'statistics': {}
            }
            
            # Calculate final values and basic statistics
            for var in comparison_variables:
                if var in result.data and len(result.data[var]) > 0:
                    data = result.data[var]
                    result_data['final_values'][var] = float(data[-1])
                    result_data['statistics'][var] = {
                        'mean': float(np.mean(data)),
                        'std': float(np.std(data)),
                        'min': float(np.min(data)),
                        'max': float(np.max(data))
                    }
            
            comparison_data['results'].append(result_data)
        
        return comparison_data
    
    def _export_comparison_csv(self, comparison_data: Dict[str, Any], filepath: str) -> bool:
        """Export comparison data as CSV."""
        with open(filepath, 'w', newline='') as csvfile:
            writer = csv.writer(csvfile)
            
            # Write header
            header = ['Index', 'Model_Name', 'Timestamp', 'Execution_Time', 'Success']
            
            # Add parameter columns
            if comparison_data['results']:
                param_names = list(comparison_data['results'][0]['parameters'].keys())
                header.extend([f'Param_{name}' for name in param_names])
                
                # Add final value columns
                final_value_vars = list(comparison_data['results'][0]['final_values'].keys())
                header.extend([f'Final_{var}' for var in final_value_vars])
                
                # Add statistics columns
                for var in final_value_vars:
                    header.extend([f'{var}_Mean', f'{var}_Std', f'{var}_Min', f'{var}_Max'])
            
            writer.writerow(header)
            
            # Write data rows
            for result in comparison_data['results']:
                row = [
                    result['index'],
                    result['model_name'],
                    result['timestamp'],
                    result['execution_time'],
                    result['success']
                ]
                
                # Add parameter values
                for param_name in param_names:
                    row.append(result['parameters'].get(param_name, 'N/A'))
                
                # Add final values
                for var in final_value_vars:
                    row.append(result['final_values'].get(var, 'N/A'))
                
                # Add statistics
                for var in final_value_vars:
                    stats = result['statistics'].get(var, {})
                    row.extend([
                        stats.get('mean', 'N/A'),
                        stats.get('std', 'N/A'),
                        stats.get('min', 'N/A'),
                        stats.get('max', 'N/A')
                    ])
                
                writer.writerow(row)
        
        return True
    
    def _export_comparison_excel(self, comparison_data: Dict[str, Any], filepath: str) -> bool:
        """Export comparison data as Excel."""
        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            # Summary sheet
            summary_data = []
            for result in comparison_data['results']:
                row = {
                    'Index': result['index'],
                    'Model_Name': result['model_name'],
                    'Timestamp': result['timestamp'],
                    'Execution_Time': result['execution_time'],
                    'Success': result['success']
                }
                
                # Add parameters
                for param, value in result['parameters'].items():
                    row[f'Param_{param}'] = value
                
                # Add final values
                for var, value in result['final_values'].items():
                    row[f'Final_{var}'] = value
                
                summary_data.append(row)
            
            summary_df = pd.DataFrame(summary_data)
            summary_df.to_excel(writer, sheet_name='Summary', index=False)
            
            # Statistics sheet
            stats_data = []
            for result in comparison_data['results']:
                for var, stats in result['statistics'].items():
                    stats_row = {
                        'Result_Index': result['index'],
                        'Model_Name': result['model_name'],
                        'Variable': var,
                        'Mean': stats['mean'],
                        'Std': stats['std'],
                        'Min': stats['min'],
                        'Max': stats['max']
                    }
                    stats_data.append(stats_row)
            
            if stats_data:
                stats_df = pd.DataFrame(stats_data)
                stats_df.to_excel(writer, sheet_name='Statistics', index=False)
        
        return True
    
    def _export_comparison_json(self, comparison_data: Dict[str, Any], filepath: str) -> bool:
        """Export comparison data as JSON."""
        with open(filepath, 'w') as f:
            json.dump(comparison_data, f, indent=2)
        return True