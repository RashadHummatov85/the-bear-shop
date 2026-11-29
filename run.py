"""Start THE BEAR on http://127.0.0.1:5000

First start creates instance/thebear.db with demo data.
Delete that file to start again with fresh demo data."""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from thebear.web import create_app  # noqa: E402

app = create_app()

if __name__ == "__main__":
    # one thread, because the app shares one SQLite connection
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=True, use_reloader=False, threaded=False, port=port)
