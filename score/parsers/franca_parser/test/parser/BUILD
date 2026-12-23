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

load("@rules_python//python:defs.bzl", "py_binary", "py_test")
load("//score/parsers/franca_parser:franca_parser.bzl", "franca_parse")
load("//score/parsers/runner:parsers.bzl", "load_and_merge")
load(":manifest_test.bzl", "manifest_test", "parser_arguments_test")

franca_parse(
    name = "fidl_integration_model",
    srcs = [":mixed_registry_sources"],
    deps = [":mixed_registry_dependencies"],
)

franca_parse(
    name = "fidl_design_model",
    srcs = ["//score/parsers/franca_parser/test/parser/test_data:registry_integration/common.fidl"],
    interface_design_only = True,
)

franca_parse(
    name = "depl_without_design_model",
    testonly = True,
    srcs = ["//score/parsers/franca_parser/test/parser/test_data:registry_integration/interfaces.fdepl"],
    interface_depl_only = True,
    tags = ["manual"],
)

franca_parse(
    name = "design_with_unexpected_pickle",
    testonly = True,
    srcs = ["//score/parsers/franca_parser/test/parser/test_data:registry_integration/common.fidl"],
    interface_design_only = True,
    model_pickles = [":fidl_design_model"],
    tags = ["manual"],
)

parser_arguments_test(
    name = "depl_without_design_arguments_test",
    interface_depl_only = True,
    target_under_test = ":depl_without_design_model",
)

parser_arguments_test(
    name = "design_with_unexpected_pickle_arguments_test",
    expected_pickle = "fidl_design_model.pkl",
    interface_design_only = True,
    target_under_test = ":design_with_unexpected_pickle",
)

filegroup(
    name = "mixed_registry_sources",
    srcs = [
        "//score/parsers/franca_parser/test/parser/test_data:registry_integration/interfaces.fdepl",
        "//score/parsers/franca_parser/test/parser/test_data:registry_integration/service.fidl",
    ],
)

filegroup(
    name = "mixed_registry_dependencies",
    srcs = [
        "//score/parsers/franca_parser/test/parser/test_data:registry_integration/common.fidl",
        "//score/parsers/franca_parser/test/parser/test_data:registry_integration/events.fidl",
        "//score/parsers/franca_parser/test/parser/test_data:registry_integration/interfaces.fdepl",
    ],
)

genrule(
    name = "non_selected_test_files",
    testonly = True,
    outs = [
        "ignored.fcdl",
        "ignored.fsdl",
    ],
    cmd = "echo 'Non-selected files must not be built' >&2; exit 1",
    tags = ["manual"],
)

filegroup(
    name = "mixed_future_dependencies",
    testonly = True,
    srcs = [
        ":ignored.fsdl",
        ":mixed_registry_dependencies",
    ],
    tags = ["manual"],
)

franca_parse(
    name = "mixed_design_model",
    testonly = True,
    srcs = [
        ":ignored.fcdl",
        ":mixed_registry_sources",
    ],
    interface_design_only = True,
    deps = [":mixed_future_dependencies"],
)

franca_parse(
    name = "mixed_deployment_model",
    testonly = True,
    srcs = [
        ":ignored.fcdl",
        ":mixed_registry_sources",
    ],
    interface_depl_only = True,
    model_pickles = [":mixed_design_model"],
    deps = [":mixed_future_dependencies"],
)

manifest_test(
    name = "design_manifest_test",
    expected_deps = [
        "common.fidl",
        "events.fidl",
    ],
    expected_srcs = ["service.fidl"],
    target_under_test = ":mixed_design_model",
)

manifest_test(
    name = "deployment_manifest_test",
    expected_deps = ["interfaces.fdepl"],
    expected_srcs = ["interfaces.fdepl"],
    target_under_test = ":mixed_deployment_model",
)

manifest_test(
    name = "default_manifest_test",
    expected_deps = [
        "common.fidl",
        "events.fidl",
        "interfaces.fdepl",
    ],
    expected_srcs = [
        "interfaces.fdepl",
        "service.fidl",
    ],
    target_under_test = ":fidl_integration_model",
)

load_and_merge(
    name = "fidl_design_merged",
    out = "fidl_design_merged.pkl",
    parsers = [":fidl_design_model"],
    txt_out = "fidl_design_merged.json",
)

py_test(
    name = "design_dump_test",
    srcs = ["design_dump_test.py"],
    data = [
        ":fidl_design_merged",
        ":fidl_design_model",
        ":mixed_deployment_model",
        ":mixed_design_model",
    ],
    legacy_create_init = False,
    deps = [
        "//score/ecu_model",
        "//score/ecu_model:parsed_file_graph",
        "//score/parsers/franca_parser/model",
    ],
)

py_binary(
    name = "dump_fidl_integration_model",
    srcs = ["fidl_registry_integration_test.py"],
    main = "fidl_registry_integration_test.py",
    deps = [
        "//score/ecu_model",
        "//score/ecu_model/communication",
        "//score/ecu_model/data_types",
        "@pypi//pydantic",
    ],
)

genrule(
    name = "fidl_integration_model_json",
    srcs = [":fidl_integration_model"],
    outs = ["fidl_integration_model.json"],
    cmd = "$(location :dump_fidl_integration_model) --pickle $(location :fidl_integration_model) --json $@",
    tools = [":dump_fidl_integration_model"],
)

py_test(
    name = "fidl_registry_integration_test",
    srcs = ["fidl_registry_integration_test.py"],
    data = [
        ":fidl_integration_model",
        ":fidl_integration_model_json",
    ],
    deps = [
        "//score/ecu_model",
        "//score/ecu_model/communication",
        "//score/ecu_model/data_types",
        "@pypi//pydantic",
    ],
)

py_test(
    name = "interface_model_test",
    srcs = ["interface_model_test.py"],
    deps = [
        "//score/parsers/franca_parser",
        "//score/parsers/franca_parser:franca_model_parser_runner",
        "//score/parsers/franca_parser/test:input_groups",
        "@pypi//lark",
    ],
)

py_test(
    name = "franca_parser_test",
    srcs = ["franca_parser_test.py"],
    data = ["//score/parsers/franca_parser/test/parser/test_data:fidl_files"],
    deps = [
        "//score/parsers/franca_parser",
        "//score/parsers/franca_parser:deployment_property_applier",
        "//score/parsers/franca_parser/model",
        "//score/parsers/franca_parser/test:input_groups",
        "//score/parsers/franca_parser/transformer",
        "@pypi//lark",
    ],
)

py_test(
    name = "design_only_test",
    srcs = ["design_only_test.py"],
    deps = [
        "//score/ecu_model",
        "//score/ecu_model:parsed_file_graph",
        "//score/parsers/franca_parser",
        "//score/parsers/franca_parser:franca_model_parser_runner",
        "//score/parsers/franca_parser/model",
        "//score/parsers/franca_parser/test:input_groups",
        "//score/parsers/franca_parser/transformer",
        "//score/parsers/runner:load_and_merge",
    ],
)
