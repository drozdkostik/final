# CLAUDE.md - UAV Route Simulator Codebase Guide

## 🎯 Project Overview

This is a **UAV (Unmanned Aerial Vehicle) Route Simulation System** written in Python. The system calculates optimal flight routes for drones (БпЛА - Безпілотний літальний апарат) while considering:
- Operating points (ОП - Об'єкти Прив'язки) for navigation
- Threat zones (ППО - Протиповітряна оборона)
- Cumulative probability logic for mission success
- INS (Inertial Navigation System) error accumulation

**Primary Language**: Python 3.x with Ukrainian documentation and comments

---

## 📁 Repository Structure

```
/home/user/final/
├── main.py                          # Main entry point with cumulative logic
├── models.py                        # Core data models (80 lines)
├── data_loader.py                   # Excel/CSV data loading (370 lines)
├── probability_calculator.py        # Route probability calculations (311 lines)
├── route_generator.py               # Route generation with DFS (535 lines)
├── visualizer.py                    # Matplotlib-based visualization (309 lines)
├── analyzer.py                      # Excel export and analysis (348 lines)
├── spiral_search_calculator.py      # Spiral search patterns (235 lines)
├── route_constraints.py             # Route validation constraints (238 lines)
├── mine.py                          # Extended/experimental features (1858 lines)
└── data/                            # Data files directory (NOT in git)
    ├── uav_params.xlsx              # UAV parameters
    ├── ppo_import.xlsx              # Threat zone data
    └── op_circles.csv               # Operating point circles
```

---

## 🏗️ Core Architecture

### Data Models (`models.py`)

**Point**: 2D coordinate representation
- `x, y`: Coordinates in kilometers
- `distance_to()`: Calculate Euclidean distance between points

**UAV**: Drone specifications
- Flight parameters: `max_range`, `max_speed`, `cruise_speed`, `max_flight_time`
- Camera: `camera_fov` (field of view in degrees)
- Navigation: `ins_error` (INS error percentage), `flight_altitude`

**OperatingPoint**: Navigation reference points
- `position`: Point location
- `radius`: Detection/recognition radius in km
- Used for cumulative probability calculations (80% rule)

**ThreatZone**: Danger areas to avoid
- `position`, `range_km`: Location and range
- `threat_type`: PPO, SAM, MVG, ZRV
- `pk_100_500`, `pk_500_1000`, `pk_1000_3000`: Probability of kill at different distances
- `fire_intensity`, `detection_intensity`: Threat characteristics

### Key Components

#### 1. **ProbabilityCalculator** (`probability_calculator.py`)
- **Cumulative Logic**: Implements 80% rule for operating point chains
- **Route Probability**: `calculate_route_probability_with_op_chain()`
  - Survival probability across segments
  - Operating point recognition weights (default 0.99)
  - Recursive state model: `P_i(j)` with conditional probabilities
  - Formula: `P(route) = (∏ survival) * (∏ OP_weight) * P_states_to_target`
- **Threat Calculation**: Distance-based threat assessment
- **Camera Coverage**: FOV-based detection radius calculation

#### 2. **RouteGenerator** (`route_generator.py`)
- **DFS-based Generation**: Depth-first search for route combinations
- **Parameters**:
  - `max_ops`, `min_ops`: Operating points per route
  - `max_distance_to_target`: Maximum allowed distance to target
  - `min_segment_len`, `max_segment_len`: Segment constraints
- **Validation**: Range checks, fuel capacity, probability thresholds
- **Storage**: `all_routes[]`, `route_probabilities[]` for results
- **Cumulative Logic Testing**: `test_cumulative_logic()` method

#### 3. **DataLoader** (`data_loader.py`)
- **Ukrainian Column Mapping**: Handles Ukrainian Excel/CSV headers
- **Files**:
  - `uav_params.xlsx`: UAV specifications
  - `ppo_import.xlsx`: Threat zone data
  - `op_circles.csv`: Operating point circles
- **Validation**: `validate_data()` checks file integrity
- **Quick Load**: `quick_load()` function for demos

#### 4. **Visualizer** (`visualizer.py`)
- **Map Generation**: `plot_routes()` - Visual route maps
- **Probability Distributions**: `plot_probability_distribution()`
- **Detailed Reports**: `create_report()` - Comprehensive analysis
- **Route Details**: `plot_route_details()` - Single route analysis
- **Output**: PNG files with Ukrainian labels

#### 5. **Analyzer** (`analyzer.py`)
- **Excel Export**: `export_analysis_to_excel()`
- **Summary Statistics**: `print_summary()`
- **Route Comparison**: Detailed metrics for all routes

---

## 🔄 Development Workflows

### Running the Simulator

```bash
# Main simulation with cumulative logic
python main.py

# Quick test without visualization
# (Uncomment in main.py)
# run_quick_test()

# Comparison: cumulative vs standard logic
# (Uncomment in main.py)
# compare_cumulative_vs_standard()
```

### Expected Outputs

