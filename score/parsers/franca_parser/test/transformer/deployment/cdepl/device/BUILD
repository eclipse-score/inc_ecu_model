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

load("@rules_python//python:defs.bzl", "py_test")

py_test(
    name = "test_transformer_device_depl",
    srcs = [
        "test_transformer_device_depl.py",
    ],
    data = [],
    imports = ["../."],
    tags = ["unit"],
    deps = [
        "//score/parsers/franca_parser/model",
        "//score/parsers/franca_parser/test/transformer/deployment/cdepl/device/test_data:device_deployment_test_data",
        "//score/parsers/franca_parser/transformer",
        "@pypi//pytest",
    ],
)
