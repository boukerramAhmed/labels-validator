"""Configuration pytest pour forcer le PYTHONPATH."""
import sys
from pathlib import Path

# Ajouter le répertoire racine du projet au PYTHONPATH
root_dir = Path(__file__).parent.parent.resolve()
sys.path.insert(0, str(root_dir))

print(f"✅ conftest.py chargé")
print(f"✅ Root directory: {root_dir}")
print(f"✅ sys.path[0]: {sys.path[0]}")