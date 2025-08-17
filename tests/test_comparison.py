"""
Unit tests for simulation result comparison system.
"""
import pytest
import numpy as np
from datetime import datetime, timedelta
from matplotlib.figure import Figure

from models.base import SimulationResult
from gui.comparison import ResultComparator, ComparisonResult
from gui.chart_factory import ChartType


class TestResultComparator:
    """Test ResultComparator class methods."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.comparator = ResultComparator()
        
        # Create test simulation results
        base_time = datetime.now()
        time_data = np.linspace(0, 10, 100)
        
        # Result 1: Logistic growth with specific parameters
        self.result1 = SimulationResult(
            model_name="LogisticGrowth",
            parameters={'growth_rate': 0.1, 'carrying_capacity': 1000, 'initial_population': 10},
            timestamp=base_time,
            execution_time=1.5,
            data={
                'time': time_data,
                'population': 10 * np.exp(0.1 * time_data) / (1 + (10/1000) * (np.exp(0.1 * time_data) - 1)),
                'growth_rate': 0.1 * (10 * np.exp(0.1 * time_data) / (1 + (10/1000) * (np.exp(0.1 * time_data) - 1))) * (1 - (10 * np.exp(0.1 * time_data) / (1 + (10/1000) * (np.exp(0.1 * time_data) - 1)))/1000)
            },
            metadata={'solver': 'ode45'},
            success=True
        )
        
        # Result 2: Same model, different parameters
        self.result2 = SimulationResult(
            model_name="LogisticGrowth",
            parameters={'growth_rate': 0.2, 'carrying_capacity': 1000, 'initial_population': 10},
            timestamp=base_time + timedelta(minutes=5),
            execution_time=1.8,
            data={
                'time': time_data,
                'population': 10 * np.exp(0.2 * time_data) / (1 + (10/1000) * (np.exp(0.2 * time_data) - 1)),
                'growth_rate': 0.2 * (10 * np.exp(0.2 * time_data) / (1 + (10/1000) * (np.exp(0.2 * time_data) - 1))) * (1 - (10 * np.exp(0.2 * time_data) / (1 + (10/1000) * (np.exp(0.2 * time_data) - 1)))/1000)
            },
            metadata={'solver': 'ode45'},
            success=True
        )
        
        # Result 3: Different model
        self.result3 = SimulationResult(
            model_name="ExponentialGrowth",
            parameters={'growth_rate': 0.15, 'initial_population': 10},
            timestamp=base_time + timedelta(minutes=10),
            execution_time=1.2,
            data={
                'time': time_data,
                'population': 10 * np.exp(0.15 * time_data),
                'growth_rate': np.full_like(time_data, 0.15)
            },
            metadata={'solver': 'analytical'},
            success=True
        )
        
        # Result 4: Failed simulation
        self.result4 = SimulationResult(
            model_name="LogisticGrowth",
            parameters={'growth_rate': -0.1, 'carrying_capacity': 1000, 'initial_population': 10},
            timestamp=base_time + timedelta(minutes=15),
            execution_time=0.1,
            data={},
            metadata={},
            success=False,
            error_message="Negative growth rate not supported"
        )
    
    def test_compare_results_basic(self):
        """Test basic result comparison functionality."""
        results = [self.result1, self.result2]
        comparison = self.comparator.compare_results(results)
        
        assert isinstance(comparison, ComparisonResult)
        assert len(comparison.results) == 2
        assert 'parameter_differences' in comparison.__dict__
        assert 'statistical_comparison' in comparison.__dict__
        assert 'performance_comparison' in comparison.__dict__
        assert 'similarity_metrics' in comparison.__dict__
        assert isinstance(comparison.timestamp, datetime)
    
    def test_compare_results_insufficient_data(self):
        """Test comparison with insufficient results."""
        with pytest.raises(ValueError, match="At least 2 results are required"):
            self.comparator.compare_results([self.result1])
        
        with pytest.raises(ValueError, match="At least 2 results are required"):
            self.comparator.compare_results([])
    
    def test_parameter_comparison(self):
        """Test parameter comparison functionality."""
        results = [self.result1, self.result2, self.result3]
        comparison = self.comparator.compare_results(results)
        
        param_diff = comparison.parameter_differences
        
        # Check growth_rate parameter (varies across results)
        assert 'growth_rate' in param_diff
        growth_rate_info = param_diff['growth_rate']
        assert not growth_rate_info['is_constant']
        assert growth_rate_info['unique_count'] == 3
        assert set(growth_rate_info['values']) == {0.1, 0.2, 0.15}
        assert 'range' in growth_rate_info
        assert growth_rate_info['range'] == [0.1, 0.2]
        
        # Check carrying_capacity parameter (constant for some results)
        if 'carrying_capacity' in param_diff:
            carrying_capacity_info = param_diff['carrying_capacity']
            # Should have unique values (1000 for result1&2, missing from result3)
            assert carrying_capacity_info['unique_count'] >= 1
    
    def test_statistical_comparison(self):
        """Test statistical comparison functionality."""
        results = [self.result1, self.result2]
        comparison = self.comparator.compare_results(results)
        
        stats_comp = comparison.statistical_comparison
        
        # Check that common variables are analyzed
        assert 'population' in stats_comp
        assert 'growth_rate' in stats_comp
        
        pop_stats = stats_comp['population']
        assert pop_stats['result_count'] == 2
        assert 'individual_stats' in pop_stats
        assert 'mean_comparison' in pop_stats
        assert 'std_comparison' in pop_stats
        
        # Check individual statistics
        individual_stats = pop_stats['individual_stats']
        assert len(individual_stats) == 2
        for stat in individual_stats:
            assert 'mean' in stat
            assert 'std' in stat
            assert 'min' in stat
            assert 'max' in stat
            assert 'median' in stat
            assert 'length' in stat
        
        # Check statistical tests
        if 'statistical_tests' in pop_stats:
            tests = pop_stats['statistical_tests']
            assert isinstance(tests, dict)
    
    def test_performance_comparison(self):
        """Test performance comparison functionality."""
        results = [self.result1, self.result2, self.result3, self.result4]
        comparison = self.comparator.compare_results(results)
        
        perf_comp = comparison.performance_comparison
        
        # Check execution time analysis
        assert 'execution_time' in perf_comp
        exec_time = perf_comp['execution_time']
        assert 'values' in exec_time
        assert 'mean' in exec_time
        assert 'std' in exec_time
        assert 'min' in exec_time
        assert 'max' in exec_time
        assert len(exec_time['values']) == 4
        
        # Check data size analysis
        assert 'data_size' in perf_comp
        data_size = perf_comp['data_size']
        assert 'values' in data_size
        assert 'mean' in data_size
        
        # Check success rate analysis
        assert 'success_rate' in perf_comp
        success_rate = perf_comp['success_rate']
        assert success_rate['total_runs'] == 4
        assert success_rate['successful_runs'] == 3
        assert success_rate['failed_runs'] == 1
        assert success_rate['success_percentage'] == 75.0
    
    def test_similarity_metrics(self):
        """Test similarity metrics calculation."""
        results = [self.result1, self.result2]
        comparison = self.comparator.compare_results(results)
        
        similarity = comparison.similarity_metrics
        
        # Check that similarity metrics are calculated
        assert 'average_similarity' in similarity
        assert 'min_similarity' in similarity
        assert 'max_similarity' in similarity
        assert 'parameter_similarity' in similarity
        
        # Similarity should be between 0 and 1
        assert 0 <= similarity['average_similarity'] <= 1
        assert 0 <= similarity['parameter_similarity'] <= 1
    
    def test_create_overlay_chart_line(self):
        """Test overlay line chart creation."""
        results = [self.result1, self.result2]
        fig = self.comparator.create_overlay_chart(results, ChartType.LINE)
        
        assert isinstance(fig, Figure)
        axes = fig.get_axes()
        assert len(axes) == 1
        
        ax = axes[0]
        lines = ax.get_lines()
        assert len(lines) == 2  # Two results
        
        # Check that legend is present
        legend = ax.get_legend()
        assert legend is not None
        assert len(legend.get_texts()) == 2
    
    def test_create_overlay_chart_scatter(self):
        """Test overlay scatter chart creation."""
        results = [self.result1, self.result2]
        fig = self.comparator.create_overlay_chart(results, ChartType.SCATTER)
        
        assert isinstance(fig, Figure)
        axes = fig.get_axes()
        assert len(axes) == 1
        
        ax = axes[0]
        collections = ax.collections
        assert len(collections) == 2  # Two scatter plots
    
    def test_create_overlay_chart_bar(self):
        """Test overlay bar chart creation."""
        results = [self.result1, self.result2]
        fig = self.comparator.create_overlay_chart(results, ChartType.BAR)
        
        assert isinstance(fig, Figure)
        axes = fig.get_axes()
        assert len(axes) == 1
        
        ax = axes[0]
        patches = ax.patches
        assert len(patches) > 0  # Should have bars
    
    def test_create_overlay_chart_no_results(self):
        """Test overlay chart with no results."""
        with pytest.raises(ValueError, match="No results provided for overlay"):
            self.comparator.create_overlay_chart([])
    
    def test_create_overlay_chart_unsupported_type(self):
        """Test overlay chart with unsupported chart type."""
        results = [self.result1, self.result2]
        with pytest.raises(ValueError, match="Overlay not supported for chart type"):
            self.comparator.create_overlay_chart(results, "unsupported_type")
    
    def test_create_difference_chart(self):
        """Test difference chart creation."""
        fig = self.comparator.create_difference_chart(self.result1, self.result2)
        
        assert isinstance(fig, Figure)
        axes = fig.get_axes()
        assert len(axes) == 1
        
        ax = axes[0]
        lines = ax.get_lines()
        assert len(lines) >= 1  # Should have difference lines
        
        # Check for zero reference line
        reference_lines = [line for line in lines if np.allclose(line.get_ydata(), 0)]
        assert len(reference_lines) >= 1  # Should have horizontal line at y=0
    
    def test_create_difference_chart_no_common_variables(self):
        """Test difference chart with no common variables."""
        # Create result with different variables
        different_result = SimulationResult(
            model_name="DifferentModel",
            parameters={},
            timestamp=datetime.now(),
            execution_time=1.0,
            data={'different_var': np.array([1, 2, 3])},
            metadata={},
            success=True
        )
        
        fig = self.comparator.create_difference_chart(self.result1, different_result)
        
        assert isinstance(fig, Figure)
        axes = fig.get_axes()
        assert len(axes) == 1
        
        # Should show message about no common variables
        ax = axes[0]
        texts = ax.texts
        assert len(texts) > 0
        assert 'No common variables' in texts[0].get_text()
    
    def test_create_parameter_comparison_chart(self):
        """Test parameter comparison chart creation."""
        results = [self.result1, self.result2, self.result3]
        fig = self.comparator.create_parameter_comparison_chart(results)
        
        assert isinstance(fig, Figure)
        axes = fig.get_axes()
        assert len(axes) >= 1  # Should have at least one subplot for varying parameters
    
    def test_create_parameter_comparison_chart_identical_parameters(self):
        """Test parameter comparison chart with identical parameters."""
        # Create results with identical parameters
        identical_result = SimulationResult(
            model_name="LogisticGrowth",
            parameters=self.result1.parameters.copy(),
            timestamp=datetime.now(),
            execution_time=1.0,
            data=self.result1.data.copy(),
            metadata={},
            success=True
        )
        
        results = [self.result1, identical_result]
        fig = self.comparator.create_parameter_comparison_chart(results)
        
        assert isinstance(fig, Figure)
        axes = fig.get_axes()
        assert len(axes) == 1
        
        # Should show message about identical parameters
        ax = axes[0]
        texts = ax.texts
        assert len(texts) > 0
        assert 'identical' in texts[0].get_text().lower()
    
    def test_find_common_variables(self):
        """Test finding common variables across results."""
        results = [self.result1, self.result2, self.result3]
        common_vars = self.comparator._find_common_variables(results)
        
        # All three results should have 'time', 'population', and 'growth_rate'
        expected_common = {'time', 'population', 'growth_rate'}
        assert set(common_vars) == expected_common
    
    def test_find_common_variables_no_results(self):
        """Test finding common variables with no results."""
        common_vars = self.comparator._find_common_variables([])
        assert common_vars == []
    
    def test_find_common_variables_single_result(self):
        """Test finding common variables with single result."""
        common_vars = self.comparator._find_common_variables([self.result1])
        assert set(common_vars) == set(self.result1.data.keys())
    
    def test_calculate_pairwise_similarity(self):
        """Test pairwise similarity calculation."""
        variables = ['population', 'growth_rate']
        similarity = self.comparator._calculate_pairwise_similarity(
            self.result1, self.result2, variables
        )
        
        assert 0 <= similarity <= 1
        assert isinstance(similarity, float)
    
    def test_calculate_pairwise_similarity_identical_results(self):
        """Test pairwise similarity with identical results."""
        variables = ['population', 'growth_rate']
        similarity = self.comparator._calculate_pairwise_similarity(
            self.result1, self.result1, variables
        )
        
        # Identical results should have similarity of 1.0
        assert similarity == 1.0
    
    def test_calculate_parameter_similarity(self):
        """Test parameter similarity calculation."""
        results = [self.result1, self.result2]
        similarity = self.comparator._calculate_parameter_similarity(results)
        
        assert 0 <= similarity <= 1
        assert isinstance(similarity, float)
    
    def test_calculate_parameter_similarity_identical(self):
        """Test parameter similarity with identical parameters."""
        identical_result = SimulationResult(
            model_name="LogisticGrowth",
            parameters=self.result1.parameters.copy(),
            timestamp=datetime.now(),
            execution_time=1.0,
            data={},
            metadata={},
            success=True
        )
        
        results = [self.result1, identical_result]
        similarity = self.comparator._calculate_parameter_similarity(results)
        
        # Identical parameters should have similarity of 1.0
        assert similarity == 1.0
    
    def test_perform_statistical_tests(self):
        """Test statistical tests on data arrays."""
        # Create test data arrays
        data1 = np.random.normal(0, 1, 100)
        data2 = np.random.normal(0.5, 1, 100)
        data3 = np.random.normal(1, 1, 100)
        
        tests = self.comparator._perform_statistical_tests([data1, data2, data3])
        
        assert isinstance(tests, dict)
        
        # Check for ANOVA test
        if 'anova' in tests:
            anova = tests['anova']
            assert 'f_statistic' in anova
            assert 'p_value' in anova
            assert 'significant' in anova
            assert isinstance(anova['significant'], (bool, np.bool_))
        
        # Check for t-test
        if 't_test' in tests:
            t_test = tests['t_test']
            assert 't_statistic' in t_test
            assert 'p_value' in t_test
            assert 'significant' in t_test
        
        # Check for KS test
        if 'ks_test' in tests:
            ks_test = tests['ks_test']
            assert 'ks_statistic' in ks_test
            assert 'p_value' in ks_test
            assert 'significant' in ks_test
    
    def test_perform_statistical_tests_insufficient_data(self):
        """Test statistical tests with insufficient data."""
        data1 = np.array([1, 2, 3])
        tests = self.comparator._perform_statistical_tests([data1])
        
        # Should return empty dict or minimal tests
        assert isinstance(tests, dict)
    
    def test_comparison_result_to_dict(self):
        """Test ComparisonResult serialization."""
        results = [self.result1, self.result2]
        comparison = self.comparator.compare_results(results)
        
        comparison_dict = comparison.to_dict()
        
        assert isinstance(comparison_dict, dict)
        assert 'result_count' in comparison_dict
        assert 'model_names' in comparison_dict
        assert 'parameter_differences' in comparison_dict
        assert 'statistical_comparison' in comparison_dict
        assert 'performance_comparison' in comparison_dict
        assert 'similarity_metrics' in comparison_dict
        assert 'timestamp' in comparison_dict
        
        assert comparison_dict['result_count'] == 2
        assert len(comparison_dict['model_names']) == 2
        assert isinstance(comparison_dict['timestamp'], str)
    
    def test_edge_case_empty_data(self):
        """Test comparison with results containing empty data."""
        empty_result = SimulationResult(
            model_name="EmptyModel",
            parameters={},
            timestamp=datetime.now(),
            execution_time=0.1,
            data={},
            metadata={},
            success=False,
            error_message="No data generated"
        )
        
        results = [self.result1, empty_result]
        comparison = self.comparator.compare_results(results)
        
        # Should handle empty data gracefully
        assert isinstance(comparison, ComparisonResult)
        assert len(comparison.results) == 2
    
    def test_edge_case_different_length_arrays(self):
        """Test comparison with different length data arrays."""
        # Create result with different length arrays
        short_time = np.linspace(0, 5, 50)  # Half the length
        short_result = SimulationResult(
            model_name="ShortSimulation",
            parameters={'growth_rate': 0.1},
            timestamp=datetime.now(),
            execution_time=0.5,
            data={
                'time': short_time,
                'population': 10 * np.exp(0.1 * short_time),
                'growth_rate': np.full_like(short_time, 0.1)
            },
            metadata={},
            success=True
        )
        
        results = [self.result1, short_result]
        comparison = self.comparator.compare_results(results)
        
        # Should handle different lengths gracefully
        assert isinstance(comparison, ComparisonResult)
        assert len(comparison.results) == 2
        
        # Test difference chart with different lengths
        fig = self.comparator.create_difference_chart(self.result1, short_result)
        assert isinstance(fig, Figure)
    
    def test_edge_case_nan_values(self):
        """Test comparison with NaN values in data."""
        # Create result with NaN values
        nan_data = self.result1.data['population'].copy()
        nan_data[50:60] = np.nan  # Insert NaN values
        
        nan_result = SimulationResult(
            model_name="NaNModel",
            parameters=self.result1.parameters.copy(),
            timestamp=datetime.now(),
            execution_time=1.0,
            data={
                'time': self.result1.data['time'],
                'population': nan_data,
                'growth_rate': self.result1.data['growth_rate']
            },
            metadata={},
            success=True
        )
        
        results = [self.result1, nan_result]
        comparison = self.comparator.compare_results(results)
        
        # Should handle NaN values gracefully
        assert isinstance(comparison, ComparisonResult)
        assert len(comparison.results) == 2
    
    def test_variable_filtering(self):
        """Test comparison with specific variable filtering."""
        results = [self.result1, self.result2]
        
        # Test overlay chart with specific variables
        fig = self.comparator.create_overlay_chart(
            results, ChartType.LINE, variables=['population']
        )
        assert isinstance(fig, Figure)
        
        # Test difference chart with specific variables
        fig = self.comparator.create_difference_chart(
            self.result1, self.result2, variables=['population']
        )
        assert isinstance(fig, Figure)
    
    def test_highlight_differences_functionality(self):
        """Test parameter difference highlighting in overlay charts."""
        results = [self.result1, self.result2]
        
        # Create overlay chart with highlighting
        fig = self.comparator.create_overlay_chart(
            results, ChartType.LINE, highlight_differences=True
        )
        assert isinstance(fig, Figure)
        
        # Check that legend contains parameter information
        ax = fig.get_axes()[0]
        legend = ax.get_legend()
        if legend:
            legend_texts = [text.get_text() for text in legend.get_texts()]
            # Should contain parameter values in labels
            assert any('growth_rate' in text for text in legend_texts)