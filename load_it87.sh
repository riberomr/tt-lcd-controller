#!/bin/bash
# Helper script to load it87 driver for AORUS B450 ELITE
# This script is now simplified as the driver is managed by DKMS.

# 1. Load the module with specific hardware flags
# These flags are necessary for the it8686 chip on Gigabyte boards
modprobe it87 ignore_resource_conflict=1 force_id=0x8686

if [ $? -eq 0 ]; then
    echo "it87 driver loaded successfully via modprobe (DKMS managed)"
else
    echo "Error: Failed to load it87 driver. Ensure dkms status shows it as installed."
    exit 1
fi
