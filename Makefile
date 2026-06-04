PORT = /dev/ttyACM0
BUILD_DIR = out
SRC_DIR = src

# Files to compile from src/ to out/
SRC_FILES = $(wildcard $(SRC_DIR)/*.py)
MPY_FILES = $(patsubst $(SRC_DIR)/%.py, $(BUILD_DIR)/%.mpy, $(SRC_FILES))

# Static assets 
STATIC_FILES = images.json imagetest.json config.json main.py 
STATIC_DIRS = lib binaries

.PHONY: all compile upload clean test image gif


all: compile upload
	mpremote reset

test: compile upload
	mpremote run main.py

# Rule to compile src/*.py to out/*.mpy
$(BUILD_DIR)/%.mpy: $(SRC_DIR)/%.py
	@mkdir -p $(BUILD_DIR)
	mpy-cross -march=armv6m $< -o $@

compile: $(MPY_FILES)

upload: compile
	@echo "Connecting to board on $(PORT)..."
	@# 1. Upload compiled .mpy files from out/ directly to root filesystem
	@for file in $(MPY_FILES); do \
		mpremote cp $$file :$$(basename $$file); \
	done
	@# 2. Upload static files to root filesystem
	@for file in $(STATIC_FILES); do \
		if [ -f $$file ]; then \
			mpremote cp $$file :$$file; \
		fi; \
	done
	@# 3. Upload entire folders to root filesystem (mpremote cp -r copies the dir)
	@for dir in $(STATIC_DIRS); do \
		if [ -d $$dir ]; then \
			mpremote cp -r $$dir :; \
		fi; \
	done
	@echo "Upload complete!"

clean:
	rm -rf $(BUILD_DIR)

ifneq ($(filter $(firstword $(MAKECMDGOALS)),image gif),)
  # Isolate all words after 'run'
  RUN_ARGS := $(wordlist 2,$(words $(MAKECMDGOALS)),$(MAKECMDGOALS))
  # Turn those extra words into do-nothing targets
  $(eval $(RUN_ARGS):;@:)
endif

image:
	python3 scripts/img.py ${RUN_ARGS}

gif:
	python3 scripts/gif.py ${RUN_ARGS}