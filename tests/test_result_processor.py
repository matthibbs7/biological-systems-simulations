"""
Unit tests for simulation result processing and storage.
"""
import unittest
import tempfile
import shutil
import json
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch, MagicMock

from engine.result_processor import (
    ResultProcessor, ResultStorage, ResultCache, 
    ResultMetadata, ProcessedResult
)
from models.base import SimulationResult


class TestResultMetadata(unittest.TestCase):
    """Test ResultMetadata class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.metadata = ResultMetadata(
            result_id="test123",
            model_name="Test Model",
            parameters_hash="abc123",
            timestamp=datetime(2023, 1, 1, 12, 0, 0),
            execution_time=1.5,
            data_size=1000,
            tags=["test", "example"],
            description="Test result"
        )
    
    def test_to_dict(self):
        """Test conversion to dictionary."""
        data = self.metadata.to_dict()
        
        self.assertEqual(data['result_id'], "test123")
        self.assertEqual(data['model_name'], "Test Model")
        self.assertEqual(data['timestamp'], "2023-01-01T12:00:00")
        self.assertEqual(data['tags'], ["test", "example"])
    
    def test_from_dict(self):
        """Test creation from dictionary."""
        data = self.metadata.to_dict()
        restored = ResultMetadata.from_dict(data)
        
        self.assertEqual(restored.result_id, self.metadata.result_id)
        self.assertEqual(restored.model_name, self.metadata.model_name)
        self.assertEqual(restored.timestamp, self.metadata.timestamp)
        self.assertEqual(restored.tags, self.metadata.tags)


class TestResultProcessor(unittest.TestCase):
    """Test ResultProcessor class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.processor = ResultProcessor()
        
        # Create sample simulation result
        self.sample_result = SimulationResult(
            model_name="Logistic Growth",
            parameters={"initial_population": 10.0, "growth_rate": 0.1, "carrying_capacity": 1000.0},
            timestamp=datetime.now(),
            execution_time=0.5,
            data={
                "time": np.linspace(0, 50, 100),
                "population": np.logspace(1, 3, 100),  # Exponential-like growth
                "growth_rate": np.random.normal(0.1, 0.01, 100)
            },
            metadata={"test": True},
            success=True
        )
    
    def test_process_result_basic(self):
        """Test basic result processing."""
        processed = self.processor.process_result(self.sample_result)
        
        self.assertIsInstance(processed, ProcessedResult)
        self.assertEqual(processed.original_result, self.sample_result)
        self.assertIsInstance(processed.metadata, ResultMetadata)
        self.assertEqual(processed.metadata.model_name, "Logistic Growth")
        self.assertIn("time", processed.statistics)
        self.assertIn("population", processed.statistics)
    
    def test_process_result_with_tags(self):
        """Test result processing with tags and description."""
        tags = ["test", "logistic"]
        description = "Test logistic growth"
        
        processed = self.processor.process_result(
            self.sample_result, tags=tags, description=description
        )
        
        self.assertEqual(processed.metadata.tags, tags)
        self.assertEqual(processed.metadata.description, description)
    
    def test_statistics_computation(self):
        """Test statistical computation."""
        processed = self.processor.process_result(self.sample_result)
        
        # Check that statistics are computed for all data variables
        for key in self.sample_result.data.keys():
            self.assertIn(key, processed.statistics)
            stats = processed.statistics[key]
            
            if stats.get('computed', False):
                self.assertIn('mean', stats)
                self.assertIn('std', stats)
                self.assertIn('min', stats)
                self.assertIn('max', stats)
                self.assertIn('median', stats)
                self.assertIn('cv', stats)  # Coefficient of variation
    
    def test_derived_metrics_logistic(self):
        """Test derived metrics for logistic growth model."""
        processed = self.processor.process_result(self.sample_result)
        
        # Should have logistic-specific metrics
        self.assertIn('final_population', processed.derived_metrics)
        self.assertIn('max_population', processed.derived_metrics)
        self.assertIn('time_step', processed.derived_metrics)
        self.assertIn('simulation_duration', processed.derived_metrics)
    
    def test_derived_metrics_predator_prey(self):
        """Test derived metrics for predator-prey model."""
        # Create predator-prey result
        pp_result = SimulationResult(
            model_name="Lotka-Volterra Predator-Prey",
            parameters={"initial_prey": 40.0, "initial_predator": 9.0},
            timestamp=datetime.now(),
            execution_time=0.5,
            data={
                "time": np.linspace(0, 20, 200),
                "prey_population": 40 + 20 * np.sin(np.linspace(0, 4*np.pi, 200)),
                "predator_population": 9 + 5 * np.cos(np.linspace(0, 4*np.pi, 200))
            },
            metadata={},
            success=True
        )
        
        processed = self.processor.process_result(pp_result)
        
        # Should have predator-prey specific metrics
        self.assertIn('prey_amplitude', processed.derived_metrics)
        self.assertIn('predator_amplitude', processed.derived_metrics)
        self.assertIn('prey_predator_ratio_mean', processed.derived_metrics)
    
    def test_format_for_export_csv(self):
        """Test CSV export formatting."""
        processed = self.processor.process_result(self.sample_result)
        csv_data = self.processor.format_for_export(processed, 'csv')
        
        self.assertIsInstance(csv_data, str)
        self.assertIn("# Model: Logistic Growth", csv_data)
        self.assertIn("time,population,growth_rate", csv_data)
    
    def test_format_for_export_json(self):
        """Test JSON export formatting."""
        processed = self.processor.process_result(self.sample_result)
        json_data = self.processor.format_for_export(processed, 'json')
        
        self.assertIsInstance(json_data, str)
        
        # Should be valid JSON
        parsed = json.loads(json_data)
        self.assertIn('metadata', parsed)
        self.assertIn('original_result', parsed)
        self.assertIn('statistics', parsed)
    
    def test_format_for_export_invalid(self):
        """Test invalid export format."""
        processed = self.processor.process_result(self.sample_result)
        
        with self.assertRaises(ValueError):
            self.processor.format_for_export(processed, 'invalid_format')
    
    def test_compare_results(self):
        """Test result comparison."""
        # Create two similar results with different parameters
        result1 = self.sample_result
        
        result2 = SimulationResult(
            model_name="Logistic Growth",
            parameters={"initial_population": 20.0, "growth_rate": 0.2, "carrying_capacity": 1000.0},
            timestamp=datetime.now(),
            execution_time=0.6,
            data={
                "time": np.linspace(0, 50, 100),
                "population": np.logspace(1.3, 3, 100),
                "growth_rate": np.random.normal(0.2, 0.01, 100)
            },
            metadata={"test": True},
            success=True
        )
        
        processed1 = self.processor.process_result(result1)
        processed2 = self.processor.process_result(result2)
        
        comparison = self.processor.compare_results([processed1, processed2])
        
        self.assertEqual(comparison['result_count'], 2)
        self.assertIn('parameter_differences', comparison)
        self.assertIn('statistical_comparison', comparison)
        self.assertIn('performance_comparison', comparison)
        
        # Check parameter differences
        param_diff = comparison['parameter_differences']
        self.assertIn('initial_population', param_diff)
        self.assertFalse(param_diff['initial_population']['is_constant'])
        self.assertEqual(param_diff['initial_population']['unique_count'], 2)
    
    def test_compare_results_insufficient(self):
        """Test comparison with insufficient results."""
        processed = self.processor.process_result(self.sample_result)
        
        with self.assertRaises(ValueError):
            self.processor.compare_results([processed])
    
    def test_empty_data_handling(self):
        """Test handling of empty data arrays."""
        empty_result = SimulationResult(
            model_name="Empty Test",
            parameters={"param": 1.0},
            timestamp=datetime.now(),
            execution_time=0.1,
            data={"empty_array": np.array([])},
            metadata={},
            success=True
        )
        
        processed = self.processor.process_result(empty_result)
        
        # Should handle empty arrays gracefully
        self.assertIn('empty_array', processed.statistics)
        self.assertFalse(processed.statistics['empty_array']['computed'])
        self.assertEqual(processed.statistics['empty_array']['reason'], 'empty_array')
    
    def test_nan_inf_handling(self):
        """Test handling of NaN and infinite values."""
        problematic_result = SimulationResult(
            model_name="Problematic Test",
            parameters={"param": 1.0},
            timestamp=datetime.now(),
            execution_time=0.1,
            data={
                "with_nan": np.array([1.0, 2.0, np.nan, 4.0]),
                "with_inf": np.array([1.0, np.inf, 3.0, 4.0]),
                "all_nan": np.array([np.nan, np.nan, np.nan])
            },
            metadata={},
            success=True
        )
        
        processed = self.processor.process_result(problematic_result)
        
        # Should detect NaN and Inf
        self.assertTrue(processed.processed_data['with_nan']['has_nan'])
        self.assertTrue(processed.processed_data['with_inf']['has_inf'])
        
        # Should handle all-NaN arrays
        self.assertFalse(processed.statistics['all_nan']['computed'])
        self.assertEqual(processed.statistics['all_nan']['reason'], 'no_finite_values')


