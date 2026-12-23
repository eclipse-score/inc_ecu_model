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
    name = "cdepl_transformer_test",
    srcs = ["cdepl_transformer_test.py"],
    data = ["//score/parsers/franca_parser/test/transformer/deployment/cdepl/partial_network/test_data:test_models"],
    main = "cdepl_transformer_test.py",
    deps = [
        "//score/parsers/franca_parser",
        "//score/parsers/franca_parser/test:input_groups",
    ],
)

test_suite(
    name = "deployment_test",
    tests = [
        "//score/parsers/franca_parser/test/transformer/deployment/cdepl/bus_deployment:test_bus_depl_transformer",
        "//score/parsers/franca_parser/test/transformer/deployment/cdepl/device:test_transformer_device_depl",
        "//score/parsers/franca_parser/test/transformer/deployment/cdepl/frame_deployment:test_frame_depl_transformer",
        "//score/parsers/franca_parser/test/transformer/deployment/cdepl/partial_network:test_partial_net_transformer",
        "//score/parsers/franca_parser/test/transformer/deployment/cdepl/pdu_deployment:test_pdu_depl_transformer",
        "//score/parsers/franca_parser/test/transformer/deployment/cdepl/pdu_deployment:test_pdu_triggering_depl_transformer",
        "//score/parsers/franca_parser/test/transformer/deployment/cdepl/pdu_migration_deployment:test_pdu_device_depl",
        "//score/parsers/franca_parser/test/transformer/deployment/cdepl/pdu_specific_service_deployment:test_pdu_specific_svc_depl_transformer",
        "//score/parsers/franca_parser/test/transformer/deployment/cdepl/realization_deployment:test_realization_deployment_transformer",
        "//score/parsers/franca_parser/test/transformer/deployment/cdepl/service_deployment:cdepl_service_deployment_transformer_test",
        "//score/parsers/franca_parser/test/transformer/deployment/cdepl/signal_deployment:test_signal_depl_transformer",
    ],
)
