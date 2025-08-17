"""
Simulation result processing and storage functionality.
"""
import json
import os
import pickle
import hashlib
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, List, Optional, Union, Tuple
from dataclasses import dataclass, asdict
import numpy as np
import pandas as pd

from models.base import SimulationResult


@dataclass
class ResultMetadata:
    """Metadata for simulation results."""
    result_id: str
    model_name: str
    parameters_hash: str
    timestamp: datetime
    execution_time: float
    data_size: int
    tags: List[str]
    description: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        data = asdict(self)
        data['timestamp'] = self.timestamp.isoformat()
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ResultMetadata':
        """Create from dictionary (deserialization)."""
        data = data.copy()
        data['timestamp'] = datetime.fromisoformat(data['timestamp'])
        return cls(**data)


@dataclass
class ProcessedResult:
    """Processed simulation result with additional computed metrics."""
    original_result: SimulationResult
    metadata: ResultMetadata
    processed_data: Dict[str, Any]
    statistics: Dict[str, Any]
    derived_metrics: Dict[str, Any]
    
    def get_summary(self) -> Dict[str, Any]:
        """Get a summary of the processed result."""
        return {
            'result_id': self.metadata.result_id,
            'model_name': self.metadata.model_name,
            'timestamp': self.metadata.timestamp.isoformat(),
            'execution_time': self.metadata.execution_time,
            'success': self.original_result.success,
            'data_points': sum(len(arr) for arr in self.original_result.data.values()),
            'variables': list(self.original_result.data.keys()),
            'statistics_summary': {
                key: {
                    'mean': stats.get('mean', 0),
                    'std': stats.get('std', 0),
                    'range': [stats.get('min', 0), stats.get('max', 0)]
                }
                for key, stats in self.statistics.items()
            }
        }