class TestResultStorage(unittest.TestCase):
    """Test ResultStorage class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.storage = ResultStorage(self.temp_dir)
        self.processor = ResultProcessor()
        
        # Create sample processed result
        sample_result = SimulationResult(
            model_name="Test Model",
            parameters={"param1": 1.0, "param2": 2.0},
            timestamp=datetime.now(),
            execution_time=0.5,
            data={"time": np.linspace(0, 10, 100), "value": np.random.random(100)},
            metadata={},
            success=True
        )
        
        self.processed_result = self.processor.process_result(
            sample_result, tags=["test"], description="Test result"
        )
    
    def tearDown(self):
        """Clean up test fixtures."""
        shutil.rmtree(self.temp_dir)
    
    def test_store_and_retrieve_result(self):
        """Test storing and retrieving results."""
        # Store result
        result_id = self.storage.store_result(self.processed_result)
        self.assertIsInstance(result_id, str)
        self.assertEqual(result_id, self.processed_result.metadata.result_id)
        
        # Retrieve result
        retrieved = self.storage.retrieve_result(result_id)
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.metadata.result_id, result_id)
        self.assertEqual(retrieved.metadata.model_name, "Test Model")
    
    def test_retrieve_nonexistent_result(self):
        """Test retrieving non-existent result."""
        result = self.storage.retrieve_result("nonexistent")
        self.assertIsNone(result)
    
    def test_list_results(self):
        """Test listing stored results."""
        # Store multiple results
        result_ids = []
        for i in range(3):
            sample_result = SimulationResult(
                model_name=f"Model {i}",
                parameters={"param": float(i)},
                timestamp=datetime.now() + timedelta(minutes=i),
                execution_time=0.1,
                data={"value": np.array([i])},
                metadata={},
                success=True
            )
            processed = self.processor.process_result(sample_result, tags=[f"tag{i}"])
            result_id = self.storage.store_result(processed)
            result_ids.append(result_id)
        
        # List all results
        all_results = self.storage.list_results()
        self.assertEqual(len(all_results), 3)
        
        # List by model name
        model_results = self.storage.list_results(model_name="Model 1")
        self.assertEqual(len(model_results), 1)
        self.assertEqual(model_results[0].model_name, "Model 1")
        
        # List by tags
        tag_results = self.storage.list_results(tags=["tag2"])
        self.assertEqual(len(tag_results), 1)
        self.assertIn("tag2", tag_results[0].tags)
    
    def test_list_results_date_range(self):
        """Test listing results with date range filter."""
        now = datetime.now()
        
        # Store results with different timestamps
        old_result = SimulationResult(
            model_name="Old Model",
            parameters={},
            timestamp=now - timedelta(days=10),
            execution_time=0.1,
            data={"value": np.array([1])},
            metadata={},
            success=True
        )
        
        new_result = SimulationResult(
            model_name="New Model",
            parameters={},
            timestamp=now,
            execution_time=0.1,
            data={"value": np.array([2])},
            metadata={},
            success=True
        )
        
        old_processed = self.processor.process_result(old_result)
        new_processed = self.processor.process_result(new_result)
        
        self.storage.store_result(old_processed)
        self.storage.store_result(new_processed)
        
        # Filter by date range
        recent_results = self.storage.list_results(
            date_range=(now - timedelta(days=1), now + timedelta(days=1))
        )
        
        self.assertEqual(len(recent_results), 1)
        self.assertEqual(recent_results[0].model_name, "New Model")
    
    def test_delete_result(self):
        """Test deleting results."""
        # Store result
        result_id = self.storage.store_result(self.processed_result)
        
        # Verify it exists
        self.assertIsNotNone(self.storage.retrieve_result(result_id))
        
        # Delete it
        success = self.storage.delete_result(result_id)
        self.assertTrue(success)
        
        # Verify it's gone
        self.assertIsNone(self.storage.retrieve_result(result_id))
        
        # Try to delete again
        success = self.storage.delete_result(result_id)
        self.assertFalse(success)
    
    def test_cleanup_old_results(self):
        """Test cleanup of old results."""
        now = datetime.now()
        
        # Store old and new results
        for i in range(5):
            sample_result = SimulationResult(
                model_name=f"Model {i}",
                parameters={},
                timestamp=now - timedelta(days=i*10),  # 0, 10, 20, 30, 40 days ago
                execution_time=0.1,
                data={"value": np.array([i])},
                metadata={},
                success=True
            )
            processed = self.processor.process_result(sample_result)
            self.storage.store_result(processed)
        
        # Cleanup results older than 25 days
        deleted_count = self.storage.cleanup_old_results(max_age_days=25, max_count=100)
        self.assertEqual(deleted_count, 2)  # Should delete 30 and 40 day old results
        
        # Verify remaining results
        remaining = self.storage.list_results()
        self.assertEqual(len(remaining), 3)
    
    def test_cleanup_by_count(self):
        """Test cleanup by count limit."""
        # Store many results
        for i in range(10):
            sample_result = SimulationResult(
                model_name=f"Model {i}",
                parameters={},
                timestamp=datetime.now() + timedelta(minutes=i),
                execution_time=0.1,
                data={"value": np.array([i])},
                metadata={},
                success=True
            )
            processed = self.processor.process_result(sample_result)
            self.storage.store_result(processed)
        
        # Cleanup to keep only 5 results
        deleted_count = self.storage.cleanup_old_results(max_age_days=365, max_count=5)
        self.assertEqual(deleted_count, 5)
        
        # Verify remaining results
        remaining = self.storage.list_results()
        self.assertEqual(len(remaining), 5)
    
    def test_storage_stats(self):
        """Test storage statistics."""
        # Store some results
        for i in range(3):
            sample_result = SimulationResult(
                model_name=f"Model {i % 2}",  # Two different models
                parameters={},
                timestamp=datetime.now(),
                execution_time=0.1,
                data={"value": np.random.random(100)},
                metadata={},
                success=True
            )
            processed = self.processor.process_result(sample_result)
            self.storage.store_result(processed)
        
        stats = self.storage.get_storage_stats()
        
        self.assertEqual(stats['total_results'], 3)
        self.assertGreater(stats['total_size_bytes'], 0)
        self.assertIn('Model 0', stats['model_distribution'])
        self.assertIn('Model 1', stats['model_distribution'])
        self.assertEqual(stats['model_distribution']['Model 0'], 2)
        self.assertEqual(stats['model_distribution']['Model 1'], 1)


class TestResultCache(unittest.TestCase):
    """Test ResultCache class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.cache = ResultCache(max_size=3)
        self.processor = ResultProcessor()
        
        # Create sample processed results
        self.results = []
        for i in range(5):
            sample_result = SimulationResult(
                model_name=f"Model {i}",
                parameters={"param": float(i)},
                timestamp=datetime.now(),
                execution_time=0.1,
                data={"value": np.array([i])},
                metadata={},
                success=True
            )
            processed = self.processor.process_result(sample_result)
            self.results.append(processed)
    
    def test_cache_put_get(self):
        """Test putting and getting from cache."""
        result = self.results[0]
        result_id = result.metadata.result_id
        
        # Put in cache
        self.cache.put(result_id, result)
        
        # Get from cache
        cached_result = self.cache.get(result_id)
        self.assertIsNotNone(cached_result)
        self.assertEqual(cached_result.metadata.result_id, result_id)
    
    def test_cache_miss(self):
        """Test cache miss."""
        result = self.cache.get("nonexistent")
        self.assertIsNone(result)
    
    def test_cache_lru_eviction(self):
        """Test LRU eviction."""
        # Fill cache to capacity
        for i in range(3):
            result = self.results[i]
            self.cache.put(result.metadata.result_id, result)
        
        # Verify all are cached
        for i in range(3):
            self.assertIsNotNone(self.cache.get(self.results[i].metadata.result_id))
        
        # Add one more (should evict first)
        result = self.results[3]
        self.cache.put(result.metadata.result_id, result)
        
        # First should be evicted
        self.assertIsNone(self.cache.get(self.results[0].metadata.result_id))
        
        # Others should still be there
        for i in range(1, 4):
            self.assertIsNotNone(self.cache.get(self.results[i].metadata.result_id))
    
    def test_cache_update_existing(self):
        """Test updating existing cache entry."""
        result = self.results[0]
        result_id = result.metadata.result_id
        
        # Put in cache
        self.cache.put(result_id, result)
        
        # Update with new result
        new_result = self.results[1]
        self.cache.put(result_id, new_result)  # Same ID, different result
        
        # Should get the updated result
        cached_result = self.cache.get(result_id)
        self.assertEqual(cached_result.metadata.model_name, "Model 1")
    
    def test_cache_remove(self):
        """Test removing from cache."""
        result = self.results[0]
        result_id = result.metadata.result_id
        
        # Put in cache
        self.cache.put(result_id, result)
        self.assertIsNotNone(self.cache.get(result_id))
        
        # Remove from cache
        success = self.cache.remove(result_id)
        self.assertTrue(success)
        self.assertIsNone(self.cache.get(result_id))
        
        # Try to remove again
        success = self.cache.remove(result_id)
        self.assertFalse(success)
    
    def test_cache_clear(self):
        """Test clearing cache."""
        # Fill cache
        for i in range(3):
            result = self.results[i]
            self.cache.put(result.metadata.result_id, result)
        
        # Clear cache
        self.cache.clear()
        
        # All should be gone
        for i in range(3):
            self.assertIsNone(self.cache.get(self.results[i].metadata.result_id))
    
    def test_cache_stats(self):
        """Test cache statistics."""
        # Add some results
        for i in range(2):
            result = self.results[i]
            self.cache.put(result.metadata.result_id, result)
        
        stats = self.cache.get_stats()
        
        self.assertEqual(stats['size'], 2)
        self.assertEqual(stats['max_size'], 3)
        self.assertAlmostEqual(stats['utilization'], 2/3)
        self.assertEqual(len(stats['cached_results']), 2)


