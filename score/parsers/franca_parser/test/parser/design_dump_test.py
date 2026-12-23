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

"""Verify Bazel exposes both FIDL design artifacts."""

import importlib.util
import json
import unittest
from pathlib import Path

from score.ecu_model.model import ModelRegistry
from score.ecu_model.parsed_file_graph import ParsedFileGraph
from score.parsers.franca_parser.model.fidl.fidl_file import FIDLFileModel


class DesignDumpTest(unittest.TestCase):
    def test_mixed_filegroups_produce_design_and_deployment_models(self) -> None:
        directory = Path(__file__).parent
        self.addCleanup(ModelRegistry.elements.clear)
        ModelRegistry.deserialize((directory / "mixed_design_model.pkl").read_bytes(), validate_model=True)
        snapshot = next(iter(ModelRegistry.get_all_parsed_file_graphs().values()))
        self.assertEqual({path.name for path in snapshot.files}, {"common.fidl", "events.fidl", "service.fidl"})
        self.assertFalse(ModelRegistry.get_all_service_interfaces())

        ModelRegistry.deserialize((directory / "mixed_deployment_model.pkl").read_bytes(), validate_model=True)
        self.assertEqual(
            {
                service.design_element.fully_qualified_name
                for service in ModelRegistry.get_all_service_interfaces().values()
            },
            {"integration.service.Catalog", "integration.events.Notifications"},
        )

    def test_pickle_and_json_describe_same_registry(self) -> None:
        directory = Path(__file__).parent
        ModelRegistry.deserialize((directory / "fidl_design_model.pkl").read_bytes(), validate_model=True)
        self.addCleanup(ModelRegistry.elements.clear)
        parser_ids = {category: set(elements) for category, elements in ModelRegistry.elements.items()}
        ModelRegistry.deserialize((directory / "fidl_design_merged.pkl").read_bytes(), validate_model=True)
        for category, identities in parser_ids.items():
            self.assertEqual(set(ModelRegistry.elements[category]), identities)
        self.assertFalse(ModelRegistry.get_all_service_interfaces())
        document = json.loads((directory / "fidl_design_merged.json").read_text(encoding="utf-8"))
        self.assertEqual(set(document), set(ModelRegistry.elements))
        for category, elements in ModelRegistry.elements.items():
            self.assertEqual(set(document[category]), {str(identity) for identity in elements})
        snapshot = next(iter(ModelRegistry.elements["parsed_file_graphs"].values()))
        self.assertIsInstance(snapshot, ParsedFileGraph)
        self.assertEqual(len(snapshot.files), 1)
        files = document["parsed_file_graphs"][str(snapshot.id)]["files"]
        self.assertEqual(set(files), {str(path) for path in snapshot.files})
        file_model = next(iter(snapshot.files.values()))
        self.assertIsInstance(file_model, FIDLFileModel)
        self.assertEqual(
            file_model.file_path,
            Path("score/parsers/franca_parser/test/parser/test_data/registry_integration/common.fidl"),
        )
        payload = file_model.lookup_datatype_in_tc("integration.common.CommonTypes.Payload")
        self.assertIsNotNone(payload)
        self.assertIs(ModelRegistry.get_all_datatypes()[payload.id], payload)
        self.assertIn("_datatype_in_tc_index", files[str(file_model.file_path)])
        self.assertIsNone(importlib.util.find_spec("score.parsers.franca_parser.parser"))


if __name__ == "__main__":
    unittest.main()