class ResultProcessor:
    """
    Processes simulation results and computes additional metrics and statistics.
    """
    
    def __init__(self):
        """Initialize the result processor."""
        pass
    
    def process_result(self, result: SimulationResult, 
                      tags: Optional[List[str]] = None,
                      description: Optional[str] = None) -> ProcessedResult:
        """
        Process a simulation result and compute additional metrics.
        
        Args:
            result: The simulation result to process
            tags: Optional tags for categorizing the result
            description: Optional description for the result
            
        Returns:
            ProcessedResult with computed metrics and statistics
        """
        # Generate unique result ID
        result_id = self._generate_result_id(result)
        
        # Create metadata
        metadata = ResultMetadata(
            result_id=result_id,
            model_name=result.model_name,
            parameters_hash=self._hash_parameters(result.parameters),
            timestamp=result.timestamp,
            execution_time=result.execution_time,
            data_size=sum(len(arr) for arr in result.data.values()),
            tags=tags or [],
            description=description
        )
        
        # Process data
        processed_data = self._process_data(result.data)
        
        # Compute statistics
        statistics = self._compute_statistics(result.data)
        
        # Compute derived metrics
        derived_metrics = self._compute_derived_metrics(result)
        
        return ProcessedResult(
            original_result=result,
            metadata=metadata,
            processed_data=processed_data,
            statistics=statistics,
            derived_metrics=derived_metrics
        )
    
    def format_for_export(self, processed_result: ProcessedResult, 
                         format_type: str = 'csv') -> Union[str, bytes, Dict[str, Any]]:
        """
        Format processed result for export.
        
        Args:
            processed_result: The processed result to format
            format_type: Export format ('csv', 'json', 'excel')
            
        Returns:
            Formatted data as string, bytes, or dictionary
        """
        if format_type.lower() == 'csv':
            return self._format_as_csv(processed_result)
        elif format_type.lower() == 'json':
            return self._format_as_json(processed_result)
        elif format_type.lower() == 'excel':
            return self._format_as_excel(processed_result)
        else:
            raise ValueError(f"Unsupported format type: {format_type}")
    
    def compare_results(self, results: List[ProcessedResult]) -> Dict[str, Any]:
        """
        Compare multiple processed results.
        
        Args:
            results: List of processed results to compare
            
        Returns:
            Comparison analysis dictionary
        """
        if len(results) < 2:
            raise ValueError("At least 2 results are required for comparison")
        
        comparison = {
            'result_count': len(results),
            'models': list(set(r.metadata.model_name for r in results)),
            'time_range': {
                'earliest': min(r.metadata.timestamp for r in results).isoformat(),
                'latest': max(r.metadata.timestamp for r in results).isoformat()
            },
            'parameter_differences': self._compare_parameters(results),
            'statistical_comparison': self._compare_statistics(results),
            'performance_comparison': self._compare_performance(results)
        }
        
        return comparison
    
    def _generate_result_id(self, result: SimulationResult) -> str:
        """Generate a unique ID for the result."""
        # Combine model name, timestamp, and parameter hash
        id_string = f"{result.model_name}_{result.timestamp.isoformat()}_{self._hash_parameters(result.parameters)}"
        return hashlib.md5(id_string.encode()).hexdigest()[:12]
    
    def _hash_parameters(self, parameters: Dict[str, Any]) -> str:
        """Create a hash of the parameters for comparison."""
        # Sort parameters for consistent hashing
        sorted_params = json.dumps(parameters, sort_keys=True, default=str)
        return hashlib.md5(sorted_params.encode()).hexdigest()[:8]
    
    def _process_data(self, data: Dict[str, np.ndarray]) -> Dict[str, Any]:
        """Process raw simulation data."""
        processed = {}
        
        for key, array in data.items():
            if len(array) == 0:
                processed[key] = {'processed': False, 'reason': 'empty_array'}
                continue
            
            processed[key] = {
                'processed': True,
                'length': len(array),
                'dtype': str(array.dtype),
                'shape': array.shape,
                'has_nan': bool(np.isnan(array).any()),
                'has_inf': bool(np.isinf(array).any()),
                'monotonic_increasing': bool(np.all(np.diff(array) >= 0)) if len(array) > 1 else True,
                'monotonic_decreasing': bool(np.all(np.diff(array) <= 0)) if len(array) > 1 else True
            }
        
        return processed
    
    def _compute_statistics(self, data: Dict[str, np.ndarray]) -> Dict[str, Any]:
        """Compute statistical metrics for the data."""
        statistics = {}
        
        for key, array in data.items():
            if len(array) == 0:
                statistics[key] = {'computed': False, 'reason': 'empty_array'}
                continue
            
            # Filter out NaN and infinite values for statistics
            clean_array = array[np.isfinite(array)]
            
            if len(clean_array) == 0:
                statistics[key] = {'computed': False, 'reason': 'no_finite_values'}
                continue
            
            stats = {
                'computed': True,
                'count': len(clean_array),
                'mean': float(np.mean(clean_array)),
                'std': float(np.std(clean_array)),
                'min': float(np.min(clean_array)),
                'max': float(np.max(clean_array)),
                'median': float(np.median(clean_array)),
                'q25': float(np.percentile(clean_array, 25)),
                'q75': float(np.percentile(clean_array, 75)),
                'skewness': self._compute_skewness(clean_array),
                'kurtosis': self._compute_kurtosis(clean_array)
            }
            
            # Add range and coefficient of variation
            stats['range'] = stats['max'] - stats['min']
            stats['cv'] = stats['std'] / stats['mean'] if stats['mean'] != 0 else float('inf')
            
            statistics[key] = stats
        
        return statistics
    
    def _compute_derived_metrics(self, result: SimulationResult) -> Dict[str, Any]:
        """Compute model-specific derived metrics."""
        metrics = {}
        
        # Common metrics for all models
        if 'time' in result.data:
            time_data = result.data['time']
            if len(time_data) > 1:
                metrics['time_step'] = float(np.mean(np.diff(time_data)))
                metrics['simulation_duration'] = float(time_data[-1] - time_data[0])
        
        # Model-specific metrics
        model_name = result.model_name.lower()
        
        if 'logistic' in model_name:
            metrics.update(self._compute_logistic_metrics(result))
        elif 'lotka' in model_name or 'predator' in model_name:
            metrics.update(self._compute_predator_prey_metrics(result))
        elif 'sir' in model_name or 'epidemic' in model_name:
            metrics.update(self._compute_epidemic_metrics(result))
        elif 'michaelis' in model_name or 'enzyme' in model_name:
            metrics.update(self._compute_enzyme_metrics(result))
        
        return metrics
    
    def _compute_logistic_metrics(self, result: SimulationResult) -> Dict[str, Any]:
        """Compute metrics specific to logistic growth models."""
        metrics = {}
        
        if 'population' in result.data and 'time' in result.data:
            population = result.data['population']
            time_data = result.data['time']
            
            if len(population) > 0:
                metrics['final_population'] = float(population[-1])
                metrics['max_population'] = float(np.max(population))
                metrics['population_range'] = float(np.max(population) - np.min(population))
                
                # Find inflection point (maximum growth rate)
                if 'growth_rate' in result.data:
                    growth_rate = result.data['growth_rate']
                    max_growth_idx = np.argmax(growth_rate)
                    metrics['inflection_time'] = float(time_data[max_growth_idx])
                    metrics['inflection_population'] = float(population[max_growth_idx])
                    metrics['max_growth_rate'] = float(growth_rate[max_growth_idx])
        
        return metrics
    
    def _compute_predator_prey_metrics(self, result: SimulationResult) -> Dict[str, Any]:
        """Compute metrics specific to predator-prey models."""
        metrics = {}
        
        if 'prey_population' in result.data and 'predator_population' in result.data:
            prey = result.data['prey_population']
            predator = result.data['predator_population']
            
            if len(prey) > 0 and len(predator) > 0:
                metrics['prey_amplitude'] = float(np.max(prey) - np.min(prey))
                metrics['predator_amplitude'] = float(np.max(predator) - np.min(predator))
                metrics['prey_predator_ratio_mean'] = float(np.mean(prey / (predator + 1e-10)))
                
                # Estimate oscillation period
                metrics['estimated_period'] = self._estimate_oscillation_period(prey)
        
        return metrics
    
    def _compute_epidemic_metrics(self, result: SimulationResult) -> Dict[str, Any]:
        """Compute metrics specific to epidemic models."""
        metrics = {}
        
        if 'infected' in result.data and 'recovered' in result.data:
            infected = result.data['infected']
            recovered = result.data['recovered']
            
            if len(infected) > 0:
                metrics['peak_infected'] = float(np.max(infected))
                peak_idx = np.argmax(infected)
                
                if 'time' in result.data:
                    time_data = result.data['time']
                    metrics['peak_time'] = float(time_data[peak_idx])
                
                if len(recovered) > 0:
                    metrics['final_attack_rate'] = float(recovered[-1])
                    metrics['total_infected_ever'] = float(recovered[-1])
        
        return metrics
    
    def _compute_enzyme_metrics(self, result: SimulationResult) -> Dict[str, Any]:
        """Compute metrics specific to enzyme kinetics models."""
        metrics = {}
        
        if 'substrate_concentration' in result.data and 'product_concentration' in result.data:
            substrate = result.data['substrate_concentration']
            product = result.data['product_concentration']
            
            if len(substrate) > 0 and len(product) > 0:
                metrics['substrate_depletion'] = float(substrate[0] - substrate[-1])
                metrics['product_formation'] = float(product[-1] - product[0])
                metrics['conversion_efficiency'] = float(product[-1] / (substrate[0] + 1e-10))
                
                if 'reaction_velocity' in result.data:
                    velocity = result.data['reaction_velocity']
                    metrics['initial_velocity'] = float(velocity[0])
                    metrics['max_velocity'] = float(np.max(velocity))
        
        return metrics
    
    def _compute_skewness(self, array: np.ndarray) -> float:
        """Compute skewness of the array."""
        if len(array) < 3:
            return 0.0
        
        mean = np.mean(array)
        std = np.std(array)
        
        if std == 0:
            return 0.0
        
        return float(np.mean(((array - mean) / std) ** 3))
    
    def _compute_kurtosis(self, array: np.ndarray) -> float:
        """Compute kurtosis of the array."""
        if len(array) < 4:
            return 0.0
        
        mean = np.mean(array)
        std = np.std(array)
        
        if std == 0:
            return 0.0
        
        return float(np.mean(((array - mean) / std) ** 4)) - 3.0
    
    def _estimate_oscillation_period(self, data: np.ndarray) -> Optional[float]:
        """Estimate the period of oscillating data."""
        if len(data) < 10:
            return None
        
        # Find peaks
        from scipy.signal import find_peaks
        peaks, _ = find_peaks(data, height=np.mean(data))
        
        if len(peaks) < 2:
            return None
        
        # Calculate average period between peaks
        periods = np.diff(peaks)
        return float(np.mean(periods)) if len(periods) > 0 else None
    
    def _compare_parameters(self, results: List[ProcessedResult]) -> Dict[str, Any]:
        """Compare parameters across results."""
        all_params = {}
        
        for result in results:
            for key, value in result.original_result.parameters.items():
                if key not in all_params:
                    all_params[key] = []
                all_params[key].append(value)
        
        comparison = {}
        for key, values in all_params.items():
            unique_values = list(set(values))
            comparison[key] = {
                'values': values,
                'unique_count': len(unique_values),
                'is_constant': len(unique_values) == 1,
                'range': [min(values), max(values)] if all(isinstance(v, (int, float)) for v in values) else None
            }
        
        return comparison
    
    def _compare_statistics(self, results: List[ProcessedResult]) -> Dict[str, Any]:
        """Compare statistics across results."""
        comparison = {}
        
        # Get all variable names
        all_variables = set()
        for result in results:
            all_variables.update(result.statistics.keys())
        
        for variable in all_variables:
            variable_stats = []
            for result in results:
                if variable in result.statistics and result.statistics[variable].get('computed', False):
                    variable_stats.append(result.statistics[variable])
            
            if variable_stats:
                comparison[variable] = {
                    'result_count': len(variable_stats),
                    'mean_comparison': {
                        'values': [s['mean'] for s in variable_stats],
                        'range': [min(s['mean'] for s in variable_stats), 
                                max(s['mean'] for s in variable_stats)],
                        'std': float(np.std([s['mean'] for s in variable_stats]))
                    },
                    'std_comparison': {
                        'values': [s['std'] for s in variable_stats],
                        'range': [min(s['std'] for s in variable_stats), 
                                max(s['std'] for s in variable_stats)]
                    }
                }
        
        return comparison
    
    def _compare_performance(self, results: List[ProcessedResult]) -> Dict[str, Any]:
        """Compare performance metrics across results."""
        execution_times = [r.metadata.execution_time for r in results]
        data_sizes = [r.metadata.data_size for r in results]
        
        return {
            'execution_time': {
                'values': execution_times,
                'mean': float(np.mean(execution_times)),
                'std': float(np.std(execution_times)),
                'min': float(np.min(execution_times)),
                'max': float(np.max(execution_times))
            },
            'data_size': {
                'values': data_sizes,
                'mean': float(np.mean(data_sizes)),
                'std': float(np.std(data_sizes)),
                'min': int(np.min(data_sizes)),
                'max': int(np.max(data_sizes))
            }
        }
    
    def _format_as_csv(self, processed_result: ProcessedResult) -> str:
        """Format result as CSV string."""
        # Create DataFrame from simulation data
        df = pd.DataFrame(processed_result.original_result.data)
        
        # Add metadata as comments
        csv_lines = [
            f"# Model: {processed_result.metadata.model_name}",
            f"# Timestamp: {processed_result.metadata.timestamp.isoformat()}",
            f"# Execution Time: {processed_result.metadata.execution_time:.4f}s",
            f"# Result ID: {processed_result.metadata.result_id}",
            ""
        ]
        
        # Add CSV data
        csv_lines.append(df.to_csv(index=False))
        
        return "\n".join(csv_lines)
    
    def _format_as_json(self, processed_result: ProcessedResult) -> str:
        """Format result as JSON string."""
        export_data = {
            'metadata': processed_result.metadata.to_dict(),
            'original_result': processed_result.original_result.to_dict(),
            'statistics': processed_result.statistics,
            'derived_metrics': processed_result.derived_metrics,
            'processed_data': processed_result.processed_data
        }
        
        return json.dumps(export_data, indent=2, default=str)
    
    def _format_as_excel(self, processed_result: ProcessedResult) -> bytes:
        """Format result as Excel bytes."""
        import io
        
        # Create Excel writer
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            # Data sheet
            df = pd.DataFrame(processed_result.original_result.data)
            df.to_excel(writer, sheet_name='Data', index=False)
            
            # Statistics sheet
            stats_df = pd.DataFrame(processed_result.statistics).T
            stats_df.to_excel(writer, sheet_name='Statistics')
            
            # Metadata sheet
            metadata_df = pd.DataFrame([processed_result.metadata.to_dict()])
            metadata_df.to_excel(writer, sheet_name='Metadata', index=False)
        
        return output.getvalue()


