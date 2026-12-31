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

load("@rules_python//python:defs.bzl", "py_binary", "py_library")

package(default_visibility = ["//visibility:public"])

filegroup(
    name = "fidl_grammar_files",
    srcs = [
        "grammar/franca_com.lark",
        "grammar/franca_fidl.lark",
    ],
    visibility = ["//score/parsers/franca_parser:__subpackages__"],
)

py_library(
    name = "ecu_model_builder",
    srcs = [
        "ecu_model_builder.py",
    ],
    visibility = [
        "//score/parsers/franca_parser:__pkg__",
        "//score/parsers/franca_parser:__subpackages__",
    ],
    deps = [
        ":deployment_property_applier",
        "//score/ecu_model",
        "//score/ecu_model/architecture",
        "//score/ecu_model/communication",
        "//score/ecu_model/data_types",
        "//score/parsers/franca_parser/model",
    ],
)

py_library(
    name = "deployment_property_applier",
    srcs = ["deployment_property_applier.py"],
    visibility = [
        "//score/parsers/franca_parser:__pkg__",
        "//score/parsers/franca_parser:__subpackages__",
    ],
    deps = [
        "//score/ecu_model",
        "//score/ecu_model/communication",
        "//score/ecu_model/data_types",
        "//score/parsers/franca_parser/model",
    ],
)

py_library(
    name = "franca_parser",
    srcs = [
        "__init__.py",
        "parser.py",
    ],
    data = glob(["grammar/*.lark"]),
    visibility = ["//score/parsers/franca_parser:__subpackages__"],
    deps = [
        "//score/parsers/franca_parser/model",
        "//score/parsers/franca_parser/preprocessor",
        "//score/parsers/franca_parser/transformer",
        "@pypi//lark",
    ],
)

py_binary(
    name = "franca_model_parser_runner",
    srcs = ["franca_model_parser_runner.py"],
    main = "franca_model_parser_runner.py",
    visibility = ["//score/parsers/franca_parser:__subpackages__"],
    deps = [
        ":franca_parser",
        "//score/ecu_model",
        "//score/ecu_model:parsed_file_graph",
    ],
)