When successful, the program generates:
- `routes_map_cumulative.png` - Visual route map
- `probability_distribution_cumulative.png` - Probability histogram
- `full_report_cumulative.png` - Comprehensive report
- `best_route_details_cumulative.png` - Best route analysis
- `route_analysis_cumulative.xlsx` - Detailed Excel analysis

### Data File Requirements

**CRITICAL**: The `data/` directory must contain:

1. **uav_params.xlsx** - UAV parameters with Ukrainian headers:
   - "Назва" / "Назва " - UAV name
   - "Макс дальність польоту (км)" - Max range
   - "Макс швидкість (км/год)" - Max speed
   - "Крейсерська швидкість (км/год)" - Cruise speed
   - "Кут зору камери (°)" - Camera FOV
   - "Похибка INS" - INS error
   - "Висота польоту (м)" - Flight altitude

2. **ppo_import.xlsx** - Threat zones:
   - "Назва озброєння" - Weapon name
   - "X (км)", "Y (км)" - Coordinates
   - "Дальність дії (км)" - Range
   - "Pk@100-500 м", "Pk@500-1000 м", "Pk@1000-3000 м" - Kill probabilities

3. **op_circles.csv** - Operating points:
   - x, y - Coordinates in km
   - radius - Detection radius in km

### Validation Workflow

```python
# Check if data files are valid
from data_loader import DataLoader

loader = DataLoader()
validation = loader.validate_data()
print(validation)
```

---

## 🎨 Key Conventions for AI Assistants

### Code Style

1. **Language Mix**:
   - Code: Python 3.x
   - Comments: Ukrainian (Cyrillic)
   - Variable names: English snake_case
   - User messages: Ukrainian with emoji indicators

2. **Emoji Usage**:
   - 🚁 UAV-related
   - 🎯 Target/Goal
   - 📍 Coordinates/Points
   - ⚠️ Threats/Warnings
   - ✅ Success
   - ❌ Errors
   - 🔗 Cumulative logic
   - 📊 Data/Analysis

3. **Naming Patterns**:
   - Classes: PascalCase (`RouteGenerator`, `ProbabilityCalculator`)
   - Functions/Methods: snake_case (`calculate_route_probability`)
   - Constants: UPPER_SNAKE_CASE (rare in this codebase)
   - Files: snake_case (`probability_calculator.py`)

### Important Implementation Details

#### Cumulative Logic (80% Rule)

The system implements a **cumulative uncertainty model** for operating points:

```python
# Enable cumulative logic
probability_calculator.set_operating_points(operating_points)

# This activates the recursive state model in:
# calculate_route_probability_with_op_chain()
```

**Key Formula**:
```
P(route) = (∏ segment_survival) * (∏ OP_weight_i) * P_states_to_target

Where:
  OP_weight_i = recognition_prob * P_survive(OP_i)
  P_states_to_target = recursive model with conditional probabilities
  P(A_i | j) = min(1, (r_cam + r_op_i) / (ε * Σ L_k))
```

#### Column Mapping Quirks

**CRITICAL**: Excel columns may have trailing spaces!

```python
# Both versions needed:
"Назва ": "name",      # With trailing space
"Назва": "name",       # Without space
" Макс дальність польоту (км)": "max_range",  # Leading space!
```

Always check original column names with `print(list(df.columns))`.

#### Route Generation Logic

Routes are generated using DFS with:
1. **Start** → **OP₁** → **OP₂** → ... → **OPₙ** → **Target**
2. Validation at each step:
   - Range constraints
   - Distance to target threshold
   - Probability thresholds
3. Storage of valid routes with probabilities

### Testing and Debugging

#### Quick Diagnostic

```python
# In main.py, enable:
validate_data_files()  # Check file integrity
run_quick_test()       # Fast test without viz
```

#### Compare Algorithms

```python
compare_cumulative_vs_standard()  # See impact of cumulative logic
```

#### Manual Route Testing

```python
# Test specific route
from probability_calculator import ProbabilityCalculator

calc = ProbabilityCalculator(uav, threats)
calc.set_operating_points(ops)

test_route = [Point(0,0), Point(10,10), Point(20,20)]
prob = calc.calculate_route_probability(test_route)
print(f"Route probability: {prob:.6f}")
```

---

## 🚨 Common Issues and Solutions

### Issue 1: "Файли даних невалідні!"
**Solution**: Ensure `data/` directory exists with all three files:
```bash
mkdir -p data
# Add uav_params.xlsx, ppo_import.xlsx, op_circles.csv
```

### Issue 2: Column mapping errors
**Solution**: Check for spaces in column names:
```python
df = pd.read_excel("data/uav_params.xlsx")
print("Columns:", list(df.columns))
# Look for trailing/leading spaces
```

### Issue 3: "Жодного валідного маршруту не знайдено!"
**Solutions**:
- Increase `max_ops` parameter
- Increase UAV `max_range` in data
- Adjust `max_distance_to_target`
- Reduce `min_probability` threshold

