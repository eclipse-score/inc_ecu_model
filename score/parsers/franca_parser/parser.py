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

"""Lark parsing and import discovery for declared Franca source files."""

from collections.abc import Iterable
from pathlib import Path
from typing import ClassVar

from lark import Lark
from lark.exceptions import VisitError

from score.parsers.franca_parser.model.parsed_file import ParsedFile
from score.parsers.franca_parser.preprocessor.batch_runner import BatchRunner
from score.parsers.franca_parser.transformer.import_transformer import (
    FrancaImportTransformer,
)


class FrancaParser:
    """Parse declared Franca files with their imports exactly once."""

    _grammar_parser_cache: ClassVar[dict[str, Lark]] = {}

    def __init__(
        self,
        root_files: list[Path],
        dependency_files: list[Path],
        defined: list[str] | None = None,
        need_preprocessor: bool = False,
        import_roots: list[Path] | None = None,
        import_uri_prefixes: list[str] | None = None,
        pdu_enabled: bool = False,
    ) -> None:
        """
        Initialize the FrancaParser with root files, dependency files, and optional preprocessor settings.

        :param root_files: List of root Franca source files to parse.
        :param dependency_files: List of dependency Franca source files.
        :param defined: List of preprocessor definitions. For example, if "foo" is in this list, any conditional
            compilation like `#if defined foo ... #endif` will be activated.
        :param need_preprocessor: Flag indicating whether preprocessing is needed.
        :param import_roots: Additional directories to search for declared imports, in priority order.
        :param import_uri_prefixes: URI prefixes ending in '/' to strip; the first matching prefix is used.
        :param pdu_enabled: Use PDU deployment grammar for FDEPL and CDEPL files.
        """
        self._root_files = root_files
        self._allowed_files = {path.resolve() for path in root_files + dependency_files}
        self._import_roots = [root.resolve() for root in import_roots or []]
        self._import_uri_prefixes = list(import_uri_prefixes or [])
        for prefix in self._import_uri_prefixes:
            if not prefix.endswith("/"):
                raise ValueError(f"Import URI prefix must end with '/': {prefix!r}")
        self._parsed_files: dict[Path, ParsedFile] = {}
        self._grammar_directory = Path(__file__).parent / "grammar"
        self._grammar_names = {
            ".fidl": "franca_fidl.lark",
            ".fcdl": "franca_fcdl.lark",
            ".fsdl": "franca_fsdl.lark",
            ".fdepl": "franca_cdepl_pdu.lark" if pdu_enabled else "franca_fdepl.lark",
            ".cdepl": "franca_cdepl_pdu.lark" if pdu_enabled else "franca_fdepl.lark",
        }
        # Reuse grammar parser instances across parser objects in the same process.
        self._parsers = self._grammar_parser_cache
        self._defined = defined or []
        self._need_preprocessor = need_preprocessor

    @property
    def parsed_files(self) -> dict[Path, ParsedFile]:
        """Return parsed files indexed by canonical source path."""
        return self._parsed_files

    def parse_files(self) -> dict[Path, ParsedFile]:
        """Discover and parse every root file and transitive declared import."""
        pending_files = list(self._root_files)
        preprocessed_files = self._preprocess_files(
            self._allowed_files,
            self._defined,
            self._need_preprocessor,
        )

        while pending_files:
            file_path = pending_files.pop().resolve()
            if file_path in self._parsed_files:
                continue
            if file_path not in self._allowed_files:
                raise FileNotFoundError(f"Franca source is not declared as srcs or deps: {file_path}")
            parsed_file = ParsedFile(
                file_path=file_path,
                parse_tree=self._parser_for(file_path).parse(preprocessed_files[str(file_path)]),
            )
            collector = FrancaImportTransformer(lambda import_uri: self._resolve_import_path(file_path, import_uri))
            try:
                collector.transform(parsed_file.parse_tree)
            except VisitError as error:
                if isinstance(error.orig_exc, FileNotFoundError):
                    raise error.orig_exc from error
                error.add_note(f"while collecting imports from Franca file: {file_path}")
                raise
            parsed_file.imports = collector.imported_namespaces
            self._parsed_files[file_path] = parsed_file
            pending_files.extend(imported.file_path for imported in parsed_file.imports)
        return self._parsed_files

    def _parser_for(self, file_path: Path) -> Lark:
        """Return the cached parser for a supported file type, creating it on demand."""
        suffix = file_path.suffix
        grammar_name = self._grammar_names.get(suffix)
        if grammar_name is None:
            raise ValueError(f"Unsupported Franca source type: {file_path}")
        if grammar_name not in self._parsers:
            self._parsers[grammar_name] = Lark(
                (self._grammar_directory / grammar_name).read_text(),
                parser="lalr",
                import_paths=[self._grammar_directory],
            )
        return self._parsers[grammar_name]

    def _resolve_import_path(self, importing_file: Path, import_uri: str) -> Path:
        """Resolve an imported Franca file if it was declared as a source or dependency."""
        normalized_uri = import_uri
        for prefix in self._import_uri_prefixes:
            if normalized_uri.startswith(prefix):
                normalized_uri = normalized_uri[len(prefix) :]
                break
        for root in [importing_file.parent, *self._import_roots]:
            candidate = (root / normalized_uri).resolve()
            if candidate in self._allowed_files:
                return candidate
        raise FileNotFoundError(f"Could not resolve declared Franca import '{import_uri}' in '{importing_file}'")

    @staticmethod
    def _preprocess_files(
        file_list: Iterable[str | Path],
        defined_list: list[str],
        need_preprocessor: bool,
    ) -> dict[str, str]:
        """Read or preprocess the declared files and return contents keyed by resolved path."""
        if need_preprocessor:
            batch_runner = BatchRunner(file_list=file_list, defined_list=defined_list)
            file_contents = batch_runner.batch_run()
        else:
            file_contents = {}
            for file_path in file_list:
                resolved_path = Path(file_path).resolve()
                file_contents[str(resolved_path)] = resolved_path.read_text(encoding="utf-8")
        return file_contents
