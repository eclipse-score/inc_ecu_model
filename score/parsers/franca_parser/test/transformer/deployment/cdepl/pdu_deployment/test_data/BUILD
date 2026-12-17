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
    name = "test_data",
    srcs = [
        "pdu_depl_transformer_data.py",
        "pdu_triggering_depl_transformer_data.py",
    ],
    data = [":test_models"],
    imports = ["../."],
    visibility = ["//score/parsers/franca_parser/test:__subpackages__"],
    deps = [
        "//score/parsers/franca_parser",
        "//score/parsers/franca_parser/model",
        "@pypi//lark",
    ],
)

filegroup(
    name = "test_models",
    srcs = [
        "Pdus_triggerings_pduTunnel.cdepl",
        "pdus_pduTunnel.cdepl",
    ],
    visibility = [
        "//score/parsers/franca_parser/test:__subpackages__",
    ],
)
