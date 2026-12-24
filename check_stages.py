import sys
import subprocess

with open("test_results.txt", "w", encoding="utf-8") as f:
    f.write(f"Executable: {sys.executable}\n")
    f.write(f"Path: {sys.path}\n")
    res = subprocess.run([sys.executable, "-m", "pip", "list"], capture_output=True, text=True)
    f.write(res.stdout)
print("Checked pip list")




