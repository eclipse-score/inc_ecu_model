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

"""Behavior tests for Franca file graph transformation."""

import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from lark import Tree
from pydantic import ValidationError

from score.ecu_model.architecture.activity import Activity
from score.ecu_model.architecture.application import Application
from score.ecu_model.architecture.ecu import Ecu
from score.ecu_model.data_types.common import DataTypeBase
from score.ecu_model.data_types.struct import StructDataType
from score.ecu_model.model import ModelRegistry
from score.parsers.franca_parser.model.cdepl.pdu.pdu_cdepl_file import PduCdeplFile
from score.parsers.franca_parser.model.fcdl.components import ComponentType
from score.parsers.franca_parser.model.fcdl.device import ECU as FrancaEcu
from score.parsers.franca_parser.model.fcdl.fcdl_file import FCDLFile
from score.parsers.franca_parser.model.fsdl.fsdl_file import FSDLFile
from score.parsers.franca_parser.model.parsed_file import ParsedFile
from score.parsers.franca_parser.test.input_groups import make_parser
from score.parsers.franca_parser.transformer.file_graph_transformer import FrancaFileGraphTransformer


class FrancaParserIntegrationTest(unittest.TestCase):
    """Verify Bazel parser actions produce the model-registry contract."""

    def test_failed_ecu_construction_does_not_poison_later_transformation(self) -> None:
        with TemporaryDirectory() as directory:
            fcdl = Path(directory) / "ecu.fcdl"
            fcdl.write_text("package demo\ndevice Engine {}\n", encoding="utf-8")
            parser = make_parser(root_files=[fcdl], dependency_files=[])
            transformer = FrancaFileGraphTransformer(parser.parse_files())

            with patch.object(ModelRegistry, "elements", {}):
                application = Application(name="App", activities=[Activity(name="Activity")])
                with self.assertRaises(ValidationError):
                    Ecu(name="Engine", namespace=("demo",), applications=[application, application])

                transformer.transform_files()
                ecus = list(ModelRegistry.get_all_ecus().values())
                self.assertEqual(len(ecus), 1)
                self.assertEqual(ecus[0].fully_qualified_name, "demo.Engine")
                self.assertEqual(ecus[0].applications, [])

    def test_duplicate_device_declarations_are_rejected_before_registering_ecus(self) -> None:
        for across_files in (False, True):
            with self.subTest(across_files=across_files), TemporaryDirectory() as directory:
                root = Path(directory)
                first = root / "first.fcdl"
                first.write_text(
                    "package demo\ndevice Valid {}\ndevice Engine {}\n"
                    + ("" if across_files else "device Engine {}\n"),
                    encoding="utf-8",
                )
                sources = [first]
                if across_files:
                    second = root / "second.fcdl"
                    second.write_text("package demo\ndevice Engine {}\n", encoding="utf-8")
                    sources.append(second)
                parser = make_parser(root_files=sources, dependency_files=[])
                transformer = FrancaFileGraphTransformer(parser.parse_files())

                with patch.object(ModelRegistry, "elements", {}):
                    existing = Ecu(name="Engine", namespace=("demo",), applications=[])
                    with self.assertRaisesRegex(ValueError, r"Duplicate FCDL device declaration.*demo\.Engine"):
                        transformer.transform_files()
                    self.assertEqual(ModelRegistry.get_all_ecus(), {existing.id: existing})

    def test_distinct_namespaces_and_repeated_imports_are_accepted(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            shared = root / "shared.fcdl"
            first = root / "first.fcdl"
            second = root / "second.fcdl"
            shared.write_text("package shared\ndevice Shared {}\n", encoding="utf-8")
            first.write_text('package first\nimport "shared.fcdl"\ndevice Engine {}\n', encoding="utf-8")
            second.write_text('package second\nimport "shared.fcdl"\ndevice Engine {}\n', encoding="utf-8")
            parser = make_parser(root_files=[first, second], dependency_files=[shared])
            transformer = FrancaFileGraphTransformer(parser.parse_files())

            with patch.object(ModelRegistry, "elements", {}):
                transformer.transform_files()
                self.assertEqual(
                    {ecu.fully_qualified_name for ecu in ModelRegistry.get_all_ecus().values()},
                    {"first.Engine", "second.Engine", "shared.Shared"},
                )

    def test_single_device_declaration_reuses_existing_ecu(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            fcdl = root / "ecu.fcdl"
            fdepl = root / "diagnostic.fdepl"
            cdepl = root / "ecu.cdepl"
            fcdl.write_text("package demo\ndevice Engine { device Ignored {} }\n", encoding="utf-8")
            fdepl.write_text(
                "package demo\nspecification general { for devices { Marker: Integer (optional); } }\n",
                encoding="utf-8",
            )
            cdepl.write_text(
                'package demo\nimport "ecu.fcdl"\nimport "diagnostic.fdepl"\n'
                "define general for device demo.Engine as EngineDeployment { Marker = 2 }\n",
                encoding="utf-8",
            )
            parser = make_parser(root_files=[cdepl], dependency_files=[fcdl, fdepl])
            transformer = FrancaFileGraphTransformer(parser.parse_files())

            with patch.object(ModelRegistry, "elements", {}):
                existing = Ecu(
                    name="Engine",
                    namespace=("demo",),
                    applications=[],
                    deployment_properties={"Existing": 1, "Marker": 0},
                )
                transformer.transform_files()
                self.assertIs(ModelRegistry.get_all_ecus()[existing.id], existing)
                self.assertEqual(len(ModelRegistry.get_all_ecus()), 1)
                self.assertEqual(existing.deployment_properties, {"Existing": 1, "Marker": 2})

    def test_nested_ecus_are_preserved_privately_but_ignored_by_public_model(self) -> None:
        with TemporaryDirectory() as directory:
            fcdl = Path(directory) / "nested.fcdl"
            fcdl.write_text(
                "package demo\n"
                "device Parent { device Child { device Grandchild {} } }\n"
                "device Other { device Child {} }\n",
                encoding="utf-8",
            )
            parser = make_parser(root_files=[fcdl], dependency_files=[])
            transformer = FrancaFileGraphTransformer(parser.parse_files())

            with patch.object(ModelRegistry, "elements", {}):
                transformer.transform_files()
                ecus = {ecu.fully_qualified_name: ecu for ecu in ModelRegistry.get_all_ecus().values()}
                self.assertEqual(set(ecus), {"demo.Parent", "demo.Other"})
                self.assertEqual(len(ModelRegistry.get_all_ecus()), 2)
                self.assertNotIn("devices", Ecu.model_fields)

                file_model = next(
                    model for model in transformer.transformed_files.values() if isinstance(model, FCDLFile)
                )
                assert file_model.devices is not None
                parent = file_model.devices[0]
                child = parent.devices[0]
                assert isinstance(child, FrancaEcu)
                self.assertEqual(child.name.as_str, "Child")
                self.assertIs(child.container, parent)
                self.assertEqual(child.devices[0].name.as_str, "Grandchild")
                self.assertIs(child.devices[0].container, child)

                serialized = ModelRegistry.serialize()
                ModelRegistry.elements.clear()
                ModelRegistry.deserialize(serialized, validate_model=True)
                self.assertEqual(
                    {ecu.fully_qualified_name for ecu in ModelRegistry.get_all_ecus().values()},
                    {"demo.Parent", "demo.Other"},
                )

    def test_nested_declarations_do_not_cause_public_duplicate_errors(self) -> None:
        for first_contents, second_contents, expected in (
            ("package demo\ndevice Parent { device Child {} device Child {} }\n", None, {"demo.Parent"}),
            (
                "package demo\ndevice Parent { device Child {} }\n",
                "package demo.Parent\ndevice Child {}\n",
                {"demo.Parent", "demo.Parent.Child"},
            ),
        ):
            with self.subTest(first_contents=first_contents), TemporaryDirectory() as directory:
                root = Path(directory)
                first = root / "first.fcdl"
                first.write_text(first_contents, encoding="utf-8")
                sources = [first]
                if second_contents is not None:
                    second = root / "second.fcdl"
                    second.write_text(second_contents, encoding="utf-8")
                    sources.append(second)
                parser = make_parser(root_files=sources, dependency_files=[])
                transformer = FrancaFileGraphTransformer(parser.parse_files())

                with patch.object(ModelRegistry, "elements", {}):
                    transformer.transform_files()
                    self.assertEqual(
                        {ecu.fully_qualified_name for ecu in ModelRegistry.get_all_ecus().values()}, expected
                    )

    def test_switch_and_daisy_chain_are_not_nested_ecus(self) -> None:
        with TemporaryDirectory() as directory:
            fcdl = Path(directory) / "ecu.fcdl"
            fcdl.write_text(
                "package demo\ndevice Parent { switch Network {} daisy_chain Chain {} }\n",
                encoding="utf-8",
            )
            parser = make_parser(root_files=[fcdl], dependency_files=[])
            transformer = FrancaFileGraphTransformer(parser.parse_files())

            with patch.object(ModelRegistry, "elements", {}):
                transformer.transform_files()
                self.assertEqual(
                    [ecu.fully_qualified_name for ecu in ModelRegistry.get_all_ecus().values()], ["demo.Parent"]
                )

    def test_device_deployment_properties_are_stored_on_serialized_ecu(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            fcdl = root / "ecu.fcdl"
            fdepl = root / "diagnostic.fdepl"
            cdepl = root / "ecu.cdepl"
            fcdl.write_text("package demo\ndevice TestEcu { }\n", encoding="utf-8")
            fdepl.write_text(
                "package demo\n"
                "specification general {\n"
                "  for devices {\n"
                "    PhysicalDiagnosticAddress: Integer (optional);\n"
                "    AgingRequiresTestedCycle: Boolean (optional);\n"
                "  }\n"
                "}\n",
                encoding="utf-8",
            )
            cdepl.write_text(
                'package demo\nimport "ecu.fcdl"\nimport "diagnostic.fdepl"\n'
                "define general for device demo.TestEcu as TestEcuDiagnostic {\n"
                "  PhysicalDiagnosticAddress = 145\n"
                "  AgingRequiresTestedCycle = true\n"
                "}\n",
                encoding="utf-8",
            )
            parser = make_parser(root_files=[cdepl], dependency_files=[fcdl, fdepl])
            transformer = FrancaFileGraphTransformer(parser.parse_files())

            with patch.object(ModelRegistry, "elements", {}):
                transformer.transform_files()

                ecus = ModelRegistry.get_all_ecus()
                self.assertEqual(len(ecus), 1)
                ecu = next(iter(ecus.values()))
                self.assertEqual(ecu.fully_qualified_name, "demo.TestEcu")
                self.assertEqual(ecu.applications, [])
                self.assertEqual(
                    ecu.deployment_properties,
                    {"PhysicalDiagnosticAddress": 145, "AgingRequiresTestedCycle": True},
                )

                serialized = ModelRegistry.serialize()
                ModelRegistry.elements.clear()
                ModelRegistry.deserialize(serialized, validate_model=True)
                restored = next(iter(ModelRegistry.get_all_ecus().values()))
                self.assertEqual(restored.deployment_properties, ecu.deployment_properties)

    def test_pdu_circular_import_resolves_cluster_channel_after_all_files(self) -> None:
        data_directory = Path(__file__).parent / "test_data"
        parser = make_parser(
            root_files=[data_directory / "pdu_circular_root.cdepl"],
            dependency_files=[
                data_directory / "pdu_circular_cluster.cdepl",
                data_directory / "pdu_circular_spec.cdepl",
            ],
            pdu_enabled=True,
        )
        transformer = FrancaFileGraphTransformer(parser.parse_files(), pdu_enabled=True)

        transformer.transform_files()

        models = {path.name: model for path, model in transformer.transformed_files.items()}
        root = models["pdu_circular_root.cdepl"]
        imported = models["pdu_circular_cluster.cdepl"]
        self.assertIsInstance(root, PduCdeplFile)
        self.assertIsInstance(imported, PduCdeplFile)
        self.assertIs(imported.cluster_deployments[0].channel_list[0], root.channel_deployments[0])

    def test_parse_and_transform_pdu_deployment_files(self) -> None:
        for suffix in (".fdepl", ".cdepl"):
            with self.subTest(suffix=suffix), TemporaryDirectory() as directory:
                source_path = Path(directory) / f"signals{suffix}"
                source_path.write_text(
                    "package example.deployment\n"
                    "partial_networks SampleNetworks { partial_network_basic SAMPLE_ON=2 }\n",
                    encoding="utf-8",
                )
                parser = make_parser(root_files=[source_path], dependency_files=[], pdu_enabled=True)
                transformer = FrancaFileGraphTransformer(parser.parse_files(), pdu_enabled=True)

                transformer.transform_files()

                model = transformer.transformed_files[Path(source_path.name)]
                self.assertIsInstance(model, PduCdeplFile)
                self.assertEqual(model.namespace.as_str, "example.deployment")
                self.assertEqual(len(model.partial_network_sets), 1)
                deployment = model.partial_network_sets[0]
                self.assertEqual(deployment.name.as_str, "SampleNetworks")
                self.assertEqual(deployment.members[0].name.as_str, "SAMPLE_ON")
                self.assertEqual(deployment.members[0].value, 2)
                self.assertIs(deployment.container, model)

    def test_parse_and_transform_component_and_unit_files(self) -> None:
        with TemporaryDirectory() as directory:
            component_path = Path(directory) / "components.fcdl"
            unit_path = Path(directory) / "units.fsdl"
            component_path.write_text(
                "package example.components\ndevice component SampleComponent {}\n",
                encoding="utf-8",
            )
            unit_path.write_text(
                'package example.units\nunit SampleUnit alias "sample-unit" alias "sample_#2" '
                'alias "Group/Part_Unit/Value_name"\n',
                encoding="utf-8",
            )
            parser = make_parser(root_files=[component_path, unit_path], dependency_files=[])
            transformer = FrancaFileGraphTransformer(parser.parse_files())

            transformer.transform_files()

            components = transformer.transformed_files[Path(component_path.name)]
            units = transformer.transformed_files[Path(unit_path.name)]
            self.assertIsInstance(components, FCDLFile)
            self.assertIsInstance(units, FSDLFile)
            self.assertEqual(components.namespace.as_str, "example.components")
            self.assertEqual(units.namespace.as_str, "example.units")
            self.assertEqual(len(components.components), 1)
            self.assertEqual(components.components[0].name.as_str, "SampleComponent")
            self.assertEqual(components.components[0].type, ComponentType.DEVICE)
            self.assertEqual(len(units.units), 1)
            self.assertEqual(next(iter(units.units.values())).name.as_str, "SampleUnit")
            self.assertEqual(next(iter(units.units.values())).aliases[0].as_str, "sample-unit")
            self.assertEqual(next(iter(units.units.values())).aliases[1].as_str, "sample_#2")
            self.assertEqual(next(iter(units.units.values())).aliases[2].as_str, "Group/Part_Unit/Value_name")

    def load_datatypes(self, target_name: str) -> dict[str, DataTypeBase]:
        runfiles_root = Path(os.environ["RUNFILES_DIR"])
        output_path = next(runfiles_root.rglob(f"{target_name}.pkl"))
        ModelRegistry.deserialize(output_path.read_bytes())
        return {
            element.name.as_str: element
            for element in ModelRegistry.get_all_datatypes().values()
            if isinstance(element, DataTypeBase) and element.name is not None
        }

    def test_parse_files_given_import_expect_registered_resolved_models(self) -> None:
        datatypes = self.load_datatypes("franca_file_graph_model_registry")

        root_value = datatypes["RootValue"]
        imported_value = datatypes["ImportedValue"]
        self.assertIsInstance(root_value, StructDataType)
        self.assertIsInstance(imported_value, StructDataType)
        self.assertIs(root_value.fields[0].data_type, imported_value)

    def test_parse_files_given_defined_macro_expect_only_enabled_model(self) -> None:
        datatypes = self.load_datatypes("franca_preprocessor_model_registry")

        self.assertIn("FeatureValue", datatypes)
        self.assertNotIn("FallbackValue", datatypes)

    def test_bazel_pdu_model_registry_is_readable(self) -> None:
        runfiles_root = Path(os.environ["RUNFILES_DIR"])
        output_path = next(runfiles_root.rglob("franca_pdu_model_registry.pkl"))
        ModelRegistry.deserialize(output_path.read_bytes())

    def test_transform_files_given_transform_error_expect_source_path_in_exception_note(self) -> None:
        file_path = Path("/workspace/interfaces/broken.fdepl")
        parsed_file = ParsedFile(file_path=file_path, parse_tree=Tree("start", []))
        transformer = FrancaFileGraphTransformer({file_path: parsed_file})

        with (
            patch(
                "score.parsers.franca_parser.transformer.file_graph_transformer.FDEPLTransformer.transform_file",
                side_effect=TypeError("unexpected transformer arguments"),
            ),
            self.assertRaisesRegex(TypeError, "unexpected transformer arguments") as context,
        ):
            transformer.transform_files()

        self.assertIn(str(file_path), context.exception.__notes__[0])


if __name__ == "__main__":
    unittest.main()
