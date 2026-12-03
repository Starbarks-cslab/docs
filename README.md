# DOCS

## Install dependencies

```sh
sudo apt-get install python3-venv openjdk-17-jdk maven make curl graphviz
```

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