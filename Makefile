.DEFAULT_GOAL := validate

export PLANTUML_JAR := $(CURDIR)/.cache/plantuml.jar
METAMODELS_DIR ?= $(CURDIR)/01_metamodels
MODEL_DIR ?= $(CURDIR)/02_model
OUT_DIR ?= build/site
GENERATED_DIR ?= $(CURDIR)/build/report-artifacts
LAYOUT ?= dot
export USECASE_MODEL_ROOT := $(MODEL_DIR)

.PHONY: setup validate build site-manifest report-artifacts report

setup: .cache/plantuml.jar
	python3 -m venv .venv
	.venv/bin/python -m pip install -e ./external/xtext-build-tool
	mvn --batch-mode -f external/xtext-build-tool/tools/ocl-bridge/pom.xml -Dmaven.compiler.source=17 -Dmaven.compiler.target=17 package

validate: setup
	.venv/bin/ramde --metamodel-dir "$(METAMODELS_DIR)" check "$(MODEL_DIR)"

build: validate
	.venv/bin/ramde health
	dot -V
	.venv/bin/ramde --metamodel-dir "$(METAMODELS_DIR)" build "$(MODEL_DIR)" --out "$(OUT_DIR)" --links none --output diagram --output pdf --output srs --output protocol --output json --output latex
	.venv/bin/ramde --metamodel-dir "$(METAMODELS_DIR)" build "$(MODEL_DIR)/Server.rest" --out "$(OUT_DIR)" --links none --output http
	cp .github/pages/index.html "$(OUT_DIR)/index.html"
	touch "$(OUT_DIR)/.nojekyll"
	$(MAKE) site-manifest OUT_DIR="$(OUT_DIR)"

site-manifest:
	python3 -c 'import json, pathlib, sys; root = pathlib.Path(sys.argv[1]); files = sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and p.relative_to(root).as_posix() not in ("index.html", "outputs.json", ".nojekyll")); (root / "outputs.json").write_text(json.dumps(files, ensure_ascii=True) + "\n", encoding="utf-8")' "$(OUT_DIR)"

report-artifacts: setup
	.venv/bin/ramde --metamodel-dir "$(METAMODELS_DIR)" build "$(MODEL_DIR)" --out "$(GENERATED_DIR)" 		--links none --no-svg --png --layout $(LAYOUT) --output diagram --output latex

report: report-artifacts
	cd 04_report && latexmk -pdf -interaction=nonstopmode CSLAB_G2_report.tex

.cache/plantuml.jar:
	mkdir -p .cache
	curl --fail --location --retry 3 --output $@.tmp https://github.com/plantuml/plantuml/releases/download/v1.2026.8/plantuml-1.2026.8.jar
	mv $@.tmp $@
