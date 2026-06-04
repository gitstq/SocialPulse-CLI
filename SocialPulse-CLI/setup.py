"""
Setup script for SocialPulse-CLI.

Provides package metadata and entry point configuration for pip install.
"""

from setuptools import find_packages, setup

# Read long description from README if available
try:
    with open("README.md", "r", encoding="utf-8") as fh:
        long_description = fh.read()
except FileNotFoundError:
    long_description = (
        "SocialPulse-CLI: A lightweight terminal social signal aggregation "
        "and intelligent insight engine."
    )

setup(
    name="socialpulse-cli",
    version="1.0.0",
    description="Terminal social signal aggregation and insight engine",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="SocialPulse Team",
    author_email="team@socialpulse.dev",
    url="https://github.com/socialpulse/socialpulse-cli",
    license="MIT",
    packages=find_packages(),
    python_requires=">=3.8",
    # No external dependencies -- pure standard library
    install_requires=[],
    extras_require={
        "dev": [
            "pytest>=6.0",
            "pytest-cov>=2.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "socialpulse=socialpulse.cli:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Environment :: Console",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Internet :: WWW/HTTP",
        "Topic :: Utilities",
        "Typing :: Typed",
    ],
)
