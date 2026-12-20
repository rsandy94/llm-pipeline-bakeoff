# Thin wrapper: every target calls tasks.py (which also works without make, e.g. on Windows).
PY ?= python
.PHONY: schemas test dryrun pilot full score analyze figures all check leakscan bundle
schemas test dryrun pilot full score analyze figures all check leakscan bundle:
	$(PY) tasks.py $@