class ResultStorage:
    """
    Manages storage and retrieval of simulation results with caching capabilities.
    """
    
    def __init__(self, storage_dir: str = ".simulation_cache"):
        """
        Initialize result storage.
        
        Args:
            storage_dir: Directory for storing cached results
        """
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(exist_ok=True)
        
        # Create subdirectories
        (self.storage_dir / "results").mkdir(exist_ok=True)
        (self.storage_dir / "metadata").mkdir(exist_ok=True)
        (self.storage_dir / "exports").mkdir(exist_ok=True)
        
        self._index_file = self.storage_dir / "index.json"
        self._load_index()
    
    def store_result(self, processed_result: ProcessedResult) -> str:
        """
        Store a processed result.
        
        Args:
            processed_result: The processed result to store
            
        Returns:
            Storage key for the result
        """
        result_id = processed_result.metadata.result_id
        
        # Store the result data
        result_file = self.storage_dir / "results" / f"{result_id}.pkl"
        with open(result_file, 'wb') as f:
            pickle.dump(processed_result, f)
        
        # Store metadata separately for quick access
        metadata_file = self.storage_dir / "metadata" / f"{result_id}.json"
        with open(metadata_file, 'w') as f:
            json.dump(processed_result.metadata.to_dict(), f, indent=2)
        
        # Update index
        self._index[result_id] = {
            'metadata': processed_result.metadata.to_dict(),
            'stored_at': datetime.now().isoformat(),
            'file_size': result_file.stat().st_size
        }
        self._save_index()
        
        return result_id
    
    def retrieve_result(self, result_id: str) -> Optional[ProcessedResult]:
        """
        Retrieve a stored result.
        
        Args:
            result_id: ID of the result to retrieve
            
        Returns:
            ProcessedResult if found, None otherwise
        """
        result_file = self.storage_dir / "results" / f"{result_id}.pkl"
        
        if not result_file.exists():
            return None
        
        try:
            with open(result_file, 'rb') as f:
                return pickle.load(f)
        except Exception:
            return None
    
    def list_results(self, model_name: Optional[str] = None,
                    tags: Optional[List[str]] = None,
                    date_range: Optional[Tuple[datetime, datetime]] = None) -> List[ResultMetadata]:
        """
        List stored results with optional filtering.
        
        Args:
            model_name: Filter by model name
            tags: Filter by tags (results must have all specified tags)
            date_range: Filter by date range (start, end)
            
        Returns:
            List of result metadata
        """
        results = []
        
        for result_id, index_entry in self._index.items():
            metadata = ResultMetadata.from_dict(index_entry['metadata'])
            
            # Apply filters
            if model_name and metadata.model_name != model_name:
                continue
            
            if tags and not all(tag in metadata.tags for tag in tags):
                continue
            
            if date_range:
                start_date, end_date = date_range
                if not (start_date <= metadata.timestamp <= end_date):
                    continue
            
            results.append(metadata)
        
        # Sort by timestamp (newest first)
        results.sort(key=lambda x: x.timestamp, reverse=True)
        return results
    
    def delete_result(self, result_id: str) -> bool:
        """
        Delete a stored result.
        
        Args:
            result_id: ID of the result to delete
            
        Returns:
            True if deleted successfully, False if not found
        """
        if result_id not in self._index:
            return False
        
        # Delete files
        result_file = self.storage_dir / "results" / f"{result_id}.pkl"
        metadata_file = self.storage_dir / "metadata" / f"{result_id}.json"
        
        result_file.unlink(missing_ok=True)
        metadata_file.unlink(missing_ok=True)
        
        # Remove from index
        del self._index[result_id]
        self._save_index()
        
        return True
    
    def cleanup_old_results(self, max_age_days: int = 30, max_count: int = 1000) -> int:
        """
        Clean up old results based on age and count limits.
        
        Args:
            max_age_days: Maximum age in days
            max_count: Maximum number of results to keep
            
        Returns:
            Number of results deleted
        """
        cutoff_date = datetime.now() - timedelta(days=max_age_days)
        
        # Get all results sorted by timestamp
        all_results = [(result_id, ResultMetadata.from_dict(entry['metadata'])) 
                      for result_id, entry in self._index.items()]
        all_results.sort(key=lambda x: x[1].timestamp, reverse=True)
        
        deleted_count = 0
        
        # Delete results that are too old or exceed count limit
        for i, (result_id, metadata) in enumerate(all_results):
            should_delete = (
                metadata.timestamp < cutoff_date or  # Too old
                i >= max_count  # Exceeds count limit
            )
            
            if should_delete:
                if self.delete_result(result_id):
                    deleted_count += 1
        
        return deleted_count
    
    def get_storage_stats(self) -> Dict[str, Any]:
        """
        Get storage statistics.
        
        Returns:
            Dictionary with storage statistics
        """
        total_size = sum(
            (self.storage_dir / "results" / f"{result_id}.pkl").stat().st_size
            for result_id in self._index.keys()
            if (self.storage_dir / "results" / f"{result_id}.pkl").exists()
        )
        
        model_counts = {}
        for entry in self._index.values():
            model_name = entry['metadata']['model_name']
            model_counts[model_name] = model_counts.get(model_name, 0) + 1
        
        return {
            'total_results': len(self._index),
            'total_size_bytes': total_size,
            'total_size_mb': total_size / (1024 * 1024),
            'model_distribution': model_counts,
            'storage_directory': str(self.storage_dir)
        }
    
    def _load_index(self) -> None:
        """Load the result index."""
        if self._index_file.exists():
            try:
                with open(self._index_file, 'r') as f:
                    self._index = json.load(f)
            except Exception:
                self._index = {}
        else:
            self._index = {}
    
    def _save_index(self) -> None:
        """Save the result index."""
        with open(self._index_file, 'w') as f:
            json.dump(self._index, f, indent=2)


