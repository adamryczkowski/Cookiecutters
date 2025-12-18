#!/usr/bin/env python3
"""Post-generation hook for asciidoc-framework template.

This hook runs after cookiecutter generates the project and performs cleanup
based on the selected options.
"""
import os
import shutil

# Get cookiecutter variables
enable_math = "{{ cookiecutter.enable_math }}"

# Remove math-related files if math is not enabled
if enable_math != 'y':
    math_fonts_script = os.path.join("scripts", "setup-math-fonts.sh")
    if os.path.exists(math_fonts_script):
        os.remove(math_fonts_script)
        print(f"Removed {math_fonts_script} (math not enabled)")