#!/bin/bash

export PYTHONPATH=.

# Load MAPILLARY_TOKEN from .env (same folder as run.sh)
set -a
source .env
set +a

# Check if MAPILLARY_TOKEN is set
if [ -z "${MAPILLARY_TOKEN}" ]; then
    echo "MAPILLARY_TOKEN is empty. Add MAPILLARY_TOKEN=... to .env"
    exit 1
fi

# Check if DATAPATH is set
if [ -z "${DATAPATH}" ]; then
    echo "DATAPATH is empty. Add DATAPATH=... to .env"
    exit 1
fi

# Check if BBOX is set
if [ -z "${BBOX}" ]; then
    echo "BBOX is empty. Add BBOX=... to .env"
    exit 1
fi

# Check if USERNAME is set
if [ -z "${USERNAME}" ]; then
    echo "USERNAME is empty. Add USERNAME=... to .env"
    exit 1
fi

mapillary-download \
    --token "${MAPILLARY_TOKEN}" \
    --corners "${BBOX}" \
    --username "${USERNAME}" \
    --limit 10 \
    --output "${DATAPATH}/new_mapillary_data_"