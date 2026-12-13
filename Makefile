PY ?= python3

.PHONY: all validation results figures atlas serve

all: validation results figures atlas

validation:
	$(PY) analysis/validation.py

results:
	$(PY) analysis/results.py
	$(PY) analysis/correction.py

figures: results
	$(PY) analysis/figures.py

atlas: validation results
	$(PY) analysis/build_atlas.py

serve:
	$(PY) -m http.server -d docs 8000
