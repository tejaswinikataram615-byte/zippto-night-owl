"""One command: python run_all.py --data <folder with the raw data files>"""
import argparse, os, shutil, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
ap=argparse.ArgumentParser(); ap.add_argument("--data",default="data"); data=str(Path(ap.parse_args().data).resolve())
def run(*cmd): subprocess.run(cmd,cwd=ROOT,check=True,env={**os.environ,"DATA_DIR":data,"PYTHONUTF8":"1"})
for script in ["pipeline","extras"]: run(sys.executable,f"01_source_code/{script}.py","--data",data)
if (Path(data)/"orders_working.xlsx").exists(): run(sys.executable,"01_source_code/compare_working.py",data)
run(sys.executable,"01_source_code/reports.py")
office=shutil.which("soffice")
if office: run(office,"--headless","--convert-to","pdf","--outdir","05_reports","05_reports/CFO_memo.docx")
else: print("WARNING: LibreOffice not found, so CFO_memo.pdf was NOT rebuilt.")
run(sys.executable,"-m","unittest","discover","-s","06_tests","-v")
