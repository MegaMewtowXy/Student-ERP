import sys
from pathlib import Path

# Add PROJECT root to Python path
PROJECT_ROOT = Path(__file__).parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from gui.main_gui import AcademicERPApp

if __name__ == "__main__":
    AcademicERPApp().run()
