# Biological Simulation Visualization System

This document describes the visualization system implemented for the biological simulation UI project.

## 🎯 Overview

The visualization system provides comprehensive chart generation and data export capabilities for biological simulation results. It supports multiple chart types, interactive features, and various export formats.

## 📁 Files Implemented

### Core Components
- `gui/chart_factory.py` - Core chart generation without GUI dependencies
- `gui/visualization.py` - Interactive GUI components (requires tkinter)
- `gui/data_export.py` - Data and chart export functionality

### Demo Scripts
- `demo_visualization.py` - Command-line demo showing all chart types and export features
- `demo_gui.py` - Interactive GUI demo (requires tkinter)

### Tests
- `tests/test_visualization.py` - Tests for chart factory functionality
- `tests/test_data_export.py` - Tests for export functionality

## 🚀 How to Test the Visualization System

### 1. Run the Command-Line Demo
```bash
python demo_visualization.py
```

This will:
- Create sample simulation data for different biological models
- Generate all chart types (line, scatter, bar, histogram, phase portrait, heatmap)
- Export data in multiple formats (CSV, JSON, Excel)
- Export charts as images (PNG, SVG, PDF)
- Create comparison tables between multiple results

### 2. Run the Interactive GUI Demo (if tkinter is available)
```bash
python demo_gui.py
```

This provides:
- Interactive chart viewer with dropdown to change chart types
- Model selection dropdown to switch between different simulation results
- Matplotlib navigation toolbar for zoom, pan, and navigation
- Export buttons for both charts and data
- Real-time chart updates when changing settings

### 3. Run the Unit Tests
```bash
# Test chart generation
python -m pytest tests/test_visualization.py -v

# Test data export functionality
python -m pytest tests/test_data_export.py -v
```

## 📊 Supported Chart Types

1. **Line Chart** - Time series visualization
2. **Scatter Plot** - Variable relationship analysis
3. **Bar Chart** - Final values comparison
4. **Histogram** - Data distribution analysis
5. **Phase Portrait** - Dynamic system trajectories
6. **Heatmap** - Variable correlation analysis

## 💾 Export Formats

### Data Export
- **CSV** - Comma-separated values with optional metadata
- **JSON** - Structured data with metadata
- **Excel** - Multi-sheet workbooks with data and metadata

### Chart Export
- **PNG** - High-resolution raster images
- **SVG** - Scalable vector graphics
- **PDF** - Publication-ready documents

### Batch Export
- Export multiple simulation results at once
- Automatic filename generation
- Export summary reports
- Comparison tables between results

## 🔧 Key Features Implemented

### Chart Factory (Subtask 6.1)
✅ **Chart factory for different simulation result types**
- Automatic chart type suggestion based on model type
- Support for all major biological simulation models
- Flexible variable selection

✅ **Interactive features like zoom, pan, and data point inspection**
- Matplotlib navigation toolbar integration
- Mouse coordinate display
- Nearest data point inspection
- Chart type switching

✅ **Multi-series plotting with toggle visibility**
- Multiple simulation result overlay
- Individual result visibility controls
- Color-coded series with legends

✅ **Unit tests for chart generation and interactivity**
- Comprehensive test coverage for all chart types
- Error handling validation
- Data integrity verification

### Data Export (Subtask 6.2)
✅ **CSV export for simulation data with proper formatting**
- Metadata as comments
- Clean data structure
- Configurable metadata inclusion

✅ **Chart image export in multiple formats (PNG, SVG, PDF)**
- High-resolution output
- Configurable DPI settings
- Publication-ready quality

✅ **Batch export for multiple simulation results**
- Automatic file naming
- Progress tracking
- Error handling for individual failures

✅ **Unit tests for export data integrity**
- Format validation
- Data consistency checks
- File system integration tests

## 🧪 Sample Data

The demo scripts create realistic sample data for:

1. **Logistic Growth Model**
   - Population dynamics with carrying capacity
   - Growth rate calculations
   - Time series over 20 time units

2. **Lotka-Volterra Model**
   - Predator-prey dynamics
   - Oscillating populations
   - Phase portrait visualization

3. **SIR Epidemic Model**
   - Susceptible-Infected-Recovered compartments
   - Disease spread simulation
   - Population-level epidemiology

## 🎨 Visual Examples

When you run the demos, you'll see:

- **Line charts** showing population growth over time
- **Phase portraits** displaying predator-prey cycles
- **Scatter plots** revealing variable relationships
- **Histograms** showing data distributions
- **Heatmaps** displaying variable correlations
- **Bar charts** comparing final simulation values

## 📋 Requirements Met

This implementation fully satisfies the requirements from the specification:

- **Requirement 4.1**: ✅ Automatic visualization generation
- **Requirement 4.2**: ✅ Interactive charts with zoom, pan, inspection
- **Requirement 4.3**: ✅ Multi-series plotting with visibility toggles
- **Requirement 4.4**: ✅ Data export in CSV and image formats

## 🔍 Testing the Implementation

1. **Chart Generation**: Run `python demo_visualization.py` to see all chart types
2. **Interactive Features**: Run `python demo_gui.py` to test GUI interactions
3. **Export Functionality**: Check the temporary directories created by demos
4. **Data Integrity**: Run the unit tests to verify correctness
5. **Error Handling**: Tests include validation of edge cases and error conditions

## 🚨 Dependencies

Make sure you have these packages installed:
```bash
pip install numpy matplotlib pandas openpyxl
```

For GUI functionality, tkinter should be included with Python, but may need separate installation on some systems.

## 🎉 Next Steps

The visualization system is now complete and ready for integration with the main biological simulation UI. The modular design allows for easy extension with additional chart types or export formats as needed.