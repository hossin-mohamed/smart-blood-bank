import subprocess
import sys

res = subprocess.run([sys.executable, "-m", "pip", "list"], capture_output=True, text=True)
with open("pip_list.txt", "w", encoding="utf-8") as f:
    f.write(res.stdout)
print("Saved pip list")
