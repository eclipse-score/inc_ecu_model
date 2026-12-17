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
    name = "realization_deployment_test_data",
    srcs = [
        "realization_deployment_test_data.py",
    ],
    data = [],
    imports = ["../."],
    visibility = [
        "//score/parsers/franca_parser/test:__subpackages__",
    ],
    deps = [
        "//score/parsers/franca_parser/model",
    ],
)

filegroup(
    name = "test_models",
    srcs = [
        "blackbox_service_test.cdepl",
        "device_component_test.fcdl",
        "invalid_realization_depl.cdepl",
        "realization_depl_with_fqn_test.cdepl",
        "realization_depl_with_uqn_test.cdepl",
        "realization_model_test.fcdl",
    ],
)
