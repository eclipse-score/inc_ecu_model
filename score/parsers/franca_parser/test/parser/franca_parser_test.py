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

"""Behavior tests for FIDL parsing and import discovery."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from lark import UnexpectedInput
from lark.exceptions import VisitError

import score.parsers.franca_parser as franca_parser
from score.parsers.franca_parser.deployment_property_applier import DeploymentPropertyApplier
from score.parsers.franca_parser.model.parsed_file import ParsedFile
from score.parsers.franca_parser.parser import FrancaParser
from score.parsers.franca_parser.transformer.fdepl_transformer import FDEPLTransformer
from score.parsers.franca_parser.transformer.fidl_transformer import FIDLTransformer
from score.parsers.franca_parser.transformer.file_graph_transformer import FrancaFileGraphTransformer

TEST_DATA_DIRECTORY = Path(__file__).parent / "test_data"


class FrancaParserTest(unittest.TestCase):
    """Verify parsing and import-discovery behavior."""

    def test_fcdl_fsdl_parse_declarations_and_discover_transitive_imports(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory) / "root.fcdl"
            signals = Path(directory) / "signals.fsdl"
            design = Path(directory) / "design.fidl"
            root.write_text(
                'package example import example.signals.* from "signals.fsdl" component Vehicle {}',
                encoding="utf-8",
            )
            signals.write_text(
                'package example.signals import example.types.* from "design.fidl" unit Metres',
                encoding="utf-8",
            )
            design.write_text("package example.types", encoding="utf-8")
            files = FrancaParser([root], [signals, design]).parse_files()
            self.assertEqual(set(files), {root.resolve(), signals.resolve(), design.resolve()})
            self.assertEqual(files[root.resolve()].imports[0].file_path, signals.resolve())
            self.assertEqual(files[signals.resolve()].imports[0].file_path, design.resolve())
            self.assertTrue(list(files[root.resolve()].parse_tree.find_data("fc_component")))
            self.assertTrue(list(files[signals.resolve()].parse_tree.find_data("fs_unit")))

    def test_pdu_grammar_support_and_cache_isolation(self) -> None:
        with TemporaryDirectory() as directory:
            signals = Path(directory) / "signals.fsdl"
            signals.write_text("package example.signals", encoding="utf-8")
            for suffix in (".fdepl", ".cdepl"):
                for pdu_first in (False, True):
                    with self.subTest(suffix=suffix, pdu_first=pdu_first):
                        deployment = Path(directory) / f"deployment{suffix}"
                        deployment.write_text(
                            'package example import example.signals.* from "signals.fsdl" '
                            "define example.spec for signal example.signals.Speed as Speed {}",
                            encoding="utf-8",
                        )
                        FrancaParser._grammar_parser_cache.clear()
                        modes = (True, False) if pdu_first else (False, True)
                        for enabled in modes:
                            parser = FrancaParser([deployment], [signals], pdu_enabled=enabled)
                            if enabled:
                                files = parser.parse_files()
                                self.assertEqual(set(files), {deployment.resolve(), signals.resolve()})
                                self.assertEqual(files[deployment.resolve()].imports[0].file_path, signals.resolve())
                                self.assertEqual(
                                    str(files[deployment.resolve()].parse_tree.children[0].data), "pdu_fd_model"
                                )
                            else:
                                with self.assertRaises(UnexpectedInput):
                                    parser.parse_files()

    def test_pdu_mode_keeps_fidl_support(self) -> None:
        with TemporaryDirectory() as directory:
            design = Path(directory) / "design.fidl"
            design.write_text("package example", encoding="utf-8")
            self.assertIn(design.resolve(), FrancaParser([design], [], pdu_enabled=True).parse_files())

    def test_package_exports_public_parser_api(self) -> None:
        self.assertIs(franca_parser.FrancaParser, FrancaParser)
        self.assertIs(franca_parser.FrancaFileGraphTransformer, FrancaFileGraphTransformer)
        self.assertEqual(franca_parser.__all__, ["FrancaFileGraphTransformer", "FrancaParser"])

    def test_separated_escaped_keywords_report_keyword_and_file(self) -> None:
        cases = [
            (".fidl", "package example interface ^{separator}interface {{}}", "fi_keyword", "interface"),
            (".fdepl", "package ^{separator}package", "fd_keyword", "package"),
            (".cdepl", "package ^{separator}package", "fd_keyword", "package"),
            (
                ".fdepl",
                "package example define x for typeCollection Example {{ struct ^{separator}method {{}} }}",
                "franca_fidl__fi_keyword",
                "method",
            ),
            (
                ".cdepl",
                "package example define x for typeCollection Example {{ struct ^{separator}method {{}} }}",
                "franca_fidl__fi_keyword",
                "method",
            ),
        ]
        with TemporaryDirectory() as directory:
            parsers = {
                suffix: FrancaParser([Path(directory) / f"invalid{suffix}"], [])
                for suffix in (".fidl", ".fdepl", ".cdepl")
            }
            for suffix, template, rule, keyword in cases:
                for separator in (" ", "\n", "/* comment */"):
                    with self.subTest(suffix=suffix, rule=rule, separator=separator):
                        path = Path(directory) / f"invalid{suffix}"
                        path.write_text(template.format(separator=separator), encoding="utf-8")
                        with self.assertRaises(VisitError) as raised:
                            parsers[suffix].parse_files()
                        error = raised.exception
                        self.assertEqual(error.rule, rule)
                        self.assertIsInstance(error.orig_exc, ValueError)
                        self.assertIn(f"'{keyword}'", str(error.orig_exc))
                        self.assertIn("immediately follow '^'", str(error.orig_exc))
                        self.assertIn(str(path.resolve()), " ".join(getattr(error, "__notes__", [])))

                        tree = parsers[suffix]._parser_for(path).parse(path.read_text(encoding="utf-8"))
                        parsed_file = ParsedFile(path, tree)
                        if suffix == ".fidl":
                            transformer = FIDLTransformer({}, parsed_file)
                        else:
                            transformer = FDEPLTransformer({}, parsed_file, DeploymentPropertyApplier())
                        with self.assertRaises(VisitError) as direct_error:
                            transformer.transform_file()
                        self.assertEqual(direct_error.exception.rule, rule)
                        self.assertIn(f"'{keyword}'", str(direct_error.exception.orig_exc))

    def test_separated_keyword_in_dependency_reports_dependency_file(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory) / "root.fidl"
            dependency = Path(directory) / "dependency.fidl"
            root.write_text('package example import model "dependency.fidl"', encoding="utf-8")
            dependency.write_text("package example interface ^ interface {}", encoding="utf-8")
            with self.assertRaises(VisitError) as raised:
                FrancaParser([root], [dependency]).parse_files()
            self.assertIn(str(dependency.resolve()), " ".join(getattr(raised.exception, "__notes__", [])))

    def test_adjacent_escaped_keywords_remain_valid(self) -> None:
        with TemporaryDirectory() as directory:
            for suffix in (".fdepl", ".cdepl"):
                with self.subTest(suffix=suffix):
                    path = Path(directory) / f"valid{suffix}"
                    path.write_text(
                        "package ^package specification ^interface { for interfaces { ^method: String (optional); } }",
                        encoding="utf-8",
                    )
                    graph = FrancaFileGraphTransformer(FrancaParser([path], []).parse_files())
                    graph.transform_files()
                    model = graph.transformed_files[path.resolve()]
                    self.assertEqual(model.namespace.as_str, "package")
                    self.assertEqual(model.specifications[0].name.as_str, "interface")
                    self.assertEqual(model.specifications[0].hosts["interfaces"]["method"].name.as_str, "method")

    def test_parse_files_given_transitive_imports_expect_each_file_parsed_once(self) -> None:
        parser = FrancaParser(
            root_files=[
                TEST_DATA_DIRECTORY / "first_root_imports_shared.fidl",
                TEST_DATA_DIRECTORY / "second_root_imports_shared.fidl",
            ],
            dependency_files=[TEST_DATA_DIRECTORY / "shared_types.fidl"],
        )

        parsed_files = parser.parse_files()

        self.assertEqual(len(parsed_files), 3)
        self.assertEqual(
            parsed_files[(TEST_DATA_DIRECTORY / "shared_types.fidl").resolve()].imports,
            [],
        )

    def test_parse_files_given_missing_declared_import_expect_contextual_error(self) -> None:
        missing_import_file = TEST_DATA_DIRECTORY / "missing_import.fidl"
        parser = FrancaParser(root_files=[missing_import_file], dependency_files=[])

        with self.assertRaisesRegex(FileNotFoundError, "missing_types.fidl.*missing_import.fidl"):
            parser.parse_files()

    def test_import_roots_resolve_configured_uri_prefixes(self) -> None:
        with TemporaryDirectory() as temp_directory:
            root = Path(temp_directory)
            source = root / "bar" / "deployment.cdepl"
            source.parent.mkdir()
            dependency = root / "foo" / "service.fidl"
            dependency.parent.mkdir()
            dependency.write_text("package demo\ninterface API { version { major 1 minor 0 } }\n", encoding="utf-8")
            uri_prefix = "foo:/path_root/ExampleProject/"
            alt_prefix = "alt_path_root/example_dependency/"
            prefixes = [uri_prefix + alt_prefix, uri_prefix]
            for prefix in ("", alt_prefix):
                with self.subTest(prefix=prefix):
                    source.write_text(
                        f'package deployment\nimport "{uri_prefix}{prefix}foo/service.fidl"\n',
                        encoding="utf-8",
                    )
                    parser = FrancaParser(
                        [source],
                        [dependency],
                        import_roots=[root],
                        import_uri_prefixes=prefixes,
                    )
                    parsed_files = parser.parse_files()
                    self.assertEqual(parsed_files[source.resolve()].imports[0].file_path, dependency.resolve())

            with self.assertRaisesRegex(FileNotFoundError, "Could not resolve declared Franca import"):
                FrancaParser([source], [dependency], import_roots=[root]).parse_files()
            with self.assertRaisesRegex(FileNotFoundError, "Could not resolve declared Franca import"):
                FrancaParser([source], [], import_roots=[root], import_uri_prefixes=prefixes).parse_files()

    def test_import_uri_prefixes_stop_at_first_match(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source.fidl"
            dependency = root / "common" / "service.fidl"
            incorrect_dependency = root / "service.fidl"
            dependency.parent.mkdir()
            source.write_text('package demo\nimport "pkg/common/service.fidl"\n', encoding="utf-8")
            for path in (dependency, incorrect_dependency):
                path.write_text("package demo\n", encoding="utf-8")

            for prefixes, expected in (
                (["pkg/", "common/"], dependency),
                (["pkg/", "pkg/common/"], dependency),
                (["pkg/common/", "pkg/"], incorrect_dependency),
            ):
                with self.subTest(prefixes=prefixes):
                    parser = FrancaParser([source], [dependency, incorrect_dependency], import_uri_prefixes=prefixes)
                    parsed_files = parser.parse_files()
                    self.assertEqual(parsed_files[source.resolve()].imports[0].file_path, expected.resolve())

    def test_import_uri_prefixes_require_trailing_slash(self) -> None:
        for prefix in ("", "test", "foo:/path_root/ExampleProject"):
            with self.subTest(prefix=prefix), self.assertRaisesRegex(ValueError, "Import URI prefix must end with '/'"):
                FrancaParser([], [], import_uri_prefixes=[prefix])

    def test_import_uri_prefix_does_not_match_partial_path_component(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source.fidl"
            dependency = root / "testable" / "service.fidl"
            dependency.parent.mkdir()
            source.write_text('package demo\nimport "testable/service.fidl"\n', encoding="utf-8")
            dependency.write_text("package demo\n", encoding="utf-8")

            parser = FrancaParser([source], [dependency], import_uri_prefixes=["test/"])
            parsed_files = parser.parse_files()
            self.assertEqual(parsed_files[source.resolve()].imports[0].file_path, dependency.resolve())

    def test_import_roots_preserve_relative_priority_and_declared_inputs(self) -> None:
        with TemporaryDirectory() as temp_directory:
            root = Path(temp_directory)
            source = root / "nested" / "source.fidl"
            source.parent.mkdir()
            local = source.parent / "service.fidl"
            rooted = root / "service.fidl"
            source.write_text('package demo\nimport "service.fidl"\n', encoding="utf-8")
            for dependency in (local, rooted):
                dependency.write_text("package demo\n", encoding="utf-8")

            parser = FrancaParser([source], [local, rooted], import_roots=[root])
            self.assertEqual(parser.parse_files()[source.resolve()].imports[0].file_path, local.resolve())
            parser = FrancaParser([source], [rooted], import_roots=[root])
            self.assertEqual(parser.parse_files()[source.resolve()].imports[0].file_path, rooted.resolve())
            generated_root = root / "generated"
            generated_root.mkdir()
            generated = generated_root / "service.fidl"
            generated.write_text("package generated\n", encoding="utf-8")
            parser = FrancaParser([source], [rooted, generated], import_roots=[generated_root, root])
            self.assertEqual(parser.parse_files()[source.resolve()].imports[0].file_path, generated.resolve())
            parser = FrancaParser([source], [], import_roots=[root])
            with self.assertRaisesRegex(FileNotFoundError, "service.fidl"):
                parser.parse_files()

    def test_general_deployments_preserve_type_collection_and_interface(self) -> None:
        with TemporaryDirectory() as temp_directory:
            directory = Path(temp_directory)
            design_file = directory / "service.fidl"
            design_file.write_text(
                "package demo\n"
                "typeCollection Types { struct Payload { UInt32 value } }\n"
                "interface API { version { major 1 minor 0 } method ping {} }\n",
                encoding="utf-8",
            )
            for suffix in (".fdepl", ".cdepl"):
                with self.subTest(suffix=suffix):
                    deployment_file = directory / f"deployment{suffix}"
                    deployment_file.write_text(
                        'package demo.deployment\nimport "service.fidl"\n'
                        "specification example { for interfaces { Marker: Integer (optional); } }\n"
                        "define example for typeCollection demo.Types as TypesDeployment {\n"
                        "    CollectionMarker = 42 struct Payload {}\n"
                        "}\n"
                        "define example for interface demo.API major 1 as ApiDeployment {\n"
                        "    Marker = 7 method ping {}\n"
                        "}\n",
                        encoding="utf-8",
                    )
                    parser = FrancaParser(root_files=[deployment_file], dependency_files=[design_file])
                    parsed_files = parser.parse_files()
                    parse_tree = parsed_files[deployment_file.resolve()].parse_tree
                    self.assertEqual(len(list(parse_tree.find_data("fd_general"))), 2)

                    transformer = FrancaFileGraphTransformer(parsed_files)
                    transformer.transform_files()
                    model = transformer.transformed_files[deployment_file.resolve()]
                    collection = model.type_collection_deployments[0]
                    interface = model.interface_deployments[0]
                    self.assertEqual(collection.specification.name.as_str, "example")
                    self.assertEqual(collection.target.name.as_str, "Types")
                    self.assertEqual(collection.name.as_str, "TypesDeployment")
                    self.assertEqual(collection.parameter_set[0].value, 42)
                    self.assertEqual(collection.deployment_elements[0].target.name.as_str, "Payload")
                    self.assertEqual(interface.specification.name.as_str, "example")
                    self.assertEqual(interface.target.name.as_str, "API")
                    self.assertEqual(interface.name.as_str, "ApiDeployment")
                    self.assertEqual(interface.version.major, 1)
                    self.assertEqual(interface.parameter_set[0].value, 7)
                    self.assertEqual(interface.deployment_elements[0].target.name.as_str, "ping")

    def test_preprocess_files_when_preprocessor_not_needed_reads_original_content(self) -> None:
        content = "#if defined(FEATURE)\nkept\n#else\nexcluded\n#endif\n"
        parser = FrancaParser(root_files=[], dependency_files=[])

        with TemporaryDirectory() as temp_directory:
            file_path = Path(temp_directory) / "condition.fidl"
            file_path.write_text(content, encoding="utf-8")

            result = parser._preprocess_files([file_path], ["FEATURE"], False)

        self.assertEqual(result, {str(file_path.resolve()): content})

    def test_preprocess_files_when_preprocessor_needed_uses_batch_runner(self) -> None:
        parser = FrancaParser(root_files=[], dependency_files=[])
        expected = {"condition.fidl": "processed content"}

        with patch("score.parsers.franca_parser.parser.BatchRunner") as batch_runner_type:
            batch_runner_type.return_value.batch_run.return_value = expected

            result = parser._preprocess_files([Path("condition.fidl")], ["FEATURE"], True)

        batch_runner_type.assert_called_once_with(
            file_list=[Path("condition.fidl")],
            defined_list=["FEATURE"],
        )
        self.assertEqual(result, expected)


if __name__ == "__main__":
    unittest.main()
