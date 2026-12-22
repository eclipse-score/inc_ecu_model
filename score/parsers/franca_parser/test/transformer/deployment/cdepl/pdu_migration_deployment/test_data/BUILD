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

load("@rules_python//python:defs.bzl", "py_library")

py_library(
    name = "pdu_device_depl_data",
    srcs = [
        "pdu_device_depl_data.py",
    ],
    data = [],
    imports = ["."],
    visibility = [
        "//score/parsers/franca_parser/test:__subpackages__",
    ],
    deps = [
        "//score/parsers/franca_parser/model",
        "//score/parsers/franca_parser/test/transformer/deployment/cdepl/pdu_specific_service_deployment/test_data",
    ],
)

filegroup(
    name = "test_models",
    srcs = [
        "pdu_device.cdepl",
        "pdu_spec.cdepl",
        "//score/parsers/franca_parser/test/spec_files:ipc",
        "//score/parsers/franca_parser/test/spec_files:someip",
    ],
    visibility = [
        "//score/parsers/franca_parser/test:__subpackages__",
    ],
)
