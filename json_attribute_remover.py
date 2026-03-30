#!/usr/bin/env python
"""
JSON Attribute Remover - Entry point script.
This script serves as a wrapper around the refactored attribute remover module.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.attribute_remover.cli import main

if __name__ == "__main__":
    main()
