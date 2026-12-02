ARDUINO_CLI ?= arduino-cli
FQBN ?= arduino:avr:nano:cpu=atmega328
PORT ?= /dev/cu.usbserial-10
FIRMWARE_DIR ?= firmware

.PHONY: compile upload

compile:
	$(ARDUINO_CLI) compile -b $(FQBN) $(FIRMWARE_DIR)

upload:
	$(ARDUINO_CLI) upload -p $(PORT) -b $(FQBN) $(FIRMWARE_DIR)
