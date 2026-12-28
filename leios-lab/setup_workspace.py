import os
import subprocess
import sys

def setup():
    # Define directories to create within the project root
    subdirs = ['nodes', 'scripts', 'configs', 'logs']

    print("Initialising directory structure...")
    for subdir in subdirs:
        if not os.path.exists(subdir):
            os.makedirs(subdir)
            print(f"Created directory: {subdir}")
        else:
            print(f"Directory already exists: {subdir}")

    # Define venv and requirements paths
    venv_dir = "venv"
    req_file = "requirements.txt"

    # Create virtual environment
    print(f"\nCreating virtual environment in {venv_dir}...")
    try:
        subprocess.run([sys.executable, "-m", "venv", venv_dir], check=True)
    except subprocess.CalledProcessError as e:
        print(f"Failed to create virtual environment: {e}")
        sys.exit(1)

    # Determine pip path based on Operating System
    if os.name == 'nt':  # Windows
        pip_path = os.path.join(venv_dir, "Scripts", "pip")
    else:  # Unix/Linux/macOS
        pip_path = os.path.join(venv_dir, "bin", "pip")

    # Install requirements from requirements.txt
    if os.path.exists(req_file):
        print(f"Installing requirements from {req_file}...")
        try:
            subprocess.run([pip_path, "install", "-r", req_file], check=True)
            print("Requirements installed successfully.")
        except subprocess.CalledProcessError as e:
            print(f"Failed to install requirements: {e}")
            sys.exit(1)
    else:
        print(f"Error: {req_file} not found in the current directory.")
        sys.exit(1)

    print("\nSetup complete. Your Leios/Musashi lab is ready.")

if __name__ == "__main__":
    setup()
