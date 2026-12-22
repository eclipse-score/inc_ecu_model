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
    name = "device_deployment_test_data",
    srcs = [
        "test_data_device_depl.py",
    ],
    data = [":test_models"],
    imports = ["../."],
    visibility = [
        "//score/parsers/franca_parser/test:__subpackages__",
    ],
    deps = [
        "//score/parsers/franca_parser",
        "//score/parsers/franca_parser/model",
    ],
)

filegroup(
    name = "test_models",
    srcs = glob([
        "*.cdepl",
        "*.fdepl",
        "*.fcdl",
        "*.fidl",
        "*.fsdl",
    ]),
    visibility = [
        "//score/parsers/franca_parser/test:__subpackages__",
    ],
)
