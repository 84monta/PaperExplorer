#!/usr/bin/env python3
"""
Main build script for Academic Paper Manager
Orchestrates the entire build process
"""

import sys
import argparse
from pathlib import Path

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent / "scripts"))

from build import main as build_main
from build_all_platforms import main as build_all_main
from create_installer import main as installer_main
from run_tests import main as test_main

def main():
    """Main build orchestrator."""
    parser = argparse.ArgumentParser(description="Academic Paper Manager Build System")
    parser.add_argument(
        "command",
        choices=["build", "build-all", "installer", "test", "all"],
        help="Build command to execute"
    )
    parser.add_argument(
        "--skip-tests",
        action="store_true",
        help="Skip running tests"
    )
    parser.add_argument(
        "--skip-frontend",
        action="store_true",
        help="Skip frontend build"
    )
    
    args = parser.parse_args()
    
    print("Academic Paper Manager Build System")
    print("=" * 50)
    
    success = True
    
    try:
        if args.command == "test":
            print("Running tests...")
            success = test_main() == 0
            
        elif args.command == "build":
            print("Building for current platform...")
            if not args.skip_tests:
                print("Running tests first...")
                if test_main() != 0:
                    print("Tests failed, aborting build")
                    return 1
            build_main()
            
        elif args.command == "build-all":
            print("Setting up cross-platform builds...")
            build_all_main()
            
        elif args.command == "installer":
            print("Creating installers...")
            installer_main()
            
        elif args.command == "all":
            print("Running complete build process...")
            
            # Run tests
            if not args.skip_tests:
                print("Step 1: Running tests...")
                if test_main() != 0:
                    print("Tests failed, aborting build")
                    return 1
            
            # Build application
            print("Step 2: Building application...")
            build_main()
            
            # Create installers
            print("Step 3: Creating installers...")
            installer_main()
            
            print("Complete build process finished!")
            
    except KeyboardInterrupt:
        print("\nBuild interrupted by user")
        return 1
    except Exception as e:
        print(f"Build failed: {e}")
        return 1
    
    if success:
        print("\n" + "=" * 50)
        print("Build completed successfully!")
        print("=" * 50)
        return 0
    else:
        print("\n" + "=" * 50)
        print("Build failed!")
        print("=" * 50)
        return 1

if __name__ == "__main__":
    sys.exit(main())