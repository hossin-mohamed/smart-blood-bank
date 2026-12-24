import os
print("Current working directory:", os.getcwd())
print("Directory contents:", os.listdir(os.getcwd()))
try:
    print("synthetic_blood_bank contents:", os.listdir("synthetic_blood_bank"))
except Exception as e:
    print("synthetic_blood_bank error:", e)
