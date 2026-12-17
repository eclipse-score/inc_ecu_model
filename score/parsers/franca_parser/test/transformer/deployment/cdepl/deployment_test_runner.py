# *******************************************************************************
# Copyright (c) 2026 Contributors to the Eclipse Foundation
#
# See the NOTICE file(s) distributed with this work for additional
# information regarding copyright ownership.
#
# This program and the accompanying materials are made available under the
# terms of the Apache License Version 2.0 which is available at
# https://www.apache.org/licenses/LICENSE-2.0
#
# SPDX-License-Identifier: Apache-2.0
# *******************************************************************************

"""Run the retained original CDEPL and PDU deployment tests."""

import sys
from pathlib import Path

import pytest

if __name__ == "__main__":
    directory = Path(__file__).parent
    suites = (
        "bus_deployment",
        "device",
        "frame_deployment",
        "partial_network",
        "pdu_deployment",
        "pdu_migration_deployment",
        "pdu_specific_service_deployment",
        "realization_deployment",
        "service_deployment",
        "signal_deployment",
    )
    arguments = [str(directory / suite) for suite in suites]
    sys.exit(pytest.main([*arguments, "--import-mode=importlib", "-q", *sys.argv[1:]]))
