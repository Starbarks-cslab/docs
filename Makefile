.DEFAULT_GOAL := validate

export PLANTUML_JAR := $(CURDIR)/.cache/plantuml.jar
METAMODELS_DIR ?= $(CURDIR)/01_metamodels
MODEL_DIR ?= $(CURDIR)/02_model
OUT_DIR ?= build/site
export USECASE_MODEL_ROOT := $(MODEL_DIR)

.PHONY: setup validate build

setup: .cache/plantuml.jar
	python3 -m venv .venv
	.venv/bin/python -m pip install -e ./external/xtext-build-tool
	mvn --batch-mode -f external/xtext-build-tool/tools/ocl-bridge/pom.xml -Dmaven.compiler.source=17 -Dmaven.compiler.target=17 package

validate: setup
	.venv/bin/ramde --metamodel-dir "$(METAMODELS_DIR)" check "$(MODEL_DIR)"

build: validate
	.venv/bin/ramde health
	dot -V
	.venv/bin/ramde --metamodel-dir "$(METAMODELS_DIR)" build "$(MODEL_DIR)" --out "$(OUT_DIR)" --links none --output diagram --output pdf --output srs
	cp .github/pages/index.html "$(OUT_DIR)/index.html"
	touch "$(OUT_DIR)/.nojekyll"

.cache/plantuml.jar:
	mkdir -p .cache
	curl --fail --location --retry 3 --output $@.tmp https://github.com/plantuml/plantuml/releases/download/v1.2026.8/plantuml-1.2026.8.jar
	mv $@.tmp $@
