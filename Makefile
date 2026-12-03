.DEFAULT_GOAL := validate

# Target OS: linux (default) or windows, e.g. `make report OS=windows`.
# Windows uses the py launcher and the venv's Scripts/ folder.
# Override the interpreter with e.g. `make PYTHON=python`.
OS := linux
unexport OS
ifeq ($(OS),windows)
PYTHON ?= py -3
VENV_BIN := .venv/Scripts
# Graphviz's installer does not add itself to PATH: use its default folder.
GRAPHVIZ_BIN ?= /c/Program Files/Graphviz/bin
export PATH := $(GRAPHVIZ_BIN):$(PATH)
else
PYTHON ?= python3
VENV_BIN := .venv/bin
endif
VENV_PYTHON := $(VENV_BIN)/python
RAMDE := $(VENV_BIN)/ramde

export PLANTUML_JAR := $(CURDIR)/.cache/plantuml.jar
METAMODELS_DIR ?= $(CURDIR)/01_metamodels
MODEL_DIR ?= $(CURDIR)/02_model
OUT_DIR ?= build/site
GENERATED_DIR ?= $(CURDIR)/build/report-artifacts
LAYOUT ?= dot
export USECASE_MODEL_ROOT := $(MODEL_DIR)

.PHONY: all setup validate build site-manifest report-artifacts report

# Everything: validate the models, build the site outputs and the LaTeX report.
all: build report

TOOL_DIR := tools/xtext-build-tool
OCL_BRIDGE_DIR := $(TOOL_DIR)/tools/ocl-bridge
OCL_BRIDGE_JAR := $(OCL_BRIDGE_DIR)/target/ocl-bridge-0.1.0.jar
VENV_STAMP := .venv/.installed

# Each step re-runs only when its inputs change (the install is editable, so
# Python edits in $(TOOL_DIR)/src need no reinstall).
setup: .cache/plantuml.jar $(VENV_STAMP) $(OCL_BRIDGE_JAR)

$(VENV_STAMP): $(TOOL_DIR)/pyproject.toml
	$(PYTHON) -m venv .venv
	$(VENV_PYTHON) -m pip install -e ./$(TOOL_DIR)
	touch $@

$(OCL_BRIDGE_JAR): $(OCL_BRIDGE_DIR)/pom.xml $(shell find $(OCL_BRIDGE_DIR)/src -type f)
	mvn --batch-mode --quiet -f $(OCL_BRIDGE_DIR)/pom.xml clean -Dmaven.compiler.source=17 -Dmaven.compiler.target=17 package
	touch $@

validate: setup
	$(RAMDE) --metamodel-dir "$(METAMODELS_DIR)" check "$(MODEL_DIR)"

build: validate
	$(RAMDE) health
	dot -V
	$(RAMDE) --metamodel-dir "$(METAMODELS_DIR)" build "$(MODEL_DIR)" --out "$(OUT_DIR)" --links none --output diagram --output pdf --output srs --output protocol --output json --output latex
	$(RAMDE) --metamodel-dir "$(METAMODELS_DIR)" build "$(MODEL_DIR)/Server.rest" --out "$(OUT_DIR)" --links none --output http
	cp .github/pages/index.html "$(OUT_DIR)/index.html"
	touch "$(OUT_DIR)/.nojekyll"
	$(MAKE) site-manifest OUT_DIR="$(OUT_DIR)"

site-manifest:
	$(PYTHON) -c 'import json, pathlib, sys; root = pathlib.Path(sys.argv[1]); files = sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and p.relative_to(root).as_posix() not in ("index.html", "outputs.json", ".nojekyll")); (root / "outputs.json").write_text(json.dumps(files, ensure_ascii=True) + "\n", encoding="utf-8")' "$(OUT_DIR)"

report-artifacts: setup
	$(RAMDE) --metamodel-dir "$(METAMODELS_DIR)" build "$(MODEL_DIR)" --out "$(GENERATED_DIR)" 		--links none --no-svg --png --layout $(LAYOUT) --output diagram --output latex

report: report-artifacts
	cd 04_report && latexmk -pdf -interaction=nonstopmode CSLAB_G2_report.tex

.cache/plantuml.jar:
	mkdir -p .cache
	curl --fail --location --retry 3 --output $@.tmp https://github.com/plantuml/plantuml/releases/download/v1.2026.8/plantuml-1.2026.8.jar
	mv $@.tmp $@
