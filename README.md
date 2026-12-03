# DOCS

## Install dependencies

```sh
sudo apt-get install python3-venv openjdk-17-jdk maven make curl graphviz
```

On Windows, install Python 3, a JDK (17+), [Maven](https://maven.apache.org/download.cgi) and [Graphviz](https://graphviz.org/download/), and put `mvn` and `dot` on your `PATH`. Run `make` from a shell that has GNU make and a POSIX shell (e.g. MSYS2 or Git Bash). The Makefile then uses `py -3` and `.venv/Scripts/` (override with `make PYTHON=python`).

```sh
git submodule update --init --recursive
```

## Run

```sh
# Validate OCL
make validate

# Generate documents
make build

# Generate report artifacts (requirements tables, use-case PNGs) into build/report-artifacts/
make report-artifacts

# compile 04_report/CSLAB_G2_report.tex
make report
```

## Exported docs

Browse the generated model artifacts and compiled report at [starbucks-vcomics.github.io/docs/](https://starbucks-vcomics.github.io/docs/).