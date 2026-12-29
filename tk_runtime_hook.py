"""Point Tkinter at the Tcl/Tk scripts bundled beside the executable."""

import os
import sys

if getattr(sys, "frozen", False):
    os.environ["TCL_LIBRARY"] = os.path.join(sys._MEIPASS, "tcl8.6")
    os.environ["TK_LIBRARY"] = os.path.join(sys._MEIPASS, "tk8.6")
