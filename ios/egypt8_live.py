"""Compatibility entry point for the previous one-round Egypt 8 command."""
from runner import main
import sys

if __name__ == "__main__":
    sys.argv[1:] = ["run", "egypt8", *sys.argv[1:]]
    sys.exit(main())
