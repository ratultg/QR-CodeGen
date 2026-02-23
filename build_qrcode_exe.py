import os
import subprocess
import sys
import time

def run_command(command):
    """Run a command and print output"""
    print(f"Running: {command}")
    process = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        shell=True,
        universal_newlines=True
    )
    
    # Print output in real-time
    for line in process.stdout:
        print(line, end='')
    
    # Wait for the process to complete
    process.wait()
    
    # Check if the command was successful
    if process.returncode != 0:
        print(f"Error: Command failed with exit code {process.returncode}")
        for line in process.stderr:
            print(line, end='')
        return False
    
    return True

def main():
    print("===== QR Code Generator Executable Builder =====")
    print("This script will create a standalone executable from qrcodegen.py")
    
    # Ensure pip is up to date
    print("\n[Step 1] Updating pip...")
    run_command(f'"{sys.executable}" -m pip install --upgrade pip')
    
    # Install required packages
    print("\n[Step 2] Installing required packages...")
    required_packages = [
        "customtkinter",
        "pillow",
        "qrcode[pil]",
        "pandas",
        "openpyxl",
        "pyinstaller"
    ]
    
    for package in required_packages:
        print(f"\nInstalling {package}...")
        success = run_command(f'"{sys.executable}" -m pip install {package}')
        if not success:
            print(f"Failed to install {package}. Exiting.")
            return
    
    # Import customtkinter to get its path
    print("\n[Step 3] Locating customtkinter package...")
    import customtkinter
    customtkinter_path = os.path.dirname(customtkinter.__file__)
    
    # Build the exe
    print("\n[Step 4] Building executable with PyInstaller...")
    build_command = (
        f'"{sys.executable}" -m PyInstaller '
        f'--name="QR_Code_Generator" '
        f'--onefile '
        f'--windowed '
        f'--clean '
        f'--add-data="{customtkinter_path}{os.pathsep}customtkinter/" '
        f'--hidden-import=PIL._tkinter_finder '
        f'--hidden-import=openpyxl '
        f'--hidden-import=pandas '
        f'--hidden-import=qr_utils '
        f'--hidden-import=batch_processor '
        f'qrcodegen.py'
    )
    
    success = run_command(build_command)
    
    if success:
        # Get the path to the executable
        dist_dir = os.path.join(os.getcwd(), "dist")
        exe_path = os.path.join(dist_dir, "QR_Code_Generator.exe")
        
        if os.path.exists(exe_path):
            print("\n[SUCCESS] Build completed successfully!")
            print(f"\nExecutable created: {exe_path}")
            print("\nYou can now distribute this .exe file to any Windows computer.")
        else:
            print("\n[ERROR] Build process completed but executable was not found.")
    else:
        print("\n[ERROR] Failed to build executable.")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"An error occurred: {str(e)}")
    
    # Keep console window open
    print("\nPress Enter to exit...")
    input()