import os
import subprocess
import sys

try:
    import cloudscraper  # noqa: F401
except ImportError:
    # 설치할 버전 범위는 requirements.txt 한 곳에서 관리한다.
    requirements = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'requirements.txt')
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-r', requirements], check=False)
