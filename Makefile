.DEFAULT_GOAL := validate

export PLANTUML_JAR := $(CURDIR)/.cache/plantuml.jar

.PHONY: setup validate build

setup: .cache/plantuml.jar
	python3 -m venv .venv
	.venv/bin/python -m pip install -e ./external/xtext-build-tool
	mvn --batch-mode -f external/xtext-build-tool/tools/ocl-bridge/pom.xml \
		-Dmaven.compiler.source=17 -Dmaven.compiler.target=17 package

validate: setup
	.venv/bin/ramde check 01_model 02_architecture

build: validate
	.venv/bin/ramde health
	dot -V
	.venv/bin/ramde build 01_model 02_architecture --out build/site --links none \
		--output diagram --output pdf --output srs
	cp .github/pages/index.html build/site/index.html
	touch build/site/.nojekyll

.cache/plantuml.jar:
	mkdir -p .cache
	curl --fail --location --retry 3 --output $@.tmp \
		https://github.com/plantuml/plantuml/releases/download/v1.2026.8/plantuml-1.2026.8.jar
	mv $@.tmp $@
