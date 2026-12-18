"""Run one of the authors' scripts with osmgc_fast installed: python osmgc_run.py SCRIPT.py ARGS..."""
import os, runpy, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import osmgc_fast
osmgc_fast.install()
script = sys.argv[1]
sys.argv = sys.argv[1:]
sys.path.insert(0, os.path.dirname(os.path.abspath(script)))
runpy.run_path(script, run_name="__main__")
