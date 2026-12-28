"""Explicit one-command snapshot refresh. Replaces only the configured project database."""
import subprocess
import sys

if __name__ == "__main__":
    for module in ("download","build","verify","coverage"):
        subprocess.run([sys.executable,"-X","utf8","-m","pipeline."+module],check=True)
