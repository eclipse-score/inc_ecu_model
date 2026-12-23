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

import os
from collections import deque
from collections.abc import Iterable, Mapping, Sequence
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
        root_files: Mapping[str, Sequence[str]],
        dependency_files: Mapping[str, Sequence[str]],
        defined: list[str] | None = None,
        need_preprocessor: bool = False,
        import_uri_prefixes: list[str] | None = None,
        pdu_enabled: bool = False,
        design_files: Iterable[Path] | None = None,
    ) -> None:
        """
        Initialize the FrancaParser with root files, dependency files, and optional preprocessor settings.

        :param root_files: Prefix-to-relative-path groups for root Franca files.
        :param dependency_files: Prefix-to-relative-path groups for Franca dependencies.
        :param defined: List of preprocessor definitions. For example, if "foo" is in this list, any conditional
            compilation like `#if defined foo ... #endif` will be activated.
        :param need_preprocessor: Flag indicating whether preprocessing is needed.
        :param import_uri_prefixes: URI prefixes ending in '/' to strip; the first matching prefix is used.
        :param pdu_enabled: Use PDU deployment grammar for FDEPL and CDEPL files.
        :param design_files: Repository-relative FIDL identities available to deployment imports.
        """
        self._physical_paths_by_identity: dict[Path, Path] = {}
        self._root_files: list[Path] = []
        self._source_identities: set[Path] = set()
        for groups, is_root in ((root_files, True), (dependency_files, False)):
            for prefix, relative_paths in groups.items():
                physical_prefix = Path(prefix)
                for relative_path in relative_paths:
                    identity = self._normalize_logical_path(Path(relative_path))
                    physical_path = (physical_prefix / identity).resolve()
                    self._physical_paths_by_identity.setdefault(identity, physical_path)
                    self._source_identities.add(identity)
                    if is_root and identity not in self._root_files:
                        self._root_files.append(identity)
        self._design_files = {self._normalize_logical_path(path) for path in design_files or []}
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
        """Return parsed files indexed by repository-relative identity."""
        return self._parsed_files

    def parse_files(self) -> dict[Path, ParsedFile]:
        """Discover and parse every root file and transitive declared import."""
        if not self._physical_paths_by_identity:
            return self._parsed_files
        pending_files = deque(self._root_files)
        try:
            preprocessed_files = self._preprocess_files(
                set(self._physical_paths_by_identity.values()),
                self._defined,
                self._need_preprocessor,
            )
            while pending_files:
                identity = pending_files.popleft()
                if identity in self._design_files or identity in self._parsed_files:
                    continue
                physical_path = self._physical_paths_by_identity.get(identity)
                if physical_path is None:
                    raise FileNotFoundError(f"Franca source is not declared as srcs or deps: {identity}")
                parsed_file = ParsedFile(
                    file_path=identity,
                    parse_tree=self._parser_for(identity).parse(preprocessed_files[str(physical_path)]),
                )
                collector = FrancaImportTransformer(
                    lambda import_uri: self._resolve_import_path(identity, import_uri),
                )
                try:
                    collector.transform(parsed_file.parse_tree)
                except VisitError as error:
                    if isinstance(error.orig_exc, FileNotFoundError):
                        raise error.orig_exc from error
                    error.add_note(f"while collecting imports from Franca file: {identity}")
                    raise
                parsed_file.imports = collector.imported_namespaces
                self._parsed_files[identity] = parsed_file
                pending_files.extend(imported.file_path for imported in parsed_file.imports)
        finally:
            self._physical_paths_by_identity.clear()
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

    def _resolve_import_path(self, importing_file: Path, import_uri: str) -> Path | None:
        """Resolve an import to a declared repository-relative identity, or ignore it."""
        if importing_file.suffix == ".fidl" and Path(import_uri).suffix != ".fidl":
            return None

        normalized_uri = import_uri
        for prefix in self._import_uri_prefixes:
            if normalized_uri.startswith(prefix):
                normalized_uri = normalized_uri[len(prefix) :]
                break
        normalized_uri = normalized_uri.replace("\\", "/")
        uri_path = Path(os.path.normpath(normalized_uri))
        candidates = []
        if not uri_path.is_absolute():
            candidates.append(Path(os.path.normpath(importing_file.parent / uri_path)))
        candidates.append(uri_path)
        available = self._source_identities | self._design_files
        for candidate in candidates:
            if candidate in available:
                return candidate

        suffix = f"/{uri_path.as_posix()}"
        matches = [path for path in available if path.as_posix().endswith(suffix)]
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            raise ValueError(f"Ambiguous Franca import '{import_uri}' in '{importing_file}'")
        raise FileNotFoundError(f"Could not resolve declared Franca import '{import_uri}' in '{importing_file}'")

    @staticmethod
    def _normalize_logical_path(path: Path) -> Path:
        """Normalize a repository-relative identity path and reject paths escaping its root."""
        if path.is_absolute():
            raise ValueError(f"Logical source path must be relative: {path}")
        normalized = Path(os.path.normpath(path))
        if normalized == Path(".") or normalized.parts[0] == "..":
            raise ValueError(f"Logical source path must stay within its repository root: {path}")
        if normalized.parts[0] in {"bazel-bin", "bazel-out", "external"}:
            raise ValueError(f"Logical source path must not include a Bazel path prefix: {path}")
        return normalized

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
