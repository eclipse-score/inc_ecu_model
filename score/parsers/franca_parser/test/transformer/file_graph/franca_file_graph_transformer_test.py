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

from score.ecu_model.data_types.common import DataTypeBase
from score.ecu_model.data_types.struct import StructDataType
from score.ecu_model.model import ModelRegistry
from score.parsers.franca_parser.model.cdepl.pdu.pdu_cdepl_file import PduCdeplFile
from score.parsers.franca_parser.model.fcdl.components import ComponentType
from score.parsers.franca_parser.model.fcdl.fcdl_file import FCDLFile
from score.parsers.franca_parser.model.fsdl.fsdl_file import FSDLFile
from score.parsers.franca_parser.model.parsed_file import ParsedFile
from score.parsers.franca_parser.test.input_groups import make_parser
from score.parsers.franca_parser.transformer.file_graph_transformer import FrancaFileGraphTransformer


class FrancaParserIntegrationTest(unittest.TestCase):
    """Verify Bazel parser actions produce the model-registry contract."""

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
