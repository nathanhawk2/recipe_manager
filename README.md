
# Recipe Manager

A lightweight Python + SQLite tool to manage recipes and ingredient totals.

## Quickstart

```bash
# Initialize DB
python recipe_manager.py init --db recipes.db

# Import sample data
python recipe_manager.py import-csv --db recipes.db --path sample_data.csv --replace 1

# Show totals for active recipes
python recipe_manager.py totals --db recipes.db --active-only 1
```

## Example Commands

```bash
# Add a recipe
python recipe_manager.py add-recipe --db recipes.db --code R010 --name "Rotisserie Chicken Bowl" --active 1

# Add an ingredient line
python recipe_manager.py add-item --db recipes.db --recipe R010 --ingredient "Chicken" --unit lb --qty 8

# Deactivate / Activate
python recipe_manager.py deactivate --db recipes.db --recipe R010
python recipe_manager.py activate --db recipes.db --recipe R010

# Export all to CSV
python recipe_manager.py export-csv --db recipes.db --path export.csv
```

## Files
- `recipe_manager.py`: main script
- `sample_data.csv`: starter dataset
- `README.md`: instructions
``` 
