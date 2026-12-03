from pathlib import Path
import os
if os.environ.get("SONSUZ_NUR_PUBLICATION_PERMISSION") != "confirmed":
    raise SystemExit("Public release blocked: confirm written publication permission first.")
