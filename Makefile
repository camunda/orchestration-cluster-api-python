.PHONY: install generate clean test itest itest-only docs-api docs-md docs-link-check bundle-spec typecheck-examples clean-docs preview-docs sync-readme sync-readme-check check api-compat smoke-wheel

# Git ref/branch/tag/SHA in https://github.com/camunda/camunda.git to fetch the OpenAPI spec from.
# Override like: `make generate SPEC_REF=45369-fix-spec`
SPEC_REF ?= stable/8.9 # main

BUNDLED_SPEC = external-spec/bundled/rest-api.bundle.json

install:
	mkdir -p generated
	uv sync
	bash scripts/setup-hooks.sh

# Fetch & bundle the upstream OpenAPI spec using camunda-schema-bundler.
# Produces external-spec/bundled/rest-api.bundle.json + spec-metadata.json
bundle-spec:
	SPEC_REF=$(SPEC_REF) bash scripts/bundle-spec.sh

# Generate using the pre-bundled spec from camunda-schema-bundler
generate: clean install bundle-spec
	uv run generate.py --generator openapi-python-client --config generator-config-python-client.yaml --skip-tests --bundled-spec $(BUNDLED_SPEC)
	uv run ruff format generated/
	uv run ruff check generated/ --fix
	uv run pyright
	uv run pyright examples/
	uv run pytest -q tests/acceptance
	uv run python scripts/sync-readme-snippets.py --check
	uv run scripts/generate_config_reference.py

# Generate using already-bundled spec (skip fetch, fast local iteration)
generate-local: clean install
	uv run generate.py --generator openapi-python-client --config generator-config-python-client.yaml --skip-tests --bundled-spec $(BUNDLED_SPEC)
	uv run ruff format generated/
	uv run ruff check generated/ --fix
	uv run pyright
	uv run pyright examples/
	uv run pytest -q tests/acceptance
	uv run python scripts/sync-readme-snippets.py --check
	uv run scripts/generate_config_reference.py

clean:
	rm -rf generated

clean_spec:
	rm -rf .openapi-cache external-spec

# Not `itest: generate itest-only`: sibling prerequisites may run concurrently under make -j.
itest: generate
	$(MAKE) itest-only

# Integration tests against the SDK already in generated/ (CI: the generated-sdk artifact,
# so legs on Python 3.10, where the generator can't run, test the same output; #384).
itest-only:
	uv sync --group itest
	CAMUNDA_INTEGRATION=1 uv run pytest -q tests/integration

test:
	uv run pytest -q tests/acceptance

# Build the wheel and smoke-test it as a user installs it: clean venv on the wheel's
# Requires-Python floor and the newest Python in the CI matrix (#389). CI and the release
# gate run the same.
smoke-wheel:
	# setuptools never prunes build/: a stale module there would be packaged into the wheel.
	rm -rf build dist-smoke
	uv build --quiet --wheel --out-dir dist-smoke
	# Nor may this build's staging leak into the wheel a release builds next, or into pyright.
	rm -rf build
	bash scripts/smoke-test-wheel.sh dist-smoke/*.whl

lint:
	uv run ruff check .

typecheck:
	uv run pyright

# Compare the public API of generated/ with the newest published MAJOR.x.y release.
# Usage: make api-compat MAJOR=10   (exit 1 lists breaking changes)
api-compat:
	@test -n "$(MAJOR)" || { echo "usage: make api-compat MAJOR=<N>"; exit 2; }
	uv run python scripts/api_compat.py --baseline-major $(MAJOR)

check: lint typecheck

typecheck-examples:
	uv run pyright examples/

docs-api:
	rm -rf public
	# Build HTML for GitHub Pages preview
	PYTHONPATH=./generated uv run sphinx-build -M html docs-sphinx public
	touch ./public/html/.nojekyll
	# Build multi-page Markdown for Docusaurus integration
	PYTHONPATH=./generated uv run sphinx-build -M markdown docs-sphinx public
	# Post-process all markdown files for Docusaurus compatibility
	uv run python scripts/postprocess_markdown.py ./public/markdown/
	# Move API reference files into python-sdk/api-reference subdirectory
	mkdir -p public/markdown/python-sdk/api-reference
	mv public/markdown/*.md public/markdown/python-sdk/api-reference/
	# Generate landing page (sibling of python-sdk/) + section pages (inside python-sdk/)
	uv run python scripts/generate_landing_page.py
	# Copy markdown into HTML folder for GitHub Pages access at /markdown/
	cp -R ./public/markdown ./public/html/markdown
	@echo "HTML docs:  ./public/html  (GitHub Pages root)"
	@echo "Markdown:   ./public/html/markdown  (GitHub Pages /markdown/)"

# Generate only the Docusaurus-ready markdown (no HTML, used by CI sync)
docs-md:
	rm -rf public/markdown
	PYTHONPATH=./generated uv run sphinx-build -M markdown docs-sphinx public
	uv run python scripts/postprocess_markdown.py ./public/markdown/
	mkdir -p public/markdown/python-sdk/api-reference
	mv public/markdown/*.md public/markdown/python-sdk/api-reference/
	uv run python scripts/generate_landing_page.py --validate-links
	@echo "Markdown docs: ./public/markdown/"

# Validate that generated docs contain no broken links (fast, no Sphinx needed)
docs-link-check:
	uv run python scripts/generate_landing_page.py --output-dir public/markdown-check --validate-links
	rm -rf public/markdown-check


config-reference:
	uv run scripts/generate_config_reference.py

config-reference-check:
	uv run scripts/generate_config_reference.py --check

sync-readme:
	uv run python scripts/sync-readme-snippets.py

sync-readme-check:
	uv run python scripts/sync-readme-snippets.py --check

clean-docs:
	rm -rf ./public

preview-docs: clean-docs docs-api
	@echo "Serving HTML docs at http://localhost:8080..."
	python3 -m http.server 8080 --directory public/html
