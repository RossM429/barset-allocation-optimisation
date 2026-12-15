import sys
from pathlib import Path

# Make `import barset_opt` work without packaging the project.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
