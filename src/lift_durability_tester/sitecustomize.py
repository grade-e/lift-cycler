"""Keep package tests isolated from globally installed pytest plugins."""

import os


os.environ.setdefault("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
