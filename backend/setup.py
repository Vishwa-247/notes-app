#!/usr/bin/env python3
"""
Setup script for Notes App Backend Package
This enables publishing to CodeArtifact for dependency management
"""

import os

from setuptools import find_packages, setup

# Read version from environment or use default
VERSION = os.environ.get('PACKAGE_VERSION', '1.0.0')

# Read long description from README if available
long_description = ""
if os.path.exists("README.md"):
    with open("README.md", "r", encoding="utf-8") as fh:
        long_description = fh.read()

setup(
    name="notes-handler",
    version=VERSION,
    author="Notes App Team",
    author_email="team@notesapp.com",
    description="Lambda handler for Notes application with AWS integration",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/notes-app/notes-handler",
    packages=find_packages(where="src_backend"),
    package_dir={"": "src_backend"},
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: Internet :: WWW/HTTP :: Dynamic Content",
    ],
    python_requires=">=3.9",
    install_requires=[
        "boto3>=1.26.0,<2.0.0",
        "python-dateutil>=2.8.2,<3.0.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.3.0,<9",
            "moto[server]>=4.2.0,<5",
            "pytest-mock>=3.12.0",
            "pytest-cov>=4.0.0",
            "flake8>=6.0.0",
            "black>=23.0.0",
        ],
        "thumbnailer": [
            "Pillow>=10.0.0,<11",
        ],
    },
    entry_points={
        "console_scripts": [
            "notes-handler=notes_handler:lambda_handler",
        ],
    },
    include_package_data=True,
    zip_safe=False,
)
