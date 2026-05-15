from setuptools import setup, find_packages

setup(
    name="auto_scheduler_backend",
    version="1.0.0",
    description="Backend for automatic scheduling system using GA and RL",
    author="ML Team",
    packages=find_packages(),
    install_requires=[
        "fastapi",
        "uvicorn",
    ],
    python_requires=">=3.12",
)
