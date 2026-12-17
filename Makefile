.PHONY: verify test demo optimize chaos scale openapi hw serve

verify:
	python scripts/check_layer_boundaries.py
	python scripts/export_openapi.py --check
	python -m pytest tests -v

test:
	python -m pytest tests -q

demo:
	python cli/comatrix_cli.py demo

optimize:
	python cli/comatrix_cli.py optimize

chaos:
	python cli/comatrix_cli.py chaos

scale:
	python cli/comatrix_cli.py scale

openapi:
	python scripts/export_openapi.py

hw:
	python cli/comatrix_cli.py emit-hardware --out exports/hw_bundle

serve:
	python cli/comatrix_cli.py serve --port 8090
