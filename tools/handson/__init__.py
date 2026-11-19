"""Automated hands-on checks: the driver and one module of steps per chunk.

The launched app gets a data folder of its own for each run (``driver.App``); the script's own process, which
makes a session with no window to replay a record in (``p25c1.replayed_with_no_window``), gets the build's."""

import os
from pathlib import Path

# A build process is not Dwayne's JJ CAD: whatever it makes of JJ CAD's own data (a Session's record of commands,
# logs, crash reports) goes to the build's folder, never to %LOCALAPPDATA%\JJCAD (invariant 7; item E20, S129: a
# census run as a script filled his folder with 200 records and pushed every older one out).
os.environ.setdefault("JJCAD_DATA_DIR", str(Path(__file__).resolve().parents[2] / ".gate" / "appdata" / "handson"))
