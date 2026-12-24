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

"""Architecture deployment targets retain the legacy registry semantics."""

import unittest

from score.parsers.franca_parser.deployment_property_applier import DeploymentPropertyApplier
from score.parsers.franca_parser.model.franca_file import SpecFlags
from score.parsers.franca_parser.test.depl_registry.test_data.architecture_deployment_test_data import (
    adapter_deployment_with_endpoint_group,
    adapter_deployment_with_endpoints,
    architecture_deployments,
    device_deployment_missing_required_property,
    diagnostic_service_deployment,
    port_deployments_with_event_groups,
    service_deployment_with_ports,
)


class ArchitectureDeploymentPropertyApplierTest(unittest.TestCase):
    def test_endpoint_group_properties_merge_before_endpoint_properties(self) -> None:
        deployment = adapter_deployment_with_endpoint_group()
        applier = DeploymentPropertyApplier()
        with self.assertLogs(level="WARNING"):
            applier.apply(deployment)
        for name, value in (("First", 1), ("Second", 4)):
            self.assertEqual(
                applier.properties_for((deployment.target.uid, "deployment.Adapter.Network", name)),
                {"Value": value, "GroupValue": 5, "Default": 7},
            )
        self.assertEqual(
            applier.properties_for((deployment.target.uid, "deployment.Adapter.Network")),
            {"Value": 1, "Default": 7},
        )

    def test_endpoint_group_parameters_are_validated_with_group_specification(self) -> None:
        deployment = adapter_deployment_with_endpoint_group()
        group = deployment.network_endpoints[0].application_endpoints[0].aep_group
        del group.specification.hosts["aep_groups"]["GroupValue"]
        with self.assertRaisesRegex(ValueError, "No applicable declaration found for parameter GroupValue"):
            DeploymentPropertyApplier().apply(deployment)

    def test_endpoint_properties_and_someip_port_associations(self) -> None:
        deployment = adapter_deployment_with_endpoints()
        applier = DeploymentPropertyApplier()
        applier.apply(deployment)
        adapter = deployment.target
        network = deployment.network_endpoints[0]
        first, second = network.application_endpoints
        self.assertEqual(
            applier.properties_for((adapter.uid, "deployment.Adapter.Network")), {"Value": 1, "Default": 7}
        )
        for application, value in ((first, 2), (second, 4)):
            self.assertEqual(
                applier.properties_for((adapter.uid, "deployment.Adapter.Network", application.name.as_str)),
                {"Value": value, "Default": 7},
            )
        self.assertEqual(applier.properties_for("design.Service.Port"), {"Value": 3, "Default": 7})
        self.assertEqual(
            applier.adapter_port_endpoints_map[(adapter.uid, "design.Service.Port")],
            [(network, first), (network, second)],
        )
        self.assertEqual(first.bindings[0].port.target.spec_flags, SpecFlags.SOMEIP_SPEC)

    def test_endpoint_required_property_is_checked(self) -> None:
        deployment = adapter_deployment_with_endpoints()
        deployment.network_endpoints[0].application_endpoints[0].parameter_set.clear()
        with self.assertRaisesRegex(ValueError, "Required deployment property Value is not set"):
            DeploymentPropertyApplier().apply(deployment)

    def test_architecture_hosts_use_order_defaults_and_target_fqns(self) -> None:
        for host, fqn, deployment in architecture_deployments():
            with self.subTest(host=host):
                applier = DeploymentPropertyApplier()
                with self.assertLogs(level="WARNING"):
                    applier.apply(deployment)
                self.assertEqual(applier.properties_for(fqn), {"Marker": 2, "Default": 7})
                self.assertEqual(deployment.target.explicit_deployment_properties, {"Marker"})

    def test_architecture_required_property_is_checked(self) -> None:
        with self.assertRaisesRegex(ValueError, "Required deployment property Required is not set"):
            DeploymentPropertyApplier().apply(device_deployment_missing_required_property())

    def test_port_properties_and_event_group_reference_parameters(self) -> None:
        for deployment in port_deployments_with_event_groups():
            with self.subTest(port=deployment.target.name.as_str):
                applier = DeploymentPropertyApplier()
                with self.assertLogs(level="WARNING"):
                    applier.apply(deployment, deployment.specification)
                self.assertEqual(
                    applier.properties_for(f"Service.{deployment.target.name.as_str}"),
                    {
                        "PortValue": 3,
                        "event_groups#ipc": {
                            "First": {"ReferenceValue": 2, "Default": 7},
                            "Second": {"ReferenceValue": 1, "Default": 7},
                        },
                    },
                )

    def test_port_event_group_reference_required_property_is_checked(self) -> None:
        for deployment in port_deployments_with_event_groups():
            with self.subTest(port=deployment.target.name.as_str):
                deployment.event_group_refs[0].parameter_set.clear()
                with self.assertRaisesRegex(ValueError, "Required deployment property ReferenceValue is not set"):
                    DeploymentPropertyApplier().apply(deployment, deployment.specification)

    def test_diagnostic_deployments_and_port_associations(self) -> None:
        deployment = diagnostic_service_deployment()
        applier = DeploymentPropertyApplier()
        applier.apply(deployment)
        applier.apply_interface_deployments()
        for name, value in (("event_depl", 1), ("monitor_depl", 2)):
            with self.subTest(specification=name):
                properties = {"Value": value, "Default": 7}
                self.assertEqual(applier.properties_for(f"deployment.{name}"), properties)
                self.assertEqual(
                    applier.diag_used_interface_parameter_set_map[f"deployment.Service.{name}"], properties
                )
        self.assertFalse(applier.has_properties("design.Diagnostic"))
        self.assertEqual(applier.interface_bindings, {})
        for port, flag in zip(deployment.port_deployments, (SpecFlags.DIAG_EVENT_SPEC, SpecFlags.DIAG_MONITOR_SPEC)):
            self.assertEqual(port.target.spec_flags, flag | SpecFlags.DIAG_GENERAL_SPEC)

    def test_service_deployment_index_and_extended_port_owners(self) -> None:
        deployment = service_deployment_with_ports()
        applier = DeploymentPropertyApplier()
        applier.apply(deployment)
        self.assertEqual(list(applier.svc_depls_map), ["deployment.Base", "deployment.Final"])
        self.assertIs(applier.svc_depls_map["deployment.Final"], deployment)
        self.assertIs(deployment.port_deployments[0].target.container, deployment.target)
        self.assertIs(deployment.port_deployments[1].target.container, deployment.target)
        self.assertIsNone(deployment.port_deployments[2].target.container)
        self.assertNotIn("design.Service", applier.svc_depls_map)
        self.assertEqual(
            deployment.port_deployments[0].target.spec_flags, SpecFlags.PERSISTENCY_SPEC | SpecFlags.IPC_SPEC
        )
        self.assertEqual(deployment.port_deployments[1].target.spec_flags, SpecFlags(0))
        self.assertEqual(deployment.port_deployments[2].target.spec_flags, SpecFlags(0))
        self.assertEqual(
            deployment.port_deployments[3].target.spec_flags, SpecFlags.DIAG_EVENT_SPEC | SpecFlags.DIAG_GENERAL_SPEC
        )
        self.assertEqual(deployment.port_deployments[4].target.spec_flags, SpecFlags(0))


if __name__ == "__main__":
    unittest.main()
