#!/bin/bash
# Helper script to load it87 driver for AORUS B450 ELITE
# This script is designed to be run via sudo without a password.

KVER=$(uname -r)
MODULE_PATH="/usr/lib/modules/$KVER/kernel/drivers/hwmon/it87.ko"
# Use TT_IT87_DRIVER_PATH if set, otherwise default to a relative path
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
SOURCE_PATH="${TT_IT87_DRIVER_PATH:-$DIR/it87/it87.ko}"

if [ ! -f "$SOURCE_PATH" ]; then
    echo "Error: Driver not found in $SOURCE_PATH"
    exit 1
fi

# 1. Copy the module to the kernel tree
cp "$SOURCE_PATH" "$MODULE_PATH"

# 2. Remove compressed version if it exists (avoids conflicts)
rm -f "$MODULE_PATH.zst"

# 3. Update module dependencies
depmod -a

# 4. Filter and load the module with specific hardware flags
modprobe it87 ignore_resource_conflict=1 force_id=0x8686

echo "it87 driver loaded successfully for kernel $KVER"
