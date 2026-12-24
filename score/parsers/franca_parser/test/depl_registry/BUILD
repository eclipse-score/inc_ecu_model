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
    name = "pdu_deployment_property_applier_test",
    srcs = [
        "pdu_deployment_property_applier_test.py",
        "test_data/pdu_deployment_test_data.py",
    ],
    deps = ["//score/parsers/franca_parser"],
)

py_test(
    name = "architecture_deployment_property_applier_test",
    srcs = [
        "architecture_deployment_property_applier_test.py",
        "test_data/architecture_deployment_test_data.py",
    ],
    deps = ["//score/parsers/franca_parser"],
)

filegroup(
    name = "test_data",
    srcs = glob([
        "test_data/**/*.fdepl",
        "test_data/**/*.fidl",
    ]),
)

py_test(
    name = "datatype_deployment_property_applier_test",
    srcs = ["datatype_deployment_property_applier_test.py"],
    data = [
        ":test_data",
        "//score/parsers/franca_parser/test/spec_files:someip",
    ],
    deps = [
        "//score/parsers/franca_parser",
        "//score/parsers/franca_parser/test:input_groups",
    ],
)

py_test(
    name = "interface_deployment_property_applier_test",
    srcs = ["interface_deployment_property_applier_test.py"],
    data = [":test_data"],
    deps = [
        "//score/parsers/franca_parser",
        "//score/parsers/franca_parser/test:input_groups",
    ],
)
