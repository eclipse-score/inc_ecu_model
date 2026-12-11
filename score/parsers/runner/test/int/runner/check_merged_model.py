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

"""Check that the combined parser demo contains models from both inputs."""

import argparse
from pathlib import Path

from score.ecu_model.data_types.common import DataTypeSource
from score.ecu_model.model import ModelRegistry


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("pickle", type=Path)
    arguments = parser.parse_args()

    ModelRegistry.deserialize(arguments.pickle.read_bytes(), validate_model=True)
    actual = {
        (datatype.fully_qualified_name, datatype.source_kind)
        for datatype in ModelRegistry.get_all_datatypes().values()
        if datatype.name is not None
    }
    expected = {
        ("example.franca.root.RootTypes.RootValue", DataTypeSource.FRANCA),
        ("integration.consumer.Request", DataTypeSource.PROTOBUF),
    }
    missing = expected - actual
    if missing:
        details = ", ".join(sorted(f"{name} ({source.value})" for name, source in missing))
        raise SystemExit(f"Missing expected datatypes: {details}")


if __name__ == "__main__":
    main()