### Issue 4: Visualization fails
**Solution**: Ensure matplotlib backend is available:
```python
import matplotlib
matplotlib.use('Agg')  # For headless environments
```

---

## 📊 Performance Considerations

### Route Generation Complexity

- **Time**: O(C(n,k) * k!) where n=operating_points, k=ops_per_route
- **Space**: Stores all valid routes in memory
- **Optimization**: Use `max_routes_per_op_count` to limit results

### Large Datasets

For many operating points (>20):
- Reduce `max_ops` parameter
- Use `min_probability` to filter early
- Consider incremental generation

---

## 🔐 Security Notes

This is a **defense/military simulation tool**. Appropriate for:
- ✅ Defense research and education
- ✅ UAV route planning optimization
- ✅ Threat assessment modeling
- ✅ Academic research

---

## 🧪 Testing Guidelines

### Unit Tests (Not Present)
If adding tests, focus on:
- `models.py`: Distance calculations, threat ranges
- `probability_calculator.py`: Probability formulas
- `data_loader.py`: Column mapping, validation

### Integration Tests
- Full workflow: load → generate → visualize → export
- Edge cases: no operating points, direct routes
- Cumulative vs standard logic comparison

---

## 🎯 Future Development Areas

Potential improvements for contributors:

1. **Data Directory**: Add sample data files to `data/`
2. **Unit Tests**: pytest test suite
3. **Configuration**: YAML/JSON config files instead of hardcoded params
4. **CLI Interface**: argparse for command-line control
5. **Performance**: Caching, parallel route generation
6. **Visualization**: Interactive plots (plotly), 3D visualization
7. **Documentation**: English translation of comments
8. **Type Safety**: Full type hints with mypy validation

---

## 📚 Key Algorithms

### Cumulative Probability Model

Located in `probability_calculator.py:44-180`:

```python
def calculate_route_probability_with_op_chain(route, r_target_km=0.1):
    # 1. Survival probability across segments
    survival_prod = ∏ calculate_edge_survival_probability()

    # 2. Collect distances and operating points
    distances, ops_in_route = _collect_leg_distances_and_ops(route)

    # 3. Operating point weights
    op_weight_prod = ∏ (recognition * op_survival)

    # 4. Recursive state model P_i(j)
    states = dynamic_programming_states()

    # 5. Final probability to target
    p_target = calculate_target_probability()

    return survival_prod * op_weight_prod * p_target
```

### DFS Route Generation

Located in `route_generator.py:84-200`:

```python
def generate_all_routes(max_ops, min_ops, constraints):
    for op_count in range(min_ops, max_ops + 1):
        for op_combination in combinations(operating_points, op_count):
            for route_permutation in permutations(op_combination):
                if validate_route(route_permutation):
                    prob = calculate_route_probability(route)
                    store_route(route, prob)

    sort_by_probability()
```

---

## 🔗 Dependencies

**Required Python Packages**:
- `pandas` - Excel/CSV reading
- `numpy` - Numerical computations
- `matplotlib` - Visualization
- `openpyxl` - Excel file handling
- Standard library: `math`, `itertools`, `dataclasses`, `typing`, `pathlib`

**Install**:
```bash
pip install pandas numpy matplotlib openpyxl
```

---

## 💡 Tips for AI Assistants

1. **Preserve Ukrainian**: Keep all user-facing messages and comments in Ukrainian
2. **Emoji Consistency**: Match existing emoji patterns for new messages
3. **Column Mapping**: Always verify Excel column names before modifying loaders
4. **Cumulative Logic**: When modifying probability calculations, ensure cumulative logic flag is respected
5. **File Paths**: Use `data/` for all data files (not tracked in git)
6. **Visualization**: Always save to PNG files, never display interactively
7. **Error Messages**: Follow pattern: "❌ [Problem]!" followed by "💡 [Suggestion]"
8. **Testing**: Use `test_cumulative_logic()` to verify probability calculations

---

## 📝 Git Workflow

**Current Branch**: `claude/claude-md-mi49uc9uh9o80y5a-01GzxY4Gfegote8TQtDRBjVK`

**Important**:
- Data files (`data/`) should be in `.gitignore`
- Output PNG/Excel files should be in `.gitignore`
- Only source code `.py` files should be committed

**Commit Guidelines**:
- Keep Ukrainian messages in code
- Document changes to probability models thoroughly
- Test cumulative logic after modifications

---

## 🎓 Learning Resources

To understand the codebase:

1. **Start with**: `models.py` - Core data structures
2. **Then**: `main.py` - Overall workflow
3. **Deep dive**: `probability_calculator.py` - Core algorithm
4. **Explore**: `route_generator.py` - Route generation
5. **Visualization**: `visualizer.py` - Output generation

**Key Concepts**:
- Cumulative probability in sequential systems
- INS error accumulation in navigation
- Threat zone modeling
- Multi-objective route optimization

---

*Last Updated: 2025-11-18*
*For AI Assistant Use in Claude Code Environment*
