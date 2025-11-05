PYTHON ?= python3
VENV ?= .venv
PIP := $(VENV)/bin/pip
PYTHON_BIN := $(VENV)/bin/python

.PHONY: setup install-deps run test lint build docker-run demo-videos clean

setup: $(VENV)/bin/activate install-deps

$(VENV)/bin/activate:
	$(PYTHON) -m venv $(VENV)

install-deps:
	$(PYTHON_BIN) -m pip install --upgrade pip
	$(PIP) install -r requirements.txt
	$(PIP) install -r requirements-dev.txt

run:
	$(PYTHON_BIN) -m edge_vision --config config/default.yaml

test:
	$(PYTHON_BIN) -m pytest -v

lint:
	$(PYTHON_BIN) -m black --check src tests
	$(PYTHON_BIN) -m flake8 src tests

build:
	docker build -t edge-vision:latest .

docker-run:
	docker run --rm \
		--device /dev/video0:/dev/video0 \
		--env DISPLAY=$$DISPLAY \
		--privileged \
		edge-vision:latest

demo-videos:
    mkdir -p data/source_videos
    curl -L -o data/source_videos/face-demographics-walking.mp4 https://raw.githubusercontent.com/intel-iot-devkit/sample-videos/master/face-demographics-walking.mp4
    curl -L -o data/source_videos/person-bicycle-car-detection.mp4 https://raw.githubusercontent.com/intel-iot-devkit/sample-videos/master/person-bicycle-car-detection.mp4
    curl -L -o data/source_videos/big-buck-bunny.mp4 https://storage.googleapis.com/gtv-videos-bucket/sample/BigBuckBunny.mp4
    PYTHONPATH=src $(PYTHON_BIN) scripts/generate_sample_clips.py

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
