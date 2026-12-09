#!/usr/bin/env python3
"""The short command a session runs after reading a DtMF picture:

    python3 describe.py <id> --project P --tags a,b <<'EOF'
    one or two neutral sentences: what it is, which project, its state
    EOF
    (the text may instead be the second argument, in quotes)

It is `library.py describe`; see library.py. The id is in the line DtMF sent to the session."""
import sys
from library import main

if __name__ == "__main__":
    sys.argv.insert(1, "describe")
    main()
