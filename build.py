"""
build.py - Package the Local Assistant as a Windows .exe
Run: python build.py

After building, the exe + supporting files are copied into the
project root so you can run LocalAssistant.exe directly from
C:\\Users\\Dbugm\\local-assistant\\
"""

import subprocess
import sys
import os
import shutil


PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
DIST_DIR = os.path.join(PROJECT_ROOT, "dist", "LocalAssistant")


def build():
    print("=" * 55)
    print("  Building Local Assistant .exe")
    print("=" * 55)

    # ── 1. Check PyInstaller ──────────────────────────────────
    print("\n[1/4] Checking PyInstaller...")
    try:
        import PyInstaller
        print(f"  ✓ PyInstaller {PyInstaller.__version__} found")
    except ImportError:
        print("  Installing PyInstaller...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])
        print("  ✓ PyInstaller installed")

    # ── 2. Build ──────────────────────────────────────────────
    print("\n[2/4] Building executable (this may take a minute)...")

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--name=LocalAssistant",
        "--onedir",
        "--windowed",
        "--noconfirm",
        "--clean",

        # Include project files
        "--add-data=config.yaml;.",
        "--add-data=backend;backend",
        "--add-data=frontend;frontend",

        # Hidden imports PyInstaller might miss
        "--hidden-import=ollama",
        "--hidden-import=customtkinter",
        "--hidden-import=plyer.platforms.win.notification",
        "--hidden-import=pydantic",
        "--hidden-import=sqlalchemy",
        "--hidden-import=apscheduler",
        "--hidden-import=PIL",
        "--hidden-import=yaml",
        "--hidden-import=chardet",
        "--hidden-import=winsound",

        # Entry point
        "main.py",
    ]

    result = subprocess.run(cmd, cwd=PROJECT_ROOT)

    if result.returncode != 0:
        print("\n  ✗ Build failed! Check the output above for errors.")
        return False

    # ── 3. Copy exe + files to project root ───────────────────
    print("\n[3/4] Copying files to project root...")

    if not os.path.isdir(DIST_DIR):
        print(f"  ✗ Build output not found at {DIST_DIR}")
        return False

    copied = 0
    for item in os.listdir(DIST_DIR):
        src = os.path.join(DIST_DIR, item)
        dst = os.path.join(PROJECT_ROOT, item)

        # Skip if it would overwrite our source files
        if item in ("main.py", "config.yaml", "README.md", "requirements.txt",
                     "build.py", "install.bat", "run.bat", ".gitignore",
                     "backend", "frontend", "assets", "data",
                     "dist", "build", ".git"):
            continue

        try:
            if os.path.isdir(src):
                if os.path.exists(dst):
                    shutil.rmtree(dst)
                shutil.copytree(src, dst)
            else:
                shutil.copy2(src, dst)
            copied += 1
        except Exception as e:
            print(f"  Warning: Could not copy {item}: {e}")

    print(f"  ✓ Copied {copied} items to project root")

    # ── 4. Verify ─────────────────────────────────────────────
    exe_path = os.path.join(PROJECT_ROOT, "LocalAssistant.exe")
    print(f"\n[4/4] Verifying...")

    if os.path.isfile(exe_path):
        size_mb = os.path.getsize(exe_path) / (1024 * 1024)
        print(f"  ✓ LocalAssistant.exe ({size_mb:.1f} MB)")
    else:
        print(f"  ✗ LocalAssistant.exe not found at project root")
        return False

    print("\n" + "=" * 55)
    print(f"  ✓ BUILD SUCCESSFUL!")
    print(f"")
    print(f"  Exe location:  {exe_path}")
    print(f"")
    print(f"  To run:")
    print(f"    1. Make sure Ollama is running")
    print(f"    2. Double-click LocalAssistant.exe")
    print(f"       or double-click run.bat")
    print("=" * 55)
    return True


if __name__ == "__main__":
    success = build()
    sys.exit(0 if success else 1)
