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

"""Persisted file graphs shared by parsers and consumers."""

from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

from score.ecu_model.model import RegisteredModelElement
from score.ecu_model.model_category import ModelCategory


@dataclass
class ParsedFileGraphFile:
    """A transformed source file in a persisted graph."""

    file_path: Path


class ParsedFileGraph(RegisteredModelElement):
    """A graph of transformed source files indexed by path."""

    category: ClassVar[ModelCategory] = ModelCategory.PARSED_FILE_GRAPHS
    files: dict[Path, ParsedFileGraphFile]