class TestResultProcessorIntegration(unittest.TestCase):
    """Integration tests for result processing components."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.processor = ResultProcessor()
        self.storage = ResultStorage(self.temp_dir)
        self.cache = ResultCache(max_size=5)
    
    def tearDown(self):
        """Clean up test fixtures."""
        shutil.rmtree(self.temp_dir)
    
    def test_full_workflow(self):
        """Test complete workflow from processing to storage to caching."""
        # Create simulation result
        sample_result = SimulationResult(
            model_name="Integration Test",
            parameters={"param1": 1.0, "param2": 2.0},
            timestamp=datetime.now(),
            execution_time=0.5,
            data={
                "time": np.linspace(0, 10, 100),
                "value": np.sin(np.linspace(0, 2*np.pi, 100))
            },
            metadata={"integration": True},
            success=True
        )
        
        # Process result
        processed = self.processor.process_result(
            sample_result, tags=["integration", "test"], description="Integration test"
        )
        
        # Store result
        result_id = self.storage.store_result(processed)
        
        # Cache result
        self.cache.put(result_id, processed)
        
        # Retrieve from cache
        cached_result = self.cache.get(result_id)
        self.assertIsNotNone(cached_result)
        self.assertEqual(cached_result.metadata.result_id, result_id)
        
        # Retrieve from storage
        stored_result = self.storage.retrieve_result(result_id)
        self.assertIsNotNone(stored_result)
        self.assertEqual(stored_result.metadata.result_id, result_id)
        
        # Export result
        csv_export = self.processor.format_for_export(processed, 'csv')
        self.assertIn("Integration Test", csv_export)
        
        json_export = self.processor.format_for_export(processed, 'json')
        parsed_json = json.loads(json_export)
        self.assertEqual(parsed_json['metadata']['model_name'], "Integration Test")
    
    @patch('scipy.signal.find_peaks')
    def test_oscillation_detection_mock(self, mock_find_peaks):
        """Test oscillation detection with mocked scipy."""
        # Mock find_peaks to return some peaks
        mock_find_peaks.return_value = (np.array([10, 30, 50]), {})
        
        # Create oscillating data
        oscillating_result = SimulationResult(
            model_name="Lotka-Volterra Predator-Prey",
            parameters={},
            timestamp=datetime.now(),
            execution_time=0.5,
            data={
                "time": np.linspace(0, 20, 100),
                "prey_population": np.sin(np.linspace(0, 4*np.pi, 100)),
                "predator_population": np.cos(np.linspace(0, 4*np.pi, 100))
            },
            metadata={},
            success=True
        )
        
        processed = self.processor.process_result(oscillating_result)
        
        # Should have estimated period
        self.assertIn('estimated_period', processed.derived_metrics)
        self.assertIsNotNone(processed.derived_metrics['estimated_period'])


if __name__ == '__main__':
    unittest.main()