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

import json
import os
import pickle
import subprocess
import tempfile
import unittest
from dataclasses import dataclass
from pathlib import Path
from runpy import run_path
from types import SimpleNamespace
from unittest.mock import patch
from uuid import UUID

from score.ecu_model.common.version import Version
from score.ecu_model.communication.service_interface import (
    Broadcast,
    InterfaceDefinition,
    ServiceInterface,
)
from score.ecu_model.data_types.common import DataTypeSource
from score.ecu_model.data_types.struct import StructDataType
from score.ecu_model.model import ModelRegistry, RegisteredModelElement
from score.ecu_model.parsed_file_graph import ParsedFileGraph, ParsedFileGraphFile
from score.parsers.runner.load_and_merge import load_and_merge
from score.parsers.runner.run_load_and_merge import _stringify_keys, main


class TestLoadAndMerge(unittest.TestCase):
    def setUp(self) -> None:
        self.saved_registry = dict(ModelRegistry.elements)
        ModelRegistry.elements.clear()
        self.addCleanup(self.restore_registry)
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        self.directory = Path(temporary_directory.name)

    def restore_registry(self) -> None:
        ModelRegistry.elements.clear()
        ModelRegistry.elements.update(self.saved_registry)

    def write_registry(self, name: str, element: RegisteredModelElement) -> str:
        ModelRegistry.elements.clear()
        ModelRegistry.register(element)
        path = self.directory / name
        path.write_bytes(ModelRegistry.serialize())
        return str(path)

    def write_empty_registry(self) -> str:
        ModelRegistry.elements.clear()
        path = self.directory / "empty-input.pkl"
        path.write_bytes(ModelRegistry.serialize())
        return str(path)

    @staticmethod
    def datatype(name: str) -> StructDataType:
        return StructDataType(name=name, source_kind=DataTypeSource.FRANCA)

    @staticmethod
    def service_interface(name: str) -> ServiceInterface:
        return ServiceInterface(
            name=name,
            design_element=InterfaceDefinition(name=f"{name}Design", version=Version()),
        )

    def run_merge(self, inputs: list[str], name: str) -> Path:
        output = self.directory / name
        arguments = [
            os.environ["MERGE_RUNNER"],
            "--output",
            str(output),
            "--text-output",
            str(output.with_suffix(".json")),
        ]
        for registry_path in inputs:
            arguments.extend(["--registry-pickle", registry_path])
        completed = subprocess.run(arguments, capture_output=True, text=True, check=False)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        return output

    def test_merges_arbitrary_number_of_registries(self) -> None:
        elements = [self.datatype(f"Type{index}") for index in range(3)] + [
            self.service_interface(f"Service{index}") for index in range(2)
        ]
        inputs = [self.write_registry(f"parser_{index}.pkl", element) for index, element in enumerate(elements)]

        result = load_and_merge(inputs, validate_model=True)

        expected_datatypes = {element.id: element for element in elements[:3]}
        expected_services = {element.id: element for element in elements[3:]}
        self.assertEqual(
            ModelRegistry.elements,
            {
                "data_types": expected_datatypes,
                "service_interfaces": expected_services,
            },
        )
        self.assertIs(result, ModelRegistry.elements)
        self.assertEqual(result, {"data_types": expected_datatypes, "service_interfaces": expected_services})

    def test_single_registry(self) -> None:
        element = self.datatype("Single")
        registry = self.write_registry("single.pkl", element)

        load_and_merge([registry])

        self.assertEqual(
            ModelRegistry.elements,
            {"data_types": {element.id: element}, "service_interfaces": {}},
        )

    def test_graphs_are_preserved_without_merging_files(self) -> None:
        path = Path("shared.fidl")
        first = ParsedFileGraph(files={path: ParsedFileGraphFile(file_path=path)})
        first_input = self.write_registry("first.pkl", first)
        second = ParsedFileGraph(files={path: ParsedFileGraphFile(file_path=path)})
        second_input = self.write_registry("second.pkl", second)

        load_and_merge([first_input, second_input], validate_model=True)

        graphs = ModelRegistry.get_all_parsed_file_graphs()
        self.assertEqual(set(graphs), {first.id, second.id})
        for graph in graphs.values():
            self.assertIsInstance(graph, ParsedFileGraph)
            self.assertEqual(set(graph.files), {path})

    def test_empty_list_clears_registry(self) -> None:
        self.datatype("Stale")

        self.assertEqual(load_and_merge([]), {"data_types": {}, "service_interfaces": {}})
        self.assertEqual(ModelRegistry.elements, {"data_types": {}, "service_interfaces": {}})

    def test_missing_file_is_rejected(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "Registry pickle file missing"):
            load_and_merge([str(self.directory / "missing.pkl")])

    def test_duplicate_element_ids_are_rejected(self) -> None:
        element = self.datatype("Repeated")
        first = self.write_registry("first.pkl", element)
        second = self.write_registry("second.pkl", element)

        with self.assertRaisesRegex(RuntimeError, "Duplicate model element ID"):
            load_and_merge([first, second])

    def test_cli_merges_model_types_into_final_result(self) -> None:
        datatype = self.datatype("Speed")
        design = InterfaceDefinition(
            name="Vehicle",
            version=Version(),
            broadcasts={"Changed": Broadcast(name="Changed")},
        )
        service = ServiceInterface(
            name="VehicleDeployment",
            design_element=design,
            broadcast_deployment_properties={name: {} for name in design.broadcasts},
        )
        elements = [datatype, service]
        inputs = [self.write_registry(f"parser_{index}.pkl", element) for index, element in enumerate(elements)]

        output = self.run_merge(inputs, "merged.pkl")

        result = pickle.loads(output.read_bytes())
        self.assertEqual(
            result,
            {"data_types": {datatype.id: datatype}, "service_interfaces": {service.id: service}},
        )
        text = json.loads(output.with_suffix(".json").read_text(encoding="utf-8"))
        self.assertEqual(set(text), {"data_types", "service_interfaces"})
        self.assertEqual(set(text["data_types"]), {str(datatype.id)})
        self.assertEqual(set(text["service_interfaces"]), {str(service.id)})
        self.assertEqual(text, json.loads(json.dumps(_stringify_keys(result), default=str)))

    def test_cli_final_result_can_be_merged_again(self) -> None:
        element = self.datatype("Parser")
        registry = self.write_registry("parser.pkl", element)
        output = self.run_merge([registry], "merged.pkl")

        self.assertEqual(load_and_merge([str(output)]), pickle.loads(output.read_bytes()))

    def test_cli_rejects_empty_list(self) -> None:
        arguments = [
            os.environ["MERGE_RUNNER"],
            "--output",
            str(self.directory / "empty.pkl"),
        ]
        completed = subprocess.run(arguments, capture_output=True, text=True, check=False)

        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("at least one parser input is required", completed.stderr)

    def invoke_main(self, arguments: list[str], workspace: str = "") -> None:
        with (
            patch.dict(os.environ, {"BUILD_WORKSPACE_DIRECTORY": workspace}),
            patch("sys.argv", ["run_load_and_merge", *arguments]),
        ):
            main()

    def test_main_merges_repeated_inputs_and_creates_output_directories(self) -> None:
        first = self.datatype("First")
        second = self.datatype("Second")
        first_input = self.write_registry("first.pkl", first)
        second_input = self.write_registry("second.pkl", second)
        output = self.directory / "binary" / "merged.pkl"
        text_output = self.directory / "text" / "merged.json"

        self.invoke_main(
            [
                "--registry-pickle",
                first_input,
                "--registry-pickle",
                second_input,
                "--output",
                str(output),
                "--text-output",
                str(text_output),
            ]
        )

        expected_datatypes = {first.id: first, second.id: second}
        self.assertEqual(
            pickle.loads(output.read_bytes()),
            {"data_types": expected_datatypes, "service_interfaces": {}},
        )
        self.assertEqual(
            ModelRegistry.elements,
            {"data_types": expected_datatypes, "service_interfaces": {}},
        )
        text = json.loads(text_output.read_text(encoding="utf-8"))
        self.assertEqual(set(text["data_types"]), {str(first.id), str(second.id)})

    def test_main_without_text_output_writes_only_pickle(self) -> None:
        output = self.directory / "binary" / "empty.pkl"

        self.invoke_main(["--registry-pickle", self.write_empty_registry(), "--output", str(output)])

        self.assertEqual(pickle.loads(output.read_bytes()), {"data_types": {}, "service_interfaces": {}})
        self.assertEqual(list(output.parent.iterdir()), [output])

    def test_main_resolves_relative_outputs_against_workspace(self) -> None:
        self.invoke_main(
            [
                "--registry-pickle",
                self.write_empty_registry(),
                "--output",
                "binary/merged.pkl",
                "--text-output",
                "text/merged.json",
            ],
            workspace=str(self.directory),
        )

        self.assertEqual(
            pickle.loads((self.directory / "binary/merged.pkl").read_bytes()),
            {"data_types": {}, "service_interfaces": {}},
        )
        self.assertEqual(
            json.loads((self.directory / "text/merged.json").read_text(encoding="utf-8")),
            {"data_types": {}, "service_interfaces": {}},
        )

    def test_main_preserves_absolute_outputs_with_workspace(self) -> None:
        output = self.directory / "absolute" / "merged.pkl"
        text_output = self.directory / "absolute" / "merged.json"
        workspace = self.directory / "workspace"

        self.invoke_main(
            [
                "--registry-pickle",
                self.write_empty_registry(),
                "--output",
                str(output),
                "--text-output",
                str(text_output),
            ],
            workspace=str(workspace),
        )

        self.assertEqual(pickle.loads(output.read_bytes()), {"data_types": {}, "service_interfaces": {}})
        self.assertTrue(text_output.is_file())
        self.assertFalse(workspace.exists())

    def test_main_workspace_without_text_output(self) -> None:
        self.invoke_main(
            ["--registry-pickle", self.write_empty_registry(), "--output", "merged.pkl"],
            workspace=str(self.directory),
        )

        self.assertEqual(
            pickle.loads((self.directory / "merged.pkl").read_bytes()),
            {"data_types": {}, "service_interfaces": {}},
        )

    def test_main_requires_output_argument(self) -> None:
        with patch("sys.stderr"), self.assertRaises(SystemExit) as raised:
            self.invoke_main([])

        self.assertEqual(raised.exception.code, 2)

    def test_main_propagates_invalid_input_without_writing_output(self) -> None:
        output = self.directory / "merged.pkl"

        with self.assertRaisesRegex(RuntimeError, "Registry pickle file missing"):
            self.invoke_main(["--registry-pickle", str(self.directory / "missing.pkl"), "--output", str(output)])

        self.assertFalse(output.exists())

    def test_script_entry_point_writes_final_result(self) -> None:
        output = self.directory / "script.pkl"
        script = Path(__file__).parents[1] / "run_load_and_merge.py"

        with (
            patch.dict(os.environ, {"BUILD_WORKSPACE_DIRECTORY": ""}),
            patch(
                "sys.argv",
                [str(script), "--registry-pickle", self.write_empty_registry(), "--output", str(output)],
            ),
        ):
            run_path(str(script), run_name="__main__")

        self.assertEqual(pickle.loads(output.read_bytes()), {"data_types": {}, "service_interfaces": {}})


