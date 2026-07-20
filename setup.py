from setuptools import setup

setup(
    name="mkjournal",
    version="1.0.0",
    description="An offline, minimalist, version-controlled Markdown CLI journal & diary",
    long_description=open("README.md", encoding="utf-8").read(),
    long_description_content_type="text/markdown",
    py_modules=["mkj"],
    python_requires=">=3.7",
    entry_points={
        "console_scripts": [
            "mkj=mkj:main",
            "mkjournal=mkj:main",
        ],
    },
    classifiers=[
        "Environment :: Console",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
    ],
)
