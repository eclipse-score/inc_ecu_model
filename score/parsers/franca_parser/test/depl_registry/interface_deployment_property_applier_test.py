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

"""Verify deployment model behavior and Franca reference-resolution integration."""

import unittest
from pathlib import Path

from score.ecu_model.common.version import Version
from score.ecu_model.communication.binding import NetworkKind
from score.ecu_model.communication.service_interface import Attribute, InterfaceDefinition, ServiceInterface
from score.ecu_model.data_types.common import DataTypeSource
from score.ecu_model.data_types.composite import DataTypeField
from score.ecu_model.data_types.identifier import Identifier, QualifiedName
from score.ecu_model.data_types.primitives import PrimitiveDataType
from score.ecu_model.data_types.struct import StructDataType
from score.ecu_model.model import ModelRegistry
from score.parsers.franca_parser.deployment_property_applier import DeploymentPropertyApplier
from score.parsers.franca_parser.ecu_model_builder import EcuModelBuilder
from score.parsers.franca_parser.model.fdepl.definition import DeploymentDefinition, DeploymentParameter
from score.parsers.franca_parser.model.fdepl.interface_deployment import (
    AttributeDeployment,
    EventGroup,
    InterfaceDeployment,
)
from score.parsers.franca_parser.model.fdepl.specification import (
    DeploymentPropertyType,
    DeploymentPropertyTypeReference,
    DeploymentSpecification,
    ParameterDeclaration,
    ParameterLiability,
    PropertyFlag,
)
from score.parsers.franca_parser.model.fdepl.type_collection_deployment import (
    FieldDeployment,
    StructDeployment,
    TypeCollectionDeployment,
)
from score.parsers.franca_parser.model.fidl.type_collection import TypeCollection
from score.parsers.franca_parser.test.input_groups import make_parser
from score.parsers.franca_parser.transformer.file_graph_transformer import FrancaFileGraphTransformer

TEST_DATA_DIRECTORY = Path(__file__).parent / "test_data"
INTERFACE_DATA_DIRECTORY = TEST_DATA_DIRECTORY / "interface"


class DeploymentPropertyApplierTest(unittest.TestCase):
    def setUp(self) -> None:
        ModelRegistry.elements.clear()

    def tearDown(self) -> None:
        ModelRegistry.elements.clear()

    def test_type_collection_defaults_are_applied(self) -> None:
        architecture, _, _ = self._specifications()
        payload = StructDataType(name=Identifier("Payload"), namespace="demo.Types", source_kind=DataTypeSource.FRANCA)
        collection = TypeCollection(
            name=Identifier("Types"), namespace=QualifiedName((Identifier("demo"),)), datatypes=[payload]
        )
        self._apply_and_build(
            TypeCollectionDeployment(
                target=collection,
                specification=architecture,
                deployment_elements=[StructDeployment(target=payload)],
            )
        )

        self.assertEqual(payload.deployment_properties, {"Marker": 10})

    def test_interface_local_datatypes_do_not_require_an_enabled_binding(self) -> None:
        architecture, _, _ = self._specifications()
        interface = self._interface()
        payload = StructDataType(name=Identifier("Payload"), namespace="demo.API", source_kind=DataTypeSource.FRANCA)
        interface.datatypes.append(payload)
        applier = self._apply_and_build(
            InterfaceDeployment(
                target=interface,
                specification=architecture,
                deployment_elements=[
                    StructDeployment(target=payload),
                    AttributeDeployment(target=interface.attributes[Identifier("status")]),
                    EventGroup(name=Identifier("Events")),
                ],
            )
        )

        self.assertEqual(interface.datatypes[0].deployment_properties, {"Marker": 10})
        for target_fqn in ("demo.API", "demo.API.status", "demo.API.event_groups.Events"):
            self.assertEqual(applier.properties_for(target_fqn), {"Marker": 10})
        self.assertFalse(
            any(isinstance(element, ServiceInterface) for element in ModelRegistry.get_all_elements().values())
        )

    def test_apply_validates_interface_and_member_properties_without_a_binding(self) -> None:
        for host in ("interfaces", "attributes", "event_groups"):
            for value, error in (
                ("invalid", "Invalid value for deployment property Marker"),
                ("array", "Invalid shape for deployment property Marker"),
                ("missing", "Required deployment property Marker is not set"),
            ):
                with self.subTest(host=host, value=value):
                    ModelRegistry.elements.clear()
                    interface = self._interface()
                    declaration = ParameterDeclaration(
                        host=host,
                        name=Identifier("Marker"),
                        type_reference=DeploymentPropertyTypeReference(DeploymentPropertyType.INTEGER),
                    )
                    specification = DeploymentSpecification(
                        name=QualifiedName((Identifier("properties"),)), hosts={host: {"Marker": declaration}}
                    )
                    parameters = self._parameters(Marker="invalid" if value == "invalid" else [1])
                    if value == "missing":
                        parameters = []
                    deployment = InterfaceDeployment(target=interface, specification=specification)
                    if host == "interfaces":
                        deployment.parameter_set = parameters
                    elif host == "attributes":
                        deployment.deployment_elements = [
                            AttributeDeployment(
                                target=interface.attributes[Identifier("status")], parameter_set=parameters
                            )
                        ]
                    else:
                        deployment.deployment_elements = [
                            EventGroup(name=Identifier("Events"), parameter_set=parameters)
                        ]
                    with self.assertRaises(ValueError) as raised:
                        self._apply_and_build(deployment)
                    self.assertIn(error, str(raised.exception))

    def test_repeated_interface_deployments_can_reuse_required_values(self) -> None:
        _, someip, _ = self._specifications()
        for host in ("interfaces", "attributes"):
            someip.hosts.setdefault(host, {})["Marker"] = ParameterDeclaration(
                host=host,
                name=Identifier("Marker"),
                type_reference=DeploymentPropertyTypeReference(DeploymentPropertyType.INTEGER),
            )
        someip.base_specifications = []
        target = self._interface()
        status = target.attributes[Identifier("status")]
        self._apply_and_build(
            InterfaceDeployment(
                target=target,
                specification=someip,
                parameter_set=self._parameters(SomeIpServiceID=40, Marker=1),
                deployment_elements=[AttributeDeployment(target=status, parameter_set=self._parameters(Marker=1))],
            ),
            InterfaceDeployment(
                target=target,
                specification=someip,
                parameter_set=self._parameters(SomeIpServiceID=40),
                deployment_elements=[AttributeDeployment(target=status)],
            ),
        )

        interface = self._service()
        self.assertEqual(interface.interface_deployment_properties, {"SomeIpServiceID": 40, "Marker": 1})
        self.assertEqual(interface.attribute_deployment_properties[Identifier("status")], {"Marker": 1})

    def test_interleaved_interfaces_preserve_their_own_member_and_specification_order(self) -> None:
        architecture, someip, ipc = self._specifications()
        left, right = self._interface("left"), self._interface("right")
        deployments = []
        for target, specification, marker, service_parameters in (
            (left, architecture, 1, {}),
            (right, ipc, 20, {"IpcServiceId": 80}),
            (left, someip, 2, {"SomeIpServiceID": 40}),
            (right, architecture, 21, {}),
            (left, architecture, 3, {}),
            (right, someip, 22, {"SomeIpServiceID": 40}),
            (left, ipc, 4, {"IpcServiceId": 80}),
        ):
            deployments.append(
                InterfaceDeployment(
                    target=target,
                    specification=specification,
                    parameter_set=self._parameters(Marker=marker, **service_parameters),
                    deployment_elements=[
                        AttributeDeployment(
                            target=target.attributes[Identifier("status")],
                            parameter_set=self._parameters(Marker=marker + 100),
                        )
                    ],
                )
            )
        applier = self._apply_and_build(*deployments)
        for namespace, marker in (("left", 4), ("right", 22)):
            self.assertEqual(
                applier.properties_for(f"{namespace}.API"),
                {"SomeIpServiceID": 40, "IpcServiceId": 80, "Marker": marker},
            )
            self.assertEqual(applier.properties_for(f"{namespace}.API.status"), {"Marker": marker + 100})

        for namespace, network, marker in (
            ("left", NetworkKind.SOMEIP, 3),
            ("left", NetworkKind.IPC, 4),
            ("right", NetworkKind.SOMEIP, 22),
            ("right", NetworkKind.IPC, 21),
        ):
            with self.subTest(namespace=namespace, network=network):
                interface = self._service(namespace, network)
                service_property, service_id = (
                    ("SomeIpServiceID", 40) if network == NetworkKind.SOMEIP else ("IpcServiceId", 80)
                )
                self.assertEqual(
                    interface.interface_deployment_properties, {service_property: service_id, "Marker": marker}
                )
                self.assertEqual(interface.service_id, service_id)
                self.assertEqual(
                    interface.attribute_deployment_properties[Identifier("status")], {"Marker": marker + 100}
                )

    def test_event_groups_preserve_order_and_overrides_per_interface_binding(self) -> None:
        architecture, someip, ipc = self._specifications()
        left, right = self._interface("left"), self._interface("right")
        deployments = []
        for target, specification, name, marker, service_parameters in (
            (left, architecture, "Shared", 1, {}),
            (right, ipc, "Shared", 20, {"IpcServiceId": 80}),
            (left, someip, "SomeipOnly", 2, {"SomeIpServiceID": 40}),
            (right, someip, "Shared", 21, {"SomeIpServiceID": 40}),
            (left, architecture, "Shared", 3, {}),
            (left, ipc, "Shared", 4, {"IpcServiceId": 80}),
        ):
            deployments.append(
                InterfaceDeployment(
                    target=target,
                    specification=specification,
                    parameter_set=self._parameters(**service_parameters),
                    deployment_elements=[
                        EventGroup(name=Identifier(name), parameter_set=self._parameters(Marker=marker))
                    ],
                )
            )
        self._apply_and_build(*deployments)

        for namespace, network, expected in (
            (
                "left",
                NetworkKind.SOMEIP,
                {Identifier("Shared"): {"Marker": 3}, Identifier("SomeipOnly"): {"Marker": 2}},
            ),
            ("left", NetworkKind.IPC, {Identifier("Shared"): {"Marker": 4}}),
            ("right", NetworkKind.SOMEIP, {Identifier("Shared"): {"Marker": 21}}),
            ("right", NetworkKind.IPC, {Identifier("Shared"): {"Marker": 20}}),
        ):
            with self.subTest(namespace=namespace, network=network):
                groups = self._service(namespace, network).event_groups
                self.assertEqual(groups, expected)
                self.assertEqual(list(groups), list(expected))

    def test_apply_filters_disabled_attribute_accessor_hosts(self) -> None:
        _, someip, _ = self._specifications()
        someip.base_specifications = []
        for host, name in (("attribute_setters", "ScoreProperty011"), ("attribute_getters", "ScoreProperty008")):
            someip.hosts[host] = {
                name: ParameterDeclaration(
                    host=host,
                    name=Identifier(name),
                    type_reference=DeploymentPropertyTypeReference(DeploymentPropertyType.INTEGER),
                    liabilities=[ParameterLiability(PropertyFlag.DEFAULT, 42)],
                )
            }
        target = self._interface()
        for name, getter, setter in (("readonlyStatus", True, False), ("unreadableStatus", False, True)):
            target.attributes[Identifier(name)] = Attribute(
                name=Identifier(name), data_type=PrimitiveDataType.UINT8, has_getter=getter, has_setter=setter
            )
        self._apply_and_build(
            InterfaceDeployment(
                target=target,
                specification=someip,
                parameter_set=self._parameters(SomeIpServiceID=40),
                deployment_elements=[AttributeDeployment(target=attribute) for attribute in target.attributes.values()],
            )
        )

        attributes = self._service().attribute_deployment_properties
        self.assertEqual(attributes[Identifier("status")]["ScoreProperty011"], 42)
        self.assertEqual(attributes[Identifier("status")]["ScoreProperty008"], 42)
        self.assertNotIn("ScoreProperty011", attributes[Identifier("readonlyStatus")])
        self.assertEqual(attributes[Identifier("readonlyStatus")]["ScoreProperty008"], 42)
        self.assertNotIn("ScoreProperty008", attributes[Identifier("unreadableStatus")])
        self.assertEqual(attributes[Identifier("unreadableStatus")]["ScoreProperty011"], 42)

    def test_type_collection_use_does_not_resolve_an_interface_deployment(self) -> None:
        with self.assertRaisesRegex(ValueError, "Could not resolve FDEPL use definition Reusable"):
            self._transform("type_collection_use_interface.fdepl")

    def test_interface_use_prefers_imported_type_collection_to_local_interface(self) -> None:
        transformer = self._transform("interface_use_priority.fdepl")

        owner = transformer.transformed_files[Path("interface/interface_use_priority.fdepl")].interface_deployments[0]
        reusable = transformer.transformed_files[
            Path("interface/imported_type_collection.fdepl")
        ].type_collection_deployments[0]
        self.assertIs(owner.use_definitions[0], reusable)
        self.assertEqual(reusable.target.datatypes[0].deployment_properties, {"Marker": 7})

    def test_materialization_preserves_array_properties(self) -> None:
        _, someip, _ = self._specifications()
        someip.base_specifications = []
        someip.hosts["interfaces"]["ScoreProperty443"] = ParameterDeclaration(
            host="interfaces",
            name=Identifier("ScoreProperty443"),
            type_reference=DeploymentPropertyTypeReference(DeploymentPropertyType.INTEGER, is_array=True),
        )
        self._apply_and_build(
            InterfaceDeployment(
                target=self._interface(),
                specification=someip,
                parameter_set=self._parameters(SomeIpServiceID=40, ScoreProperty443=[1, 2]),
            )
        )

        self.assertEqual(self._service().interface_deployment_properties["ScoreProperty443"], [1, 2])

    def test_base_defaults_still_apply_when_the_derived_declaration_is_optional(self) -> None:
        _, someip, _ = self._specifications()
        someip.hosts["interfaces"]["Marker"] = ParameterDeclaration(
            host="interfaces",
            name=Identifier("Marker"),
            type_reference=DeploymentPropertyTypeReference(DeploymentPropertyType.INTEGER),
            liabilities=[ParameterLiability(PropertyFlag.OPTIONAL)],
        )
        self._apply_and_build(
            InterfaceDeployment(
                target=self._interface(), specification=someip, parameter_set=self._parameters(SomeIpServiceID=40)
            )
        )

        self.assertEqual(self._service().interface_deployment_properties, {"SomeIpServiceID": 40, "Marker": 10})

    def test_interface_use_precedes_current_and_is_not_reapplied_at_its_declaration(self) -> None:
        _, someip, _ = self._specifications()
        target = self._interface()
        first, second, later = [
            InterfaceDeployment(
                target=target, specification=someip, parameter_set=self._parameters(SomeIpServiceID=value, Marker=value)
            )
            for value in (1, 2, 3)
        ]
        first.use_definitions = [later]
        self._apply_and_build(first, second, later)

        self.assertEqual(self._service().interface_deployment_properties, {"SomeIpServiceID": 2, "Marker": 2})
        self.assertEqual(self._service().service_id, 2)

    def test_type_collection_use_precedes_current_and_is_not_reapplied(self) -> None:
        _, someip, _ = self._specifications()
        payload = StructDataType(name=Identifier("Payload"), namespace="demo.Types", source_kind=DataTypeSource.FRANCA)
        collection = TypeCollection(
            name=Identifier("Types"), namespace=QualifiedName((Identifier("demo"),)), datatypes=[payload]
        )
        first, second, later = [
            TypeCollectionDeployment(
                target=collection,
                specification=someip,
                deployment_elements=[StructDeployment(target=payload, parameter_set=self._parameters(Marker=value))],
            )
            for value in (1, 2, 3)
        ]
        first.use_definitions = [later]
        self._apply_and_build(first, second, later)

        self.assertEqual(payload.deployment_properties, {"Marker": 2})

    def test_multiple_uses_follow_list_order_and_current_defaults_do_not_overwrite(self) -> None:
        _, someip, _ = self._specifications()
        target = self._interface()
        first, second = [
            InterfaceDeployment(
                target=target, specification=someip, parameter_set=self._parameters(SomeIpServiceID=40, Marker=value)
            )
            for value in (1, 2)
        ]
        current = InterfaceDeployment(
            target=target,
            specification=someip,
            parameter_set=self._parameters(SomeIpServiceID=40),
            use_definitions=[first, second],
        )
        self._apply_and_build(current, first, second)

        self.assertEqual(self._service().interface_deployment_properties, {"SomeIpServiceID": 40, "Marker": 2})

    def test_circular_imports_resolve_uses_and_preserve_deployment_order(self) -> None:
        transformer = self._transform("circular_root.fdepl")

        first, last = transformer.transformed_files[Path("interface/circular_root.fdepl")].interface_deployments
        imported = transformer.transformed_files[Path("interface/circular_imported.fdepl")].interface_deployments[0]
        self.assertIs(first.use_definitions[0], imported)
        self.assertIs(imported.use_definitions[0], last)
        self.assertEqual(self._service().interface_deployment_properties, {"SomeIpServiceID": 3, "Marker": 3})
        self.assertEqual(self._service().service_id, 3)

    def test_explicit_parameter_overwrites_warn_without_changing_merge_behavior(self) -> None:
        _, someip, ipc = self._specifications()
        properties = DeploymentSpecification(
            name=QualifiedName((Identifier("properties"),)),
            hosts={
                host: {
                    "Marker": ParameterDeclaration(
                        host=host,
                        name=Identifier("Marker"),
                        type_reference=DeploymentPropertyTypeReference(DeploymentPropertyType.INTEGER),
                        liabilities=[ParameterLiability(PropertyFlag.DEFAULT, 10)],
                    )
                }
                for host in ("structs", "integers")
            },
        )
        design = self._interface()
        counter = DataTypeField(name=Identifier("counter"), data_type=PrimitiveDataType.UINT32)
        payload = StructDataType(
            name=Identifier("Payload"), namespace="demo.API", source_kind=DataTypeSource.FRANCA, fields=(counter,)
        )
        design.datatypes.append(payload)
        status = design.attributes[Identifier("status")]
        deployments = [
            InterfaceDeployment(
                target=design,
                specification=properties,
                deployment_elements=[StructDeployment(target=payload, fields=[FieldDeployment(target=counter)])],
            ),
            InterfaceDeployment(
                target=design,
                specification=properties,
                deployment_elements=[
                    StructDeployment(
                        target=payload,
                        parameter_set=self._parameters(Marker=20),
                        fields=[FieldDeployment(target=counter, parameter_set=self._parameters(Marker=30))],
                    )
                ],
            ),
        ]
        for specification, interface_parameters, attribute_parameters, group_parameters in (
            (someip, {"SomeIpServiceID": 40}, {"Marker": 1}, {"Marker": 1}),
            (someip, {"SomeIpServiceID": 40, "Marker": 20}, {"Marker": 1}, {"Marker": 2}),
            (someip, {"SomeIpServiceID": 40}, {}, {}),
            (ipc, {"IpcServiceId": 80, "Marker": 80}, {"Marker": 80}, {"Marker": 80}),
        ):
            deployments.append(
                InterfaceDeployment(
                    target=design,
                    specification=specification,
                    parameter_set=self._parameters(**interface_parameters),
                    deployment_elements=[
                        AttributeDeployment(target=status, parameter_set=self._parameters(**attribute_parameters)),
                        EventGroup(name=Identifier("Events"), parameter_set=self._parameters(**group_parameters)),
                    ],
                )
            )
        with self.assertLogs(level="WARNING") as logs:
            self._apply_and_build(*deployments)

        self.assertCountEqual(
            [record.getMessage() for record in logs.records],
            [
                "Overwriting deployment property Marker for Payload in specification properties: 10 -> 20",
                "Overwriting deployment property Marker for counter in specification properties: 10 -> 30",
                "Overwriting deployment property SomeIpServiceID for demo.API in interface demo.API (SOMEIP) "
                "in specification someip: 40 -> 40",
                "Overwriting deployment property SomeIpServiceID for demo.API in interface demo.API (SOMEIP) "
                "in specification someip: 40 -> 40",
                "Overwriting deployment property Marker for demo.API in interface demo.API (SOMEIP) "
                "in specification someip: 10 -> 20",
                "Overwriting deployment property Marker for demo.API.status in interface demo.API (SOMEIP) "
                "in specification someip: 1 -> 1",
                "Overwriting deployment property Marker for demo.API.event_groups.Events "
                "in interface demo.API (SOMEIP) in specification someip: 1 -> 2",
                "Overwriting deployment property SomeIpServiceID for demo.API in specification someip: 40 -> 40",
                "Overwriting deployment property SomeIpServiceID for demo.API in specification someip: 40 -> 40",
                "Overwriting deployment property Marker for demo.API in specification someip: 10 -> 20",
                "Overwriting deployment property Marker for demo.API.status in specification someip: 1 -> 1",
                "Overwriting deployment property Marker for demo.API.event_groups.Events "
                "in specification someip: 1 -> 2",
                "Overwriting deployment property Marker for demo.API in specification ipc: 20 -> 80",
                "Overwriting deployment property Marker for demo.API.status in specification ipc: 1 -> 80",
                "Overwriting deployment property Marker for demo.API.event_groups.Events in specification ipc: 2 -> 80",
            ],
        )
        self.assertEqual(design.datatypes[0].deployment_properties, {"Marker": 20})
        self.assertEqual(design.datatypes[0].fields[0].deployment_properties, {"Marker": 30})
        self.assertEqual(self._service().interface_deployment_properties, {"SomeIpServiceID": 40, "Marker": 20})
        self.assertEqual(self._service().attribute_deployment_properties[Identifier("status")], {"Marker": 1})
        self.assertEqual(self._service().event_groups, {Identifier("Events"): {"Marker": 2}})
        self.assertEqual(
            self._service(network=NetworkKind.IPC).interface_deployment_properties,
            {"IpcServiceId": 80, "Marker": 80},
        )

    def test_first_assignments_and_defaults_do_not_warn(self) -> None:
        for scenario in ("datatype_defaults", "inherited_default"):
            with self.subTest(scenario=scenario):
                ModelRegistry.elements.clear()
                architecture, someip, _ = self._specifications()
                target = self._interface()
                if scenario == "datatype_defaults":
                    collection_payload = StructDataType(
                        name=Identifier("Payload"), namespace="demo.Types", source_kind=DataTypeSource.FRANCA
                    )
                    interface_payload = StructDataType(
                        name=Identifier("Payload"), namespace="demo.API", source_kind=DataTypeSource.FRANCA
                    )
                    target.datatypes.append(interface_payload)
                    collection = TypeCollection(
                        name=Identifier("Types"),
                        namespace=QualifiedName((Identifier("demo"),)),
                        datatypes=[collection_payload],
                    )
                    deployments = [
                        TypeCollectionDeployment(
                            target=collection,
                            specification=architecture,
                            deployment_elements=[StructDeployment(target=collection_payload)],
                        ),
                        InterfaceDeployment(
                            target=target,
                            specification=architecture,
                            deployment_elements=[StructDeployment(target=interface_payload)],
                        ),
                    ]
                else:
                    someip.hosts["interfaces"]["Marker"] = ParameterDeclaration(
                        host="interfaces",
                        name=Identifier("Marker"),
                        type_reference=DeploymentPropertyTypeReference(DeploymentPropertyType.INTEGER),
                        liabilities=[ParameterLiability(PropertyFlag.OPTIONAL)],
                    )
                    deployments = [
                        InterfaceDeployment(
                            target=target, specification=someip, parameter_set=self._parameters(SomeIpServiceID=40)
                        )
                    ]
                with self.assertNoLogs(level="WARNING"):
                    self._apply_and_build(*deployments)

    @staticmethod
    def _interface(namespace: str = "demo") -> InterfaceDefinition:
        status = Attribute(name=Identifier("status"), data_type=PrimitiveDataType.UINT8)
        return InterfaceDefinition(
            name=Identifier("API"),
            namespace=namespace,
            version=Version(major=1, minor=0, patch=0),
            attributes={status.name: status},
        )

    @staticmethod
    def _specifications() -> tuple[DeploymentSpecification, DeploymentSpecification, DeploymentSpecification]:
        architecture = DeploymentSpecification(
            name=QualifiedName((Identifier("architecture"),)),
            hosts={
                host: {
                    "Marker": ParameterDeclaration(
                        host=host,
                        name=Identifier("Marker"),
                        type_reference=DeploymentPropertyTypeReference(DeploymentPropertyType.INTEGER),
                        liabilities=[ParameterLiability(PropertyFlag.DEFAULT, 10)],
                    )
                }
                for host in ("interfaces", "attributes", "event_groups", "structs")
            },
        )
        someip, ipc = [
            DeploymentSpecification(
                name=QualifiedName((Identifier(name),)),
                base_specifications=[architecture],
                hosts={
                    "interfaces": {
                        service_property: ParameterDeclaration(
                            host="interfaces",
                            name=Identifier(service_property),
                            type_reference=DeploymentPropertyTypeReference(DeploymentPropertyType.INTEGER),
                        )
                    }
                },
            )
            for name, service_property in (("someip", "SomeIpServiceID"), ("ipc", "IpcServiceId"))
        ]
        return architecture, someip, ipc

    @staticmethod
    def _parameters(**values: object) -> list[DeploymentParameter]:
        return [DeploymentParameter(name=Identifier(name), value=value) for name, value in values.items()]

    @staticmethod
    def _apply_and_build(*deployments: DeploymentDefinition) -> DeploymentPropertyApplier:
        applier = DeploymentPropertyApplier()
        for deployment in deployments:
            applier.apply(deployment)
        applier.apply_interface_deployments()
        EcuModelBuilder(applier).create_service_interfaces()
        return applier

    @staticmethod
    def _service(namespace: str = "demo", network: NetworkKind = NetworkKind.SOMEIP) -> ServiceInterface:
        return next(
            element
            for element in ModelRegistry.get_all_service_interfaces().values()
            if element.namespace.as_str == namespace and element.deployment_binding.network == network
        )

    @staticmethod
    def _transform(filename: str) -> FrancaFileGraphTransformer:
        source = INTERFACE_DATA_DIRECTORY / filename
        dependencies = sorted(
            path for path in TEST_DATA_DIRECTORY.rglob("*") if path.suffix in (".fidl", ".fdepl") and path != source
        )
        parser = make_parser(root_files=[source], dependency_files=dependencies)
        transformer = FrancaFileGraphTransformer(parser.parse_files())
        transformer.transform_files()
        return transformer


if __name__ == "__main__":
    unittest.main()
