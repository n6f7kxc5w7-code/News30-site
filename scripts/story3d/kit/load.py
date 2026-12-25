"""Loads every file with props and sets, so their names are known."""
import importlib, pkgutil, os
def all_():
    for m in sorted(q.name for q in pkgutil.iter_modules([os.path.dirname(os.path.abspath(__file__))]) if q.name.startswith(("props_", "sets_"))): importlib.import_module("kit." + m)
