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
    name = "transformer_utils",
    srcs = ["transformer_utils.py"],
    visibility = ["//visibility:public"],
    deps = [
        "//score/ecu_model/data_types",
        "//score/parsers/franca_parser/model",
    ],
)

py_library(
    name = "transformer",
    srcs = [
        "__init__.py",
        "base_transformer.py",
        "cdepl_transformer.py",
        "fcdl_transformer.py",
        "fdepl_transformer.py",
        "fidl_transformer.py",
        "file_graph_transformer.py",
        "fsdl_transformer.py",
        "import_transformer.py",
        "pdu_cdepl_transformer.py",
    ] + glob(["resolver/**/*.py"]),
    visibility = [
        "//score/parsers/franca_parser:__pkg__",
        "//score/parsers/franca_parser:__subpackages__",
    ],
    deps = [
        ":transformer_utils",
        "//score/ecu_model:common",
        "//score/ecu_model:parsed_file_graph",
        "//score/ecu_model/communication",
        "//score/ecu_model/data_types",
        "//score/parsers/franca_parser:deployment_property_applier",
        "//score/parsers/franca_parser:ecu_model_builder",
        "//score/parsers/franca_parser/model",
        "@pypi//lark",
    ],
)
