.PHONY: init reset server start-web test lint demo-success demo-fail

PYTHON ?= python
SERVER_HOST ?= 127.0.0.1
SERVER_PORT ?= 8000

init:
	$(PYTHON) scripts/init_demo_data.py

reset:
	$(PYTHON) scripts/reset_device.py

server:
	$(PYTHON) -m uvicorn server.app.main:app --host $(SERVER_HOST) --port $(SERVER_PORT) --reload

start-web:
	$(PYTHON) scripts/start_web.py

test:
	$(PYTHON) -m pytest

lint:
	$(PYTHON) -m compileall server client scripts tests

demo-success:
	bash scripts/demo_success.sh

demo-fail:
	bash scripts/demo_fail_rollback.sh
