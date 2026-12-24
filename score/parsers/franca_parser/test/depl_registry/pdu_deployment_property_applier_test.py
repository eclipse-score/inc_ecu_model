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

"""PDU properties use deployment hosts and children-first registration."""

import unittest

from score.ecu_model.data_types.identifier import Identifier
from score.parsers.franca_parser.deployment_property_applier import DeploymentPropertyApplier
from score.parsers.franca_parser.model.fdepl.definition import DeploymentParameter
from score.parsers.franca_parser.test.depl_registry.test_data.pdu_deployment_test_data import (
    pdu_deployment_tree,
    targetless_pdu_deployment_tree,
)


class PduDeploymentPropertyApplierTest(unittest.TestCase):
    def test_pdu_and_signal_properties_use_inherited_declarations(self) -> None:
        for secured in (False, True):
            with self.subTest(secured=secured):
                applier = DeploymentPropertyApplier()
                applier.apply_pdu(pdu_deployment_tree(secured))
                self.assertEqual(
                    applier.properties_for("design.Pdu"),
                    {"Value": 1, "Default": 7} | ({"Secured": True} if secured else {}),
                )
                self.assertEqual(applier.properties_for("design.Signal"), {"Value": 2, "Default": 7})

    def test_targetless_nodes_validate_and_traverse_without_registering_defaults(self) -> None:
        deployment = targetless_pdu_deployment_tree()
        applier = DeploymentPropertyApplier()
        applier.apply_pdu(deployment)
        self.assertEqual(applier.properties_for("design.Signal"), {"Value": 2, "Default": 7})
        self.assertFalse(applier.has_properties("design.Pdu"))
        deployment.triggerings[0].timings[0].parameter_set = [DeploymentParameter(Identifier("Value"), [3])]
        with self.assertRaisesRegex(ValueError, "Invalid shape for deployment property Value"):
            DeploymentPropertyApplier().apply_pdu(deployment)

    def test_undeclared_and_missing_required_pdu_properties_are_rejected(self) -> None:
        for name, message in (
            ("Unknown", "No applicable declaration found for parameter Unknown"),
            (None, "Required deployment property Value is not set"),
        ):
            with self.subTest(parameter=name):
                deployment = pdu_deployment_tree()
                deployment.parameter_set = [] if name is None else [DeploymentParameter(Identifier(name), 1)]
                with self.assertRaisesRegex(ValueError, message):
                    DeploymentPropertyApplier().apply_pdu(deployment)


if __name__ == "__main__":
    unittest.main()
