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

"""Exercise FIDL-only parsing independently of code generation."""

import json
import unittest
from contextlib import redirect_stderr
from dataclasses import dataclass
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from lark.exceptions import VisitError

from score.ecu_model.data_types.identifier import Identifier, QualifiedName
from score.ecu_model.model import ModelRegistry
from score.ecu_model.parsed_file_graph import ParsedFileGraph, ParsedFileGraphFile
from score.parsers.franca_parser.franca_model_parser_runner import main as _main
from score.parsers.franca_parser.model.fdepl.fdepl_file import FDEPLFileModel
from score.parsers.franca_parser.model.fidl.fidl_file import FIDLFileModel
from score.parsers.franca_parser.test.input_groups import (
    invoke_runner_with_legacy_file_arguments,
    make_parser,
)
from score.parsers.franca_parser.transformer.file_graph_transformer import FrancaFileGraphTransformer
from score.parsers.runner.load_and_merge import load_and_merge


def main(arguments: list[str]) -> None:
    invoke_runner_with_legacy_file_arguments(_main, arguments)


@dataclass
class OtherFile(ParsedFileGraphFile):
    marker: str


class DesignOnlyTest(unittest.TestCase):
    def setUp(self) -> None:
        ModelRegistry.elements.clear()
        self.addCleanup(ModelRegistry.elements.clear)

    def test_graph_retains_transformed_file_object(self) -> None:
        path = Path("system_description/test.fidl")
        file_model = FIDLFileModel(file_path=path, namespace=None)
        transformer = FrancaFileGraphTransformer({}, design_files={path: file_model})

        transformer.preserve_design()

        graph = next(iter(ModelRegistry.get_all_parsed_file_graphs().values()))
        self.assertIsInstance(graph, ParsedFileGraph)
        self.assertIs(graph.files[path], file_model)

    def test_graph_deduplicates_preloaded_models_by_logical_path(self) -> None:
        identity = Path("system_description/design.fidl")
        first = FIDLFileModel(file_path=identity, namespace=None)
        duplicate = FIDLFileModel(file_path=identity, namespace=None)
        graph = FrancaFileGraphTransformer(
            {},
            design_files={
                Path("ddad/system_description/design.fidl"): first,
                Path("spp/system_description/design.fidl"): duplicate,
            },
        )
        self.assertEqual(list(graph.transformed_files), [identity])
        self.assertIs(graph.transformed_files[identity], first)

    def test_graph_accepts_deployment_file_model(self) -> None:
        path = Path("test.fdepl")
        file_model = FDEPLFileModel(file_path=path, namespace=None)
        graph = ParsedFileGraph(files={path: file_model})

        ModelRegistry.deserialize(ModelRegistry.serialize(), validate_model=True)

        restored = ModelRegistry.get_all_parsed_file_graphs()[graph.id]
        self.assertIsInstance(restored, ParsedFileGraph)
        self.assertIsInstance(restored.files[path], FDEPLFileModel)

    def test_design_pickle_and_json_preserve_interfaces_and_references(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            common = root / "common.fidl"
            source = root / "service.fidl"
            common.write_text(
                "package demo\n"
                "typeCollection Types {\n"
                " enumeration Small { Zero = 0 Max = 255 }\n"
                " enumeration Wide { Value = 4194304 }\n"
                " enumeration Signed { Negative = -129 Positive = 128 }\n"
                " array Bytes of ByteBuffer[0,4]\n"
                " map Lookup { String to Wide }\n"
                " struct Payload { Lookup entries UInt16[3] samples Bytes buffers }\n"
                "}\n",
                encoding="utf-8",
            )
            source.write_text(
                'package demo\nimport "common.fidl"\n'
                "interface API { version { major 1 minor 0 } "
                "method send { in { Types.Payload payload } } "
                "broadcast update { out { Types.Wide value } } "
                "attribute Types.Small status }\n",
                encoding="utf-8",
            )
            output = root / "design.pkl"
            json_output = root / "design.json"
            main(
                [
                    "--src",
                    str(source),
                    "--dep",
                    str(common),
                    "--output",
                    str(output),
                    "--json-output",
                    str(json_output),
                    "--interface-design-only",
                ]
            )
            ModelRegistry.elements.clear()
            ModelRegistry.deserialize(output.read_bytes(), validate_model=True)
            self.assertFalse(ModelRegistry.get_all_service_interfaces())
            snapshot = next(iter(ModelRegistry.elements["parsed_file_graphs"].values()))
            self.assertIsInstance(snapshot, ParsedFileGraph)
            source_identity = Path("service.fidl")
            common_identity = Path("common.fidl")
            self.assertEqual(set(snapshot.files), {source_identity, common_identity})
            self.assertIsInstance(snapshot.files[source_identity], FIDLFileModel)
            interface = snapshot.files[source_identity].interfaces[0]
            self.assertEqual(interface.name.as_str, "API")
            self.assertEqual(len(interface.methods), 1)
            self.assertEqual(len(interface.broadcasts), 1)
            self.assertEqual(len(interface.attributes), 1)
            types = {
                datatype.name.as_str: datatype
                for datatype in ModelRegistry.get_all_datatypes().values()
                if datatype.name is not None
            }
            self.assertEqual((types["Small"].size, types["Small"].signed), (8, False))
            self.assertEqual((types["Wide"].size, types["Wide"].signed), (32, False))
            self.assertEqual((types["Signed"].size, types["Signed"].signed), (16, True))
            self.assertIs(interface.methods[next(iter(interface.methods))].inputs[0].data_type, types["Payload"])
            common_model = snapshot.files[common_identity]
            self.assertIsInstance(common_model, FIDLFileModel)
            self.assertIs(common_model.lookup_datatype_in_tc("demo.Types.Payload"), types["Payload"])

            document = json.loads(json_output.read_text(encoding="utf-8"))
            self.assertEqual(set(document), {"data_types", "parsed_file_graphs"})
            payload = document["data_types"][str(types["Payload"].id)]
            self.assertEqual(payload["fields"][0]["data_type"]["id"], str(types["Lookup"].id))
            serialized_snapshot = document["parsed_file_graphs"][str(snapshot.id)]
            self.assertEqual(serialized_snapshot["files"][str(source_identity)]["interfaces"][0]["name"], "API")

            load_and_merge([str(output)], validate_model=True)
            merged_snapshot = next(iter(ModelRegistry.get_all_parsed_file_graphs().values()))
            self.assertIsInstance(merged_snapshot, ParsedFileGraph)
            merged_type = merged_snapshot.files[common_identity].type_collections[0].datatypes[0]
            self.assertIs(ModelRegistry.get_all_datatypes()[merged_type.id], merged_type)

    def test_missing_array_maximum_is_rejected_in_design_only_mode(self) -> None:
        declarations = (
            "typeCollection Types { array Values of UInt8 }",
            "typeCollection Types { struct Payload { UInt8[] values } }",
            "interface API { version { major 1 minor 0 } method m { in { UInt8[] values } } }",
            "interface API { version { major 1 minor 0 } attribute UInt8[] values }",
        )
        for declaration in declarations:
            with self.subTest(declaration=declaration), TemporaryDirectory() as directory:
                ModelRegistry.elements.clear()
                root = Path(directory)
                source = root / "input.fidl"
                source.write_text(f"package demo\n{declaration}\n", encoding="utf-8")
                output = root / "design.pkl"
                with self.assertRaisesRegex(VisitError, "maximum array size"):
                    main(["--src", str(source), "--output", str(output), "--interface-design-only"])
                self.assertFalse(output.exists())

    def test_values_outside_supported_integer_range_are_rejected(self) -> None:
        for values in (
            "Value = 18446744073709551616",
            "Value = -9223372036854775809",
            "A = -1 B = 9223372036854775808",
        ):
            with self.subTest(values=values), TemporaryDirectory() as directory:
                ModelRegistry.elements.clear()
                root = Path(directory)
                source = root / "input.fidl"
                source.write_text(f"package demo\ntypeCollection Types {{ enumeration E {{ {values} }} }}")
                with self.assertRaisesRegex(ValueError, "exceed 64-bit"):
                    main(["--src", str(source), "--output", str(root / "design.pkl"), "--interface-design-only"])

    def test_enum_range_is_checked_when_declared(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "input.fidl"
            source.write_text(
                "package demo\ntypeCollection Types {\n"
                " enumeration E { Value = 18446744073709551616 }\n"
                " array Unbounded of UInt8\n"
                "}\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "exceed 64-bit"):
                main(["--src", str(source), "--output", str(root / "design.pkl"), "--interface-design-only"])

    def test_enum_inference_waits_for_complete_inheritance_chain(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            common = root / "common.fidl"
            source = root / "input.fidl"
            common.write_text(
                "package demo\ntypeCollection Shared { enumeration Parent { Value = 65536 } }\n",
                encoding="utf-8",
            )
            source.write_text(
                'package demo\nimport "common.fidl"\ntypeCollection Types {\n'
                " enumeration LocalChild extends LocalBase { Own = 1 }\n"
                " enumeration LocalBase { Value = 256 }\n"
                " enumeration Child extends Middle { Own = 1 }\n"
                " enumeration Middle extends Shared.Parent { Negative = -1 }\n"
                "}\n",
                encoding="utf-8",
            )
            parsed_files = make_parser([source], [common]).parse_files()
            graph = FrancaFileGraphTransformer(parsed_files, interface_design_only=True)
            graph._process_file(Path(source.name))

            types = {datatype.name.as_str: datatype for datatype in ModelRegistry.get_all_datatypes().values()}
            self.assertEqual((types["LocalChild"].size, types["LocalChild"].signed), (16, False))
            self.assertEqual((types["Child"].size, types["Child"].signed), (8, False))
            self.assertEqual((types["Middle"].size, types["Middle"].signed), (8, False))

            graph.transform_files()
            for name in ("Child", "Middle"):
                with self.subTest(name=name):
                    self.assertEqual((types[name].size, types[name].signed), (32, True))

    def test_enum_in_circularly_imported_file_is_resolved(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "base.fidl"
            child = root / "child.fidl"
            source.write_text(
                'package demo\nimport "child.fidl"\ntypeCollection Base { enumeration E { Value = 256 } }\n',
                encoding="utf-8",
            )
            child.write_text(
                'package demo\nimport "base.fidl"\n'
                "typeCollection Derived { enumeration E extends Base.E { Negative = -1 } }\n",
                encoding="utf-8",
            )
            parsed_files = make_parser([source], [child]).parse_files()
            graph = FrancaFileGraphTransformer(parsed_files, interface_design_only=True)
            graph._process_file(Path(source.name))
            types = {datatype.fully_qualified_name: datatype for datatype in ModelRegistry.get_all_datatypes().values()}
            self.assertEqual((types["demo.Derived.E"].size, types["demo.Derived.E"].signed), (8, False))

            graph.transform_files()
            self.assertEqual((types["demo.Derived.E"].size, types["demo.Derived.E"].signed), (16, True))

    def test_inherited_enum_values_can_exceed_supported_range(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "input.fidl"
            source.write_text(
                "package demo\ntypeCollection Types {\n"
                " enumeration Child extends Parent { Negative = -1 }\n"
                " enumeration Parent { Large = 9223372036854775808 }\n"
                "}\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "exceed 64-bit.*demo.Types.Child"):
                main(["--src", str(source), "--output", str(root / "design.pkl"), "--interface-design-only"])

    def test_circular_enum_inheritance_is_rejected(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "input.fidl"
            source.write_text(
                "package demo\ntypeCollection Types {\n"
                " enumeration A extends B { First = 1 }\n"
                " enumeration B extends A { Second = 2 }\n"
                "}\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "Circular enum inheritance"):
                main(["--src", str(source), "--output", str(root / "design.pkl"), "--interface-design-only"])

    def test_enum_boundaries_and_inherited_values(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "input.fidl"
            source.write_text(
                "package demo\ntypeCollection Types {\n"
                " enumeration U8 { A = 255 }\n"
                " enumeration U16 { A = 256 B = 65535 }\n"
                " enumeration U32 { A = 65536 B = 4294967295 }\n"
                " enumeration U64 { A = 4294967296 B = 18446744073709551615 }\n"
                " enumeration I8 { A = -128 B = 127 }\n"
                " enumeration I16 { A = -129 B = 32767 }\n"
                " enumeration I32 { A = -32769 B = 2147483647 }\n"
                " enumeration I64 { A = -2147483649 B = 9223372036854775807 }\n"
                " enumeration Derived extends U32 { C = 1 }\n"
                "}\n",
                encoding="utf-8",
            )
            main(["--src", str(source), "--output", str(root / "design.pkl"), "--interface-design-only"])
            types = {datatype.name.as_str: datatype for datatype in ModelRegistry.get_all_datatypes().values()}
            for name, size, signed in (
                ("U8", 8, False),
                ("U16", 16, False),
                ("U32", 32, False),
                ("U64", 64, False),
                ("I8", 8, True),
                ("I16", 16, True),
                ("I32", 32, True),
                ("I64", 64, True),
                ("Derived", 32, False),
            ):
                with self.subTest(name=name):
                    self.assertEqual((types[name].size, types[name].signed), (size, signed))

    def test_enum_backing_includes_forward_and_imported_extends_values(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            common = root / "common.fidl"
            source = root / "input.fidl"
            common.write_text(
                "package demo\ntypeCollection Shared { enumeration ImportedBase { Parent = 255 } }\n",
                encoding="utf-8",
            )
            source.write_text(
                'package demo\nimport "common.fidl"\n'
                "typeCollection Types {\n"
                " enumeration LocalDerived extends LocalBase { Own = 1 }\n"
                " enumeration ImportedDerived extends Shared.ImportedBase { Own = 256 }\n"
                " enumeration LocalBase { Parent = 256 }\n"
                "}\n",
                encoding="utf-8",
            )

            main(
                [
                    "--src",
                    str(source),
                    "--dep",
                    str(common),
                    "--output",
                    str(root / "design.pkl"),
                    "--interface-design-only",
                ]
            )

            types = {datatype.name.as_str: datatype for datatype in ModelRegistry.get_all_datatypes().values()}
            for name in ("LocalDerived", "ImportedDerived"):
                with self.subTest(name=name):
                    self.assertEqual((types[name].size, types[name].signed), (16, False))

    def test_enum_range_validation_runs_before_service_interface_creation(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "input.fidl"
            source.write_text(
                "package demo\n"
                "typeCollection Types { enumeration E { Value = 18446744073709551616 } }\n"
                "interface API { version { major 1 minor 0 } }\n",
                encoding="utf-8",
            )
            with (
                patch(
                    "score.parsers.franca_parser.transformer.file_graph_transformer.EcuModelBuilder."
                    "create_service_interfaces"
                ) as create_service_interfaces,
                self.assertRaisesRegex(ValueError, "exceed 64-bit"),
            ):
                main(["--src", str(source), "--output", str(root / "design.pkl"), "--interface-design-only"])
            create_service_interfaces.assert_not_called()

    def test_modes_require_a_source_of_the_selected_type(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            cases = (
                ("input.fdepl", ["--interface-design-only"], "FIDL"),
                (
                    "input.fidl",
                    ["--interface-depl-only", "--model-pickles", str(root / "design.pkl")],
                    "FDEPL or CDEPL",
                ),
                ("input.fcdl", ["--interface-design-only"], "FIDL"),
                (
                    "input.fsdl",
                    ["--interface-depl-only", "--model-pickles", str(root / "design.pkl")],
                    "FDEPL or CDEPL",
                ),
                (None, ["--interface-design-only"], "FIDL"),
                (
                    None,
                    ["--interface-depl-only", "--model-pickles", str(root / "design.pkl")],
                    "FDEPL or CDEPL",
                ),
            )
            for source, options, source_type in cases:
                with self.subTest(source=source, source_type=source_type):
                    arguments = ["--output", str(root / "output.pkl"), *options]
                    if source is None:
                        manifest = root / "empty.json"
                        manifest.write_text(json.dumps({"srcs": {}, "deps": {}}), encoding="utf-8")
                        arguments.extend(["--file-manifest", str(manifest)])
                    else:
                        arguments.extend(["--src", str(root / source)])
                    stderr = StringIO()
                    with redirect_stderr(stderr), self.assertRaises(SystemExit) as error:
                        main(arguments)
                    self.assertEqual(error.exception.code, 2)
                    self.assertIn(f"requires at least one {source_type} source", stderr.getvalue())

    def test_interface_mode_options_are_validated(self) -> None:
        cases = (
            (
                ["--interface-design-only", "--interface-depl-only"],
                "--interface-design-only and --interface-depl-only cannot be used together",
            ),
            (
                ["--interface-depl-only"],
                "--interface-depl-only requires exactly one model pickle",
            ),
            (
                [
                    "--interface-depl-only",
                    "--model-pickles",
                    "design-1.pkl",
                    "--model-pickles",
                    "design-2.pkl",
                ],
                "--interface-depl-only requires exactly one model pickle",
            ),
            (
                ["--model-pickles", "design.pkl"],
                "--model-pickles requires --interface-depl-only",
            ),
        )
        for options, message in cases:
            with self.subTest(options=options):
                stderr = StringIO()
                with redirect_stderr(stderr), self.assertRaises(SystemExit) as error:
                    main(["--src", "input.fidl", "--output", "output.pkl", *options])
                self.assertEqual(error.exception.code, 2)
                self.assertIn(message, stderr.getvalue())

    def test_design_only_selects_fidl_sources_and_dependencies(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "input.fidl"
            source.write_text("package demo\ntypeCollection Types { struct Payload { UInt8 value } }", encoding="utf-8")
            deployment = root / "missing.fdepl"
            deployment_dependency = root / "missing.cdepl"
            future_source = root / "missing.fcdl"
            future_dependency = root / "missing.fsdl"
            for use_manifest in (False, True):
                with self.subTest(use_manifest=use_manifest):
                    output = root / "design.pkl"
                    arguments = ["--output", str(output), "--interface-design-only"]
                    if use_manifest:
                        manifest = root / "manifest.json"
                        manifest.write_text(
                            json.dumps(
                                {
                                    "srcs": {
                                        str(root): ["input.fidl", "missing.fdepl", "missing.fcdl"],
                                    },
                                    "deps": {
                                        str(root): ["missing.cdepl", "missing.fsdl"],
                                    },
                                }
                            ),
                            encoding="utf-8",
                        )
                        arguments.extend(["--file-manifest", str(manifest), "--need-preprocessor"])
                    else:
                        arguments.extend(
                            [
                                "--src",
                                str(source),
                                "--src",
                                str(deployment),
                                "--src",
                                str(future_source),
                                "--dep",
                                str(deployment_dependency),
                                "--dep",
                                str(future_dependency),
                            ]
                        )
                    main(arguments)
                    ModelRegistry.deserialize(output.read_bytes(), validate_model=True)
                    snapshot = next(iter(ModelRegistry.get_all_parsed_file_graphs().values()))
                    self.assertEqual(set(snapshot.files), {Path("input.fidl")})
                    self.assertTrue(
                        any(
                            datatype.name is not None and datatype.name.as_str == "Payload"
                            for datatype in ModelRegistry.get_all_datatypes().values()
                        )
                    )
                    self.assertFalse(ModelRegistry.get_all_service_interfaces())

    def test_default_mode_accepts_deployment_dependency(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "input.fidl"
            dependency = root / "unused.fdepl"
            output = root / "model.pkl"
            source.write_text("package demo", encoding="utf-8")
            dependency.write_text("package demo", encoding="utf-8")
            main(["--src", str(source), "--dep", str(dependency), "--output", str(output)])
            self.assertTrue(output.exists())

    def test_default_mode_rejects_unsupported_source(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "input.unsupported"
            source.write_text("package demo", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Unsupported Franca source type"):
                main(["--src", str(source), "--output", str(root / "model.pkl")])

    def test_default_mode_keeps_existing_fidl_behavior(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "input.fidl"
            source.write_text(
                "package demo\ntypeCollection Types { array Unbounded of UInt8 enumeration E { Value = 256 } }",
                encoding="utf-8",
            )
            output = root / "model.pkl"
            main(["--src", str(source), "--output", str(output)])
            ModelRegistry.deserialize(output.read_bytes(), validate_model=True)
            self.assertNotIn("parsed_file_graphs", ModelRegistry.elements)
            types = {datatype.name.as_str: datatype for datatype in ModelRegistry.get_all_datatypes().values()}
            self.assertIsNone(types["Unbounded"].dimension_max)
            self.assertEqual(types["E"].size, 8)

    def test_depl_only_uses_last_model_for_duplicate_design_paths(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            fidl = root / "service.fidl"
            fdepl = root / "service.fdepl"
            design_pickle = root / "design.pkl"
            fidl.write_text(
                "package demo\ninterface API { version { major 1 minor 0 } method get {} }\n",
                encoding="utf-8",
            )
            fdepl.write_text(
                'package demo.deployment\nimport "service.fidl"\n'
                "specification someip { for interfaces { SomeIpServiceID: Integer; } }\n"
                "define someip for interface demo.API { SomeIpServiceID = 40 }\n",
                encoding="utf-8",
            )
            main(["--src", str(fidl), "--output", str(design_pickle), "--interface-design-only"])
            snapshot = next(iter(ModelRegistry.get_all_parsed_file_graphs().values()))
            self.assertIsInstance(snapshot, ParsedFileGraph)
            path = Path("service.fidl")
            file_model = snapshot.files[path]
            snapshot.files[path] = FIDLFileModel(file_path=path, namespace=None)
            ParsedFileGraph(files={path: file_model})
            design_pickle.write_bytes(ModelRegistry.serialize())

            main(
                [
                    "--src",
                    str(fdepl),
                    "--output",
                    str(root / "deployment.pkl"),
                    "--interface-depl-only",
                    "--model-pickles",
                    str(design_pickle),
                ]
            )

            self.assertEqual(len(ModelRegistry.get_all_service_interfaces()), 1)

    def test_depl_only_uses_design_pickle_without_reparsing_fidl(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            fidl = root / "service.fidl"
            fdepl = root / "service.fdepl"
            design_pickle = root / "design.pkl"
            deployment_pickle = root / "deployment.pkl"
            fidl.write_text(
                "package demo\n"
                "typeCollection Types { struct Payload { UInt32 value } }\n"
                "interface API { version { major 1 minor 0 } "
                "method get { out { Types.Payload payload } } }\n",
                encoding="utf-8",
            )
            fdepl.write_text(
                'package demo.deployment\nimport "service.fidl"\n'
                "specification someip { for interfaces { SomeIpServiceID: Integer; } }\n"
                "define someip for typeCollection demo.Types {}\n"
                "define someip for interface demo.API { SomeIpServiceID = 40 }\n",
                encoding="utf-8",
            )

            main(["--src", str(fidl), "--output", str(design_pickle), "--interface-design-only"])
            other_path = root / "other.proto"
            other_graph = ParsedFileGraph(files={other_path: OtherFile(file_path=other_path, marker="retained")})
            design_pickle.write_bytes(ModelRegistry.serialize())
            fidl.unlink()
            cdepl = root / "service.cdepl"
            cdepl.write_text(fdepl.read_text(encoding="utf-8"), encoding="utf-8")
            future_source = root / "missing.fcdl"
            future_dependency = root / "missing.fsdl"
            for source in (fdepl, cdepl):
                for use_manifest in (False, True):
                    with self.subTest(source=source, use_manifest=use_manifest):
                        arguments = [
                            "--output",
                            str(deployment_pickle),
                            "--interface-depl-only",
                            "--model-pickles",
                            str(design_pickle),
                        ]
                        if use_manifest:
                            manifest = root / "manifest.json"
                            manifest.write_text(
                                json.dumps(
                                    {
                                        "srcs": {
                                            str(root): [
                                                source.name,
                                                fidl.name,
                                                future_source.name,
                                            ],
                                        },
                                        "deps": {
                                            str(root): ["unused.fidl", future_dependency.name],
                                        },
                                    }
                                ),
                                encoding="utf-8",
                            )
                            arguments.extend(["--file-manifest", str(manifest), "--need-preprocessor"])
                        else:
                            arguments.extend(
                                [
                                    "--src",
                                    str(source),
                                    "--src",
                                    str(fidl),
                                    "--src",
                                    str(future_source),
                                    "--dep",
                                    str(root / "unused.fidl"),
                                    "--dep",
                                    str(future_dependency),
                                ]
                            )
                        main(arguments)
                        self.assertTrue(ModelRegistry.get_all_service_interfaces())

            ModelRegistry.deserialize(deployment_pickle.read_bytes(), validate_model=True)
            self.assertTrue(ModelRegistry.get_all_service_interfaces())
            self.assertTrue(ModelRegistry.get_all_parsed_file_graphs())
            restored_graph = ModelRegistry.get_all_parsed_file_graphs()[other_graph.id]
            self.assertIsInstance(restored_graph, ParsedFileGraph)
            self.assertIsInstance(restored_graph.files[other_path], OtherFile)
            self.assertEqual(restored_graph.files[other_path].marker, "retained")
            self.assertEqual(
                restored_graph.model_dump(mode="json", serialize_as_any=True)["files"][str(other_path)]["marker"],
                "retained",
            )
            payload = next(
                datatype
                for datatype in ModelRegistry.get_all_datatypes().values()
                if datatype.name is not None and datatype.name.as_str == "Payload"
            )
            service = next(iter(ModelRegistry.get_all_service_interfaces().values()))
            method = next(iter(service.design_element.methods.values()))
            self.assertIs(method.outputs[0].data_type, payload)

    def test_depl_only_loads_relative_design_path(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            fidl = root / "service.fidl"
            fdepl = root / "service.fdepl"
            design = root / "design.pkl"
            output = root / "deployment.pkl"
            fidl.write_text(
                "package demo\ntypeCollection Types { struct Payload { UInt32 value } }\n",
                encoding="utf-8",
            )
            fdepl.write_text(
                'package demo.deployment\nimport "service.fidl"\n'
                "specification someip {}\n"
                "define someip for typeCollection demo.Types {}\n",
                encoding="utf-8",
            )
            main(["--src", str(fidl), "--output", str(design), "--interface-design-only"])
            snapshot = next(iter(ModelRegistry.get_all_parsed_file_graphs().values()))
            relative = Path("service.fidl")
            self.assertIn(relative, snapshot.files)
            self.assertEqual(snapshot.files[relative].file_path, relative)
            design.write_bytes(ModelRegistry.serialize())
            fidl.unlink()

            main(
                [
                    "--src",
                    str(fdepl),
                    "--output",
                    str(output),
                    "--interface-depl-only",
                    "--model-pickles",
                    str(design),
                ]
            )

            self.assertTrue(output.exists())
            ModelRegistry.elements.clear()
            ModelRegistry.deserialize(output.read_bytes(), validate_model=True)
            snapshot = next(iter(ModelRegistry.get_all_parsed_file_graphs().values()))
            self.assertIn(relative, snapshot.files)
            self.assertEqual(snapshot.files[relative].file_path, relative)

    def test_depl_only_resolves_logical_relative_imports_across_roots(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            design_root = root / "design"
            deployment_root = root / "deployment"
            fidl_files = []
            for name in ("a", "b"):
                fidl = design_root / name / "service.fidl"
                fidl.parent.mkdir(parents=True)
                fidl.write_text(
                    f"package demo.{name}\ninterface API {{ version {{ major 1 minor 0 }} }}\n",
                    encoding="utf-8",
                )
                fidl_files.append(fidl)
            design_manifest = root / "design.json"
            design_manifest.write_text(
                json.dumps(
                    {
                        "srcs": {
                            str(design_root): [f"{path.parent.name}/service.fidl" for path in fidl_files],
                        },
                        "deps": {},
                    }
                ),
                encoding="utf-8",
            )
            design_pickle = root / "design.pkl"
            main(["--file-manifest", str(design_manifest), "--output", str(design_pickle), "--interface-design-only"])
            for fidl in fidl_files:
                fidl.unlink()

            for name, import_uri, target in (
                ("a", "service.fidl", "a"),
                ("b", "service.fidl", "b"),
                ("nested", "../a/service.fidl", "a"),
            ):
                with self.subTest(name=name):
                    fdepl = deployment_root / name / "service.fdepl"
                    fdepl.parent.mkdir(parents=True)
                    fdepl.write_text(
                        f'package demo.deployment\nimport "{import_uri}"\n'
                        "specification someip { for interfaces { SomeIpServiceID: Integer; } }\n"
                        f"define someip for interface demo.{target}.API {{ SomeIpServiceID = 40 }}\n",
                        encoding="utf-8",
                    )
                    manifest = root / f"{name}.json"
                    manifest.write_text(
                        json.dumps(
                            {
                                "srcs": {
                                    str(deployment_root): [f"{name}/service.fdepl"],
                                },
                                "deps": {},
                            }
                        ),
                        encoding="utf-8",
                    )
                    output = root / f"{name}.pkl"
                    main(
                        [
                            "--file-manifest",
                            str(manifest),
                            "--output",
                            str(output),
                            "--interface-depl-only",
                            "--model-pickles",
                            str(design_pickle),
                        ]
                    )
                    ModelRegistry.deserialize(output.read_bytes(), validate_model=True)
                    service = next(iter(ModelRegistry.get_all_service_interfaces().values()))
                    self.assertEqual(service.design_element.fully_qualified_name, f"demo.{target}.API")

    def test_depl_only_uses_grouped_manifest_and_design_pickle(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            design_root, deployment_root = root / "design", root / "deployment"
            fidl = design_root / "a" / "service.fidl"
            fidl.parent.mkdir(parents=True)
            fidl.write_text("package demo\ninterface API { version { major 1 minor 0 } }\n", encoding="utf-8")
            other = design_root / "b" / "service.fidl"
            other.parent.mkdir(parents=True)
            other.write_text("package other\ninterface API { version { major 1 minor 0 } }\n", encoding="utf-8")
            output = root / "design.pkl"
            main(
                [
                    "--src",
                    str(fidl),
                    "--src",
                    str(other),
                    "--import-root",
                    str(design_root),
                    "--output",
                    str(output),
                    "--interface-design-only",
                ]
            )
            snapshot = next(iter(ModelRegistry.get_all_parsed_file_graphs().values()))
            model = snapshot.files[Path("a/service.fidl")]
            self.assertEqual(model.file_path, Path("a/service.fidl"))
            fdepl = deployment_root / "a" / "service.fdepl"
            fdepl.parent.mkdir(parents=True)
            fdepl.write_text(
                'package demo.deployment\nimport "service.fidl"\n'
                "specification someip { for interfaces { SomeIpServiceID: Integer; } }\n"
                "define someip for interface demo.API { SomeIpServiceID = 40 }\n",
                encoding="utf-8",
            )
            manifest = root / "deployment_manifest.json"
            manifest.write_text(
                json.dumps(
                    {
                        "srcs": {str(deployment_root): ["a/service.fdepl"]},
                        "deps": {},
                    }
                ),
                encoding="utf-8",
            )
            arguments = [
                "--file-manifest",
                str(manifest),
                "--output",
                str(root / "deployment.pkl"),
                "--json-output",
                str(root / "deployment.json"),
                "--interface-depl-only",
                "--model-pickles",
                str(output),
            ]
            main(arguments)
            self.assertEqual(len(ModelRegistry.get_all_service_interfaces()), 1)

            ModelRegistry.deserialize(output.read_bytes(), validate_model=True)
            snapshot = next(iter(ModelRegistry.get_all_parsed_file_graphs().values()))
            output.write_bytes(ModelRegistry.serialize())
            main(arguments)
            self.assertEqual(len(ModelRegistry.get_all_service_interfaces()), 1)
            self.assertIn("parsed_file_graphs", json.loads((root / "deployment.json").read_text(encoding="utf-8")))

    def test_depl_only_uses_design_model_by_repository_relative_identity(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            identity = Path("a/service.fidl")
            model = FIDLFileModel(
                file_path=identity,
                namespace=QualifiedName((Identifier("demo"), Identifier("first"))),
            )
            ParsedFileGraph(files={identity: model})
            design = root / "design.pkl"
            design.write_bytes(ModelRegistry.serialize())
            fdepl = root / "deployment" / "a" / "service.fdepl"
            fdepl.parent.mkdir(parents=True)
            fdepl.write_text('package demo\nimport "service.fidl"\n', encoding="utf-8")
            manifest = root / "deployment.json"
            manifest.write_text(
                json.dumps(
                    {
                        "srcs": {str(root / "deployment"): ["a/service.fdepl"]},
                        "deps": {},
                    }
                ),
                encoding="utf-8",
            )
            main(
                [
                    "--file-manifest",
                    str(manifest),
                    "--output",
                    str(root / "output.pkl"),
                    "--interface-depl-only",
                    "--model-pickles",
                    str(design),
                ]
            )
            graph = next(iter(ModelRegistry.get_all_parsed_file_graphs().values()))
            self.assertIn(Path("a/service.fidl"), graph.files)
            self.assertEqual(graph.files[Path("a/service.fidl")].namespace.as_str, "demo.first")

    def test_depl_only_preserves_repository_relative_design_identity(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            relative = Path("system_description/service.fidl")
            ParsedFileGraph(
                files={
                    relative: FIDLFileModel(file_path=relative, namespace=None),
                }
            )
            design = root / "design.pkl"
            design.write_bytes(ModelRegistry.serialize())
            fdepl = root / "deployment" / "system_description" / "service.fdepl"
            fdepl.parent.mkdir(parents=True)
            fdepl.write_text('package demo\nimport "service.fidl"\n', encoding="utf-8")
            manifest = root / "deployment.json"
            manifest.write_text(
                json.dumps(
                    {
                        "srcs": {
                            str(root / "deployment"): ["system_description/service.fdepl"],
                        },
                        "deps": {},
                    }
                ),
                encoding="utf-8",
            )
            main(
                [
                    "--file-manifest",
                    str(manifest),
                    "--output",
                    str(root / "output.pkl"),
                    "--interface-depl-only",
                    "--model-pickles",
                    str(design),
                ]
            )
            graph = next(iter(ModelRegistry.get_all_parsed_file_graphs().values()))
            self.assertIn(relative, graph.files)

    def test_depl_only_reports_missing_snapshot_before_parsing_deployment(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            invalid_depl = root / "invalid.fdepl"
            invalid_depl.write_text("not valid Franca", encoding="utf-8")
            empty_pickle = root / "empty.pkl"
            empty_pickle.write_bytes(ModelRegistry.serialize())
            stderr = StringIO()
            with redirect_stderr(stderr), self.assertRaises(SystemExit) as error:
                main(
                    [
                        "--src",
                        str(invalid_depl),
                        "--output",
                        str(root / "output.pkl"),
                        "--interface-depl-only",
                        "--model-pickles",
                        str(empty_pickle),
                    ]
                )
            self.assertEqual(error.exception.code, 2)
            self.assertIn("does not contain a parsed file graph", stderr.getvalue())
            self.assertNotIn("while parsing", stderr.getvalue())

    def test_depl_only_rejects_graphs_without_fidl_files(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            invalid_depl = root / "invalid.fdepl"
            invalid_depl.write_text("not valid Franca", encoding="utf-8")
            other_path = root / "other.proto"
            ParsedFileGraph(files={other_path: OtherFile(file_path=other_path, marker="other")})
            design_pickle = root / "model.pkl"
            design_pickle.write_bytes(ModelRegistry.serialize())
            stderr = StringIO()
            with redirect_stderr(stderr), self.assertRaises(SystemExit) as error:
                main(
                    [
                        "--src",
                        str(invalid_depl),
                        "--output",
                        str(root / "output.pkl"),
                        "--interface-depl-only",
                        "--model-pickles",
                        str(design_pickle),
                    ]
                )
            self.assertEqual(error.exception.code, 2)
            self.assertIn("contains no FIDL files in its parsed file graphs", stderr.getvalue())
            self.assertNotIn("while parsing", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
