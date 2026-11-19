"""JJ CAD's tests. Importing this package, from pytest or from a script (``tools/spikes/sketch_random_order.py``),
gives the process the build's own data folder when it has none (``tests/conftest.py`` gives each test its own)."""

import os
from pathlib import Path

# A build process is not Dwayne's JJ CAD: whatever it makes of JJ CAD's own data (a Session's record of commands,
# logs, crash reports) goes to the build's folder, never to %LOCALAPPDATA%\JJCAD (invariant 7; item E20, S129: a
# census run as a script filled his folder with 200 records and pushed every older one out).
os.environ.setdefault("JJCAD_DATA_DIR", str(Path(__file__).resolve().parents[1] / ".gate" / "appdata" / "scripts"))