class ResultCache:
    """
    In-memory cache for frequently accessed results with LRU eviction.
    """
    
    def __init__(self, max_size: int = 100):
        """
        Initialize result cache.
        
        Args:
            max_size: Maximum number of results to cache
        """
        self.max_size = max_size
        self._cache: Dict[str, ProcessedResult] = {}
        self._access_order: List[str] = []
    
    def get(self, result_id: str) -> Optional[ProcessedResult]:
        """
        Get a result from cache.
        
        Args:
            result_id: ID of the result
            
        Returns:
            ProcessedResult if cached, None otherwise
        """
        if result_id in self._cache:
            # Move to end (most recently used)
            self._access_order.remove(result_id)
            self._access_order.append(result_id)
            return self._cache[result_id]
        
        return None
    
    def put(self, result_id: str, processed_result: ProcessedResult) -> None:
        """
        Put a result in cache.
        
        Args:
            result_id: ID of the result
            processed_result: The processed result to cache
        """
        if result_id in self._cache:
            # Update existing entry
            self._access_order.remove(result_id)
        elif len(self._cache) >= self.max_size:
            # Evict least recently used
            lru_id = self._access_order.pop(0)
            del self._cache[lru_id]
        
        self._cache[result_id] = processed_result
        self._access_order.append(result_id)
    
    def remove(self, result_id: str) -> bool:
        """
        Remove a result from cache.
        
        Args:
            result_id: ID of the result to remove
            
        Returns:
            True if removed, False if not found
        """
        if result_id in self._cache:
            del self._cache[result_id]
            self._access_order.remove(result_id)
            return True
        return False
    
    def clear(self) -> None:
        """Clear all cached results."""
        self._cache.clear()
        self._access_order.clear()
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        return {
            'size': len(self._cache),
            'max_size': self.max_size,
            'utilization': len(self._cache) / self.max_size,
            'cached_results': list(self._cache.keys())
        }