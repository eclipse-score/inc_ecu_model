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


"""Helpers for building prefix-grouped parser inputs in unit tests."""

import json
import os
from collections.abc import Sequence
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from score.parsers.franca_parser.parser import FrancaParser


def make_parser(
    root_files: Sequence[Path],
    dependency_files: Sequence[Path],
    **kwargs: Any,
) -> FrancaParser:
    """Build grouped parser inputs rooted at the paths' common parent."""
    paths = [Path(path).resolve() for path in (*root_files, *dependency_files)]
    if not paths:
        return FrancaParser({}, {}, **kwargs)

    identity_root = Path(os.path.commonpath([str(path.parent) for path in paths]))
    prefix = f"{identity_root}{os.sep}"

    def group(files: Sequence[Path]) -> dict[str, list[str]]:
        relative_paths = [Path(path).resolve().relative_to(identity_root).as_posix() for path in files]
        return {prefix: relative_paths} if relative_paths else {}

    return FrancaParser(group(root_files), group(dependency_files), **kwargs)


def invoke_runner_with_legacy_file_arguments(runner: Any, arguments: Sequence[str]) -> None:
    """Adapt older test invocations to the runner's prefix-grouped manifest input."""
    roots: dict[str, list[str]] = {"srcs": [], "deps": []}
    passthrough: list[str] = []
    import_roots: list[Path] = []
    index = 0
    while index < len(arguments):
        argument = arguments[index]
        if argument in ("--src", "--dep", "--import-root"):
            index += 1
            value = arguments[index]
            if argument == "--src":
                roots["srcs"].append(value)
            elif argument == "--dep":
                roots["deps"].append(value)
            else:
                import_roots.append(Path(value).resolve())
        else:
            passthrough.append(argument)
            if argument == "--file-manifest":
                runner(arguments)
                return
        index += 1

    input_paths = [Path(path).resolve() for paths in roots.values() for path in paths]
    fallback_root = Path(os.path.commonpath([str(path.parent) for path in input_paths])) if input_paths else Path.cwd()
    grouped: dict[str, dict[str, list[str]]] = {"srcs": {}, "deps": {}}
    for name, paths in roots.items():
        for raw_path in paths:
            path = Path(raw_path).resolve()
            matching_roots = [root for root in import_roots if path.is_relative_to(root)]
            identity_root = max(matching_roots, key=lambda root: len(root.parts)) if matching_roots else fallback_root
            prefix = f"{identity_root}{os.sep}"
            grouped[name].setdefault(prefix, []).append(path.relative_to(identity_root).as_posix())

    with TemporaryDirectory() as directory:
        manifest_path = Path(directory) / "manifest.json"
        manifest_path.write_text(json.dumps(grouped), encoding="utf-8")
        runner(["--file-manifest", str(manifest_path), *passthrough])
