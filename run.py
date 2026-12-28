"""Launch both local services after npm run build."""
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"


def main():
    if not (WEB / ".next/BUILD_ID").exists():
        sys.exit("Run npm --prefix web ci and npm --prefix web run build first.")
    processes = []
    try:
        processes.append(subprocess.Popen([sys.executable, "-m", "uvicorn", "api:app",
                                           "--host", "127.0.0.1", "--port", "8000"], cwd=ROOT))
        processes.append(subprocess.Popen(["node", "node_modules/next/dist/bin/next", "start",
                                           "-H", "127.0.0.1", "-p", "3000"], cwd=WEB))
        while all(p.poll() is None for p in processes):
            time.sleep(1)
        sys.exit("A server stopped. Check the log above and ports 3000 and 8000.")
    except KeyboardInterrupt:
        pass
    finally:
        for p in processes:
            if p.poll() is None:
                p.terminate()
            p.wait()


if __name__ == "__main__":
    main()
