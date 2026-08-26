#!/usr/bin/env python3
"""
Build script to create standalone EXE for SUPER_PROG
Run this once to generate super_prog.exe
"""

import subprocess
import sys
import os

def install_pyinstaller():
    """Install PyInstaller if not already installed"""
    try:
        import PyInstaller
    except ImportError:
        print("Installing PyInstaller...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])

def build_exe():
    """Build standalone EXE"""
    print("\n" + "="*60)
    print("🚀 Building SUPER_PROG.exe")
    print("="*60 + "\n")
    
    install_pyinstaller()
    
    # Build command
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",
        "--windowed",
        "--icon=app_icon.ico" if os.path.exists("app_icon.ico") else "",
        "--name=SUPER_PROG",
        "--add-data=requirements.txt:.",
        "super_prog_gui.py"
    ]
    
    # Remove empty string from command
    cmd = [x for x in cmd if x]
    
    print(f"Running: {' '.join(cmd)}\n")
    
    try:
        subprocess.check_call(cmd)
        print("\n" + "="*60)
        print("✅ SUCCESS! SUPER_PROG.exe created!")
        print("="*60)
        print("\n📍 Location: dist/SUPER_PROG.exe")
        print("🎯 Just double-click to run!\n")
        
        # Create batch file for easy launch
        with open("run_super_prog.bat", "w") as f:
            f.write("@echo off\n")
            f.write("dist\\SUPER_PROG.exe\n")
            f.write("pause\n")
        print("📝 Also created: run_super_prog.bat (for easier launching)\n")
        
    except subprocess.CalledProcessError as e:
        print(f"\n❌ Build failed: {e}\n")
        sys.exit(1)

if __name__ == "__main__":
    build_exe()
