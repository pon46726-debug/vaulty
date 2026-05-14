from setuptools import setup, find_packages

setup(
    name="vaulty-cli",
    version="1.0.0",
    description="CLI client for Vaulty secret manager",
    author="Vaulty Team",
    packages=find_packages(),
    python_requires=">=3.9",
    install_requires=[
        "httpx>=0.27.0",
        "pyperclip>=1.8.2",
    ],
    entry_points={
        "console_scripts": [
            "vaulty=vaulty_cli.__main__:main",
        ],
    },
)