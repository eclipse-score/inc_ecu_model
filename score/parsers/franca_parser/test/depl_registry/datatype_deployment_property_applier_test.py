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

"""Integration tests for legacy-compatible Franca datatype deployment properties."""

import unittest
from pathlib import Path

from score.ecu_model.common.version import Version
from score.ecu_model.communication.binding import NetworkKind
from score.ecu_model.communication.service_interface import InterfaceDefinition
from score.ecu_model.data_types.array import ArrayDataType
from score.ecu_model.data_types.common import DataTypeSource
from score.ecu_model.data_types.enum import EnumDataType
from score.ecu_model.data_types.identifier import Identifier, QualifiedName
from score.ecu_model.data_types.primitives import PrimitiveDataType
from score.ecu_model.data_types.struct import StructDataType
from score.ecu_model.data_types.typedef import TypedefDataType
from score.ecu_model.data_types.union import UnionDataType
from score.parsers.franca_parser.deployment_property_applier import DeploymentPropertyApplier
from score.parsers.franca_parser.ecu_model_builder import EcuModelBuilder
from score.parsers.franca_parser.model.fdepl.definition import DeploymentParameter
from score.parsers.franca_parser.model.fdepl.fdepl_file import FDEPLFileModel
from score.parsers.franca_parser.model.fdepl.interface_deployment import InterfaceDeployment
from score.parsers.franca_parser.model.fdepl.specification import (
    DeploymentPropertyType,
    DeploymentPropertyTypeReference,
    DeploymentSpecification,
    ParameterDeclaration,
    ParameterLiability,
    PropertyFlag,
)
from score.parsers.franca_parser.model.fdepl.type_collection_deployment import (
    EnumerationDeployment,
    MapDeployment,
    TypedefDeployment,
)
from score.parsers.franca_parser.model.fidl.type_collection import TypeCollection
from score.parsers.franca_parser.test.input_groups import make_parser
from score.parsers.franca_parser.transformer.file_graph_transformer import (
    FrancaFileGraphTransformer,
)
from score.parsers.franca_parser.transformer.resolver.fdepl_resolver import FDEPLResolver

TEST_DATA_DIRECTORY = Path(__file__).parent / "test_data"


class DeploymentPropertyApplierTest(unittest.TestCase):
    """Verify deployment properties applied from transformed FDEPL definitions."""

    def test_apply_interface_deployment_sets_service_id_from_inherited_specification(self) -> None:
        property_name = Identifier("SomeIpServiceID")
        declaration = ParameterDeclaration(
            host="interfaces",
            name=property_name,
            type_reference=DeploymentPropertyTypeReference(DeploymentPropertyType.INTEGER),
        )
        architecture = DeploymentSpecification(
            name=QualifiedName((Identifier("architecture"),)),
            hosts={"interfaces": {property_name.as_str: declaration}},
        )
        someip = DeploymentSpecification(
            name=QualifiedName((Identifier("someip"),)),
            base_specifications=[architecture],
        )
        target = InterfaceDefinition(
            name=Identifier("API"),
            namespace=QualifiedName((Identifier("demo"),)),
            version=Version(major=1, minor=0, patch=0),
        )
        deployment = InterfaceDeployment(
            target=target,
            specification=someip,
            parameter_set=[DeploymentParameter(name=property_name, value=40)],
        )

        applier = DeploymentPropertyApplier()
        applier.apply(deployment)
        applier.apply_interface_deployments()
        builder = EcuModelBuilder(applier)
        builder.create_service_interfaces()

        service_interface = builder.service_Interface_map[("demo.API", NetworkKind.SOMEIP)]
        self.assertEqual(service_interface.service_id, 40)
        self.assertEqual(target.explicit_deployment_properties, {"SomeIpServiceID"})

    def test_apply_interface_deployment_requires_mandatory_service_id(self) -> None:
        property_name = Identifier("SomeIpServiceID")
        target = InterfaceDefinition(
            name=Identifier("API"),
            namespace=QualifiedName((Identifier("demo"),)),
            version=Version(major=1, minor=0, patch=0),
        )
        specification = DeploymentSpecification(
            name=QualifiedName((Identifier("someip"),)),
            hosts={
                "interfaces": {
                    property_name.as_str: ParameterDeclaration(
                        host="interfaces",
                        name=property_name,
                        type_reference=DeploymentPropertyTypeReference(DeploymentPropertyType.INTEGER),
                    )
                }
            },
        )
        deployment = InterfaceDeployment(
            target=target,
            specification=specification,
        )
        applier = DeploymentPropertyApplier()

        with self.assertRaisesRegex(ValueError, "Required deployment property SomeIpServiceID is not set"):
            applier.apply(deployment)

    def test_apply_interface_deployment_allows_optional_ipc_service_id(self) -> None:
        property_name = Identifier("IpcServiceId")
        declaration = ParameterDeclaration(
            host="interfaces",
            name=property_name,
            type_reference=DeploymentPropertyTypeReference(DeploymentPropertyType.INTEGER),
            liabilities=[ParameterLiability(PropertyFlag.OPTIONAL)],
        )
        ipc = DeploymentSpecification(
            name=QualifiedName((Identifier("ipc"),)), hosts={"interfaces": {property_name.as_str: declaration}}
        )
        target = InterfaceDefinition(
            name=Identifier("API"),
            namespace=QualifiedName((Identifier("demo"),)),
            version=Version(major=1, minor=0, patch=0),
        )
        applier = DeploymentPropertyApplier()
        applier.apply(InterfaceDeployment(target=target, specification=ipc))
        applier.apply_interface_deployments()
        builder = EcuModelBuilder(applier)
        builder.create_service_interfaces()

        service_interface = builder.service_Interface_map[("demo.API", NetworkKind.IPC)]
        self.assertIsNone(service_interface.service_id)
        self.assertEqual(target.explicit_deployment_properties, set())

    def test_enum_deployment_rejects_a_non_enum_target_before_resolution(self) -> None:
        target = self._typedef_target()
        reference = Identifier("Target")
        deployment = EnumerationDeployment(target=reference)
        collection = TypeCollection(name=Identifier("Types"), datatypes=[target])
        owning_file = FDEPLFileModel(file_path=Path("enum.fdepl"), namespace=None)

        with self.assertRaisesRegex(ValueError, "has kind.*expected"):
            FDEPLResolver._resolve_datatype(deployment, collection, owning_file)

        self.assertIs(deployment.target, reference)

    def test_apply_skips_unsupported_deployments_and_applies_enumeration_properties(self) -> None:
        applier = DeploymentPropertyApplier()
        specification = self._specification_with_integer_property()
        target = self._typedef_target()

        applier.apply(MapDeployment(target=target), specification)
        self.assertEqual(target.deployment_properties, {})

        enumeration = EnumDataType(name=Identifier("Enumeration"), source_kind=DataTypeSource.FRANCA)
        specification.hosts["enumerations"] = specification.hosts.pop("typedefs")
        applier.apply(
            EnumerationDeployment(
                target=enumeration,
                parameter_set=[DeploymentParameter(name=Identifier("property"), value=1)],
            ),
            specification,
        )
        self.assertEqual(enumeration.deployment_properties, {"property": 1})
        self.assertEqual(enumeration.explicit_deployment_properties, {"property"})

    def test_apply_enum_backing_type_updates_enum_storage(self) -> None:
        backing_types = {
            "UInt8": (8, False),
            "UInt16": (16, False),
            "UInt32": (32, False),
            "UInt64": (64, False),
            "Int8": (8, True),
            "Int16": (16, True),
            "Int32": (32, True),
            "Int64": (64, True),
        }
        declaration = ParameterDeclaration(
            host="enumerations",
            name=Identifier("EnumBackingType"),
            type_reference=DeploymentPropertyTypeReference(
                DeploymentPropertyType.ENUM,
                enumerators=[Identifier(name) for name in backing_types],
            ),
        )
        specification = DeploymentSpecification(
            name=QualifiedName((Identifier("specification"),)),
            hosts={"enumerations": {"EnumBackingType": declaration}},
        )
        for backing_type, (size, signed) in backing_types.items():
            with self.subTest(backing_type=backing_type):
                enumeration = EnumDataType(
                    name="Enumeration",
                    source_kind=DataTypeSource.FRANCA,
                    deployment_properties={"SomeIpEnumWidth": 1},
                )

                DeploymentPropertyApplier().apply(
                    EnumerationDeployment(
                        target=enumeration,
                        parameter_set=[
                            DeploymentParameter(name=Identifier("EnumBackingType"), value=Identifier(backing_type))
                        ],
                    ),
                    specification,
                )

                self.assertEqual((enumeration.size, enumeration.signed), (size, signed))
                self.assertEqual(enumeration.deployment_properties["EnumBackingType"], backing_type)

    def test_apply_enum_backing_type_defaults_to_uint8(self) -> None:
        enumeration = EnumDataType(name="Enumeration", source_kind=DataTypeSource.FRANCA)
        specification = DeploymentSpecification(
            name=QualifiedName((Identifier("specification"),)), hosts={"enumerations": {}}
        )

        DeploymentPropertyApplier().apply(EnumerationDeployment(target=enumeration), specification)

        self.assertEqual(enumeration.size, 8)
        self.assertFalse(enumeration.signed)

    def test_apply_someip_enum_width_when_backing_type_is_not_deployed(self) -> None:
        specification = DeploymentSpecification(
            name=QualifiedName((Identifier("specification"),)), hosts={"enumerations": {}}
        )
        for width, expected_size in ((1, 8), (2, 16), (4, 32), (0, 64), (3, 64), (8, 64)):
            with self.subTest(width=width):
                enumeration = EnumDataType(
                    name="Enumeration",
                    source_kind=DataTypeSource.FRANCA,
                    deployment_properties={"SomeIpEnumWidth": width},
                )

                DeploymentPropertyApplier().apply(
                    EnumerationDeployment(target=enumeration),
                    specification,
                )

                self.assertEqual(enumeration.size, expected_size)
                self.assertFalse(enumeration.signed)

    def test_apply_enum_storage_rejects_invalid_property_values(self) -> None:
        specification = DeploymentSpecification(
            name=QualifiedName((Identifier("specification"),)), hosts={"enumerations": {}}
        )
        for property_name, value in (
            ("EnumBackingType", "Float"),
            ("EnumBackingType", 8),
            ("SomeIpEnumWidth", "1"),
            ("SomeIpEnumWidth", True),
        ):
            with self.subTest(property_name=property_name, value=value):
                enumeration = EnumDataType(
                    name="Enumeration",
                    source_kind=DataTypeSource.FRANCA,
                    deployment_properties={property_name: value},
                )

                with self.assertRaisesRegex(ValueError, "Unsupported " + property_name):
                    DeploymentPropertyApplier().apply(
                        EnumerationDeployment(target=enumeration),
                        specification,
                    )

    def test_apply_warns_and_ignores_undeclared_properties(self) -> None:
        applier = DeploymentPropertyApplier()
        specification = self._specification_with_integer_property()
        target = self._typedef_target()

        with self.assertLogs(level="WARNING") as logs:
            applier.apply(
                TypedefDeployment(
                    target=target,
                    parameter_set=[
                        DeploymentParameter(name=Identifier("property"), value=1),
                        DeploymentParameter(name=Identifier("unknown"), value=42),
                    ],
                ),
                specification,
            )
        self.assertIn("Ignoring undeclared deployment property unknown", logs.output[0])
        self.assertEqual(target.explicit_deployment_properties, {"property"})

    def test_apply_rejects_missing_required_property(self) -> None:
        with self.assertRaisesRegex(ValueError, "Required deployment property property is not set"):
            DeploymentPropertyApplier().apply(
                TypedefDeployment(target=self._typedef_target()),
                self._specification_with_integer_property(),
            )

    def test_apply_rejects_invalid_property_shape_and_scalar_value(self) -> None:
        applier = DeploymentPropertyApplier()
        specification = self._specification_with_integer_property()

        with self.assertRaisesRegex(ValueError, "Invalid shape for deployment property property"):
            applier.apply(
                TypedefDeployment(
                    target=self._typedef_target(),
                    parameter_set=[DeploymentParameter(name=Identifier("property"), value=[1])],
                ),
                specification,
            )
        with self.assertRaisesRegex(ValueError, "Invalid value for deployment property property"):
            applier.apply(
                TypedefDeployment(
                    target=self._typedef_target(),
                    parameter_set=[DeploymentParameter(name=Identifier("property"), value="one")],
                ),
                specification,
            )

    @staticmethod
    def _typedef_target() -> TypedefDataType:
        return TypedefDataType(
            name=Identifier("Target"),
            source_kind=DataTypeSource.FRANCA,
            data_type=PrimitiveDataType.UINT8,
        )

    @staticmethod
    def _specification_with_integer_property() -> DeploymentSpecification:
        declaration = ParameterDeclaration(
            host="typedefs",
            name=Identifier("property"),
            type_reference=DeploymentPropertyTypeReference(DeploymentPropertyType.INTEGER),
        )
        return DeploymentSpecification(
            name=QualifiedName((Identifier("specification"),)),
            hosts={"typedefs": {"property": declaration}},
        )

    def test_apply_given_someip_datatype_deployments_expect_legacy_compatible_properties(self) -> None:
        deployment_file = TEST_DATA_DIRECTORY / "datatype" / "datatype_properties_deployment.fdepl"
        types_file = TEST_DATA_DIRECTORY / "datatype" / "datatype_properties.fidl"
        specification_directory = TEST_DATA_DIRECTORY.parent.parent / "spec_files"
        specification_file = specification_directory / "score_network_SOMEIP_deployment_spec.fdepl"
        ethernet_file = specification_directory / "score_network_ethernet_deployment_spec.cdepl"
        architecture_file = specification_directory / "score_architecture_deployment_spec.fdepl"
        parser = make_parser(
            root_files=[deployment_file],
            dependency_files=[types_file, specification_file, ethernet_file, architecture_file],
        )
        transformer = FrancaFileGraphTransformer(parser.parse_files())
        transformer.transform_files()

        type_collection = transformer.transformed_files[
            Path("depl_registry/test_data/datatype/datatype_properties.fidl")
        ].type_collections[0]
        datatypes_by_name = {datatype.name.as_str: datatype for datatype in type_collection.datatypes}
        message_text = datatypes_by_name["MessageText"]
        message = datatypes_by_name["Message"]
        payload = datatypes_by_name["Payload"]
        message_list = datatypes_by_name["MessageList"]
        status = datatypes_by_name["Status"]
        self.assertIsInstance(message_text, TypedefDataType)
        self.assertIsInstance(message, StructDataType)
        self.assertIsInstance(payload, UnionDataType)
        self.assertIsInstance(message_list, ArrayDataType)
        self.assertIsInstance(status, EnumDataType)

        self.assertEqual(
            message_text.deployment_properties,
            {"ScoreProperty481": 42, "ScoreProperty482": 42},
        )
        self.assertEqual(
            message.deployment_properties,
            {"ScoreProperty483": 42, "ScoreProperty493": False},
        )
        self.assertEqual(
            message.fields[0].deployment_properties,
            {
                "ScoreProperty481": 42,
                "ScoreProperty347": 42,
                "ScoreProperty346": 42,
                "ScoreProperty345": 42,
                "ScoreProperty482": 42,
            },
        )
        self.assertEqual(payload.deployment_properties, {"ScoreProperty484": True})
        self.assertEqual(
            message_list.deployment_properties,
            {
                "ScoreProperty347": 42,
                "ScoreProperty346": 42,
                "ScoreProperty345": 42,
                "ScoreProperty481": 42,
                "ScoreProperty482": 42,
            },
        )
        self.assertEqual(status.deployment_properties, {"ScoreProperty405": 42})


if __name__ == "__main__":
    unittest.main()