class TestStringifyKeys(unittest.TestCase):
    def test_primitive_values_are_preserved(self) -> None:
        for value in [None, True, False, 0, 42, 1.25, "text"]:
            with self.subTest(value=value):
                self.assertIs(_stringify_keys(value), value)

    def test_dictionary_keys_are_stringified_recursively(self) -> None:
        identifier = UUID(int=1)

        self.assertEqual(_stringify_keys({identifier: {2: "value"}}), {str(identifier): {"2": "value"}})

    def test_sequence_types_are_converted_to_lists(self) -> None:
        for value in [[1, 2], (1, 2), {1, 2}, frozenset({1, 2})]:
            with self.subTest(value=value):
                converted = _stringify_keys(value)
                self.assertIsInstance(converted, list)
                self.assertCountEqual(converted, [1, 2])

    def test_dataclass_fields_are_converted_recursively(self) -> None:
        @dataclass
        class Record:
            payload: object

        self.assertEqual(_stringify_keys(Record({1: ("value",)})), {"payload": {"1": ["value"]}})

    def test_pydantic_fields_are_converted_recursively(self) -> None:
        event = Broadcast(name="Event")

        self.assertEqual(
            _stringify_keys(event),
            {
                "id": event.id,
                "description": "",
                "name": {"root": "Event"},
                "outputs": [],
                "selective": False,
            },
        )

    def test_object_attributes_are_converted_recursively(self) -> None:
        self.assertEqual(_stringify_keys(SimpleNamespace(payload={1: (2,)})), {"payload": {"1": [2]}})

    def test_unsupported_value_is_preserved_for_json_fallback(self) -> None:
        identifier = UUID(int=1)

        self.assertIs(_stringify_keys(identifier), identifier)

    def test_cycles_are_marked(self) -> None:
        cyclic: list[object] = []
        cyclic.append(cyclic)

        self.assertEqual(_stringify_keys(cyclic), ["..."])

    def test_shared_values_are_not_mistaken_for_cycles(self) -> None:
        shared = {1: "value"}
        active_object_ids: set[int] = set()

        self.assertEqual(_stringify_keys([shared, shared], active_object_ids), [{"1": "value"}, {"1": "value"}])
        self.assertEqual(active_object_ids, set())


if __name__ == "__main__":
    unittest.main()
