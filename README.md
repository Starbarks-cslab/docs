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

# Generate report artifacts (requirements tables, use-case PNGs) into 05_generated/
make report-artifacts

# ...and compile 04_report/CSLAB_G2_report.tex
make report
```

`05_generated/` is committed, so the report can be compiled with only a LaTeX
distribution. Run `make report-artifacts` after changing a model in `02_model/`.

## Exprted docs

Checkout exported docs here: [starbucks-vcomics.github.io/docs/](https://starbucks-vcomics.github.io/docs/)