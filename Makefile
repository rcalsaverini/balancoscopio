ARDUINO_CLI ?= arduino-cli
FQBN ?= arduino:avr:nano:cpu=atmega328
PORT ?= /dev/cu.usbserial-10
FIRMWARE_DIR ?= firmware
HOST_CXX ?= c++
HOST_TEST_CXXFLAGS ?= -std=c++17 -Wall -Wextra -Werror -pedantic
HOST_TEST_DIR ?= .build
HOST_TEST_BIN := $(HOST_TEST_DIR)/firmware-tests

.PHONY: compile upload test-firmware

compile:
	$(ARDUINO_CLI) compile -b $(FQBN) $(FIRMWARE_DIR)

upload:
	$(ARDUINO_CLI) upload -p $(PORT) -b $(FQBN) $(FIRMWARE_DIR)

test-firmware: $(HOST_TEST_BIN)
	$(HOST_TEST_BIN)

$(HOST_TEST_BIN): tests/firmware/test_main.cpp firmware/acquisition_logic.h firmware/config.h firmware/protocol.h firmware/protocol.cpp
	mkdir -p $(HOST_TEST_DIR)
	$(HOST_CXX) $(HOST_TEST_CXXFLAGS) -DF_CPU=16000000UL -Ifirmware tests/firmware/test_main.cpp firmware/protocol.cpp -o $@
