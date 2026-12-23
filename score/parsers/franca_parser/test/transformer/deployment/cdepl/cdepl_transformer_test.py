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

"""Focused checks for the deployment transformers."""

import unittest
from pathlib import Path

from lark import Token

from score.ecu_model.data_types.identifier import Identifier, QualifiedName
from score.parsers.franca_parser.deployment_property_applier import DeploymentPropertyApplier
from score.parsers.franca_parser.model.cdepl.cdepl_file import ComponentDeploymentModel
from score.parsers.franca_parser.model.cdepl.pdu.pdu_cdepl_file import PduCdeplFile
from score.parsers.franca_parser.model.fdepl.definition import DeploymentParameter
from score.parsers.franca_parser.model.franca_file import Annotation, ConditionSet
from score.parsers.franca_parser.test.input_groups import make_parser
from score.parsers.franca_parser.transformer.cdepl_transformer import CDEPLTransformer


class CDEPLTransformerTest(unittest.TestCase):
    def test_original_partial_network_fixture(self):
        from score.parsers.franca_parser.transformer.pdu_cdepl_transformer import PduCdeplTransformer

        source = Path(__file__).parent / "partial_network/test_data/partialNetworks.cdepl"
        parsed = make_parser([source], [], pdu_enabled=True).parse_files()[Path(source.name)]
        model = PduCdeplFile(file_path=parsed.file_path, namespace=None, imported_files=parsed.imports)
        transformer = PduCdeplTransformer(franca_file=model, _deployment_property_applier=DeploymentPropertyApplier())
        result = transformer.transform(parsed.parse_tree)
        self.assertIs(result, model)
        self.assertEqual(len(model.partial_network_sets), 1)
        partial_set = model.partial_network_sets[0]
        self.assertEqual(partial_set.name.as_str, "partialNetworks")
        self.assertEqual(len(partial_set.members), 4)
        self.assertEqual(partial_set.members[0].name.as_str, "token8")
        self.assertEqual(partial_set.members[0].value, 2)
        self.assertIsNone(partial_set.members[1].value)
        self.assertIsNone(partial_set.members[2].value)
        self.assertEqual(partial_set.members[3].name.as_str, "token11")
        self.assertEqual(partial_set.members[3].value, 8)

    def test_original_cdepl_partial_network_callbacks(self):
        transformer = CDEPLTransformer(_deployment_property_applier=DeploymentPropertyApplier())
        member = transformer.fd_partial_network_basic(None, Identifier("basic"), Token("E_INTEGER", "0x10"))
        condition = ConditionSet({"enabled"})
        partial_set = transformer.fd_partial_network_set(None, condition, Identifier("networks"), member)
        namespace = QualifiedName((Identifier("deployment"),))
        self.assertIs(transformer.fd_model(namespace, partial_set), transformer.franca_file)
        self.assertIsInstance(transformer.franca_file, ComponentDeploymentModel)
        self.assertEqual(member.value, 16)
        self.assertIs(partial_set.container, transformer.franca_file)
        self.assertIs(partial_set.condition, condition)

    def test_original_parameter_set_and_timing_callbacks(self):
        from score.parsers.franca_parser.transformer.pdu_cdepl_transformer import PduCdeplTransformer

        transformer = PduCdeplTransformer(_deployment_property_applier=DeploymentPropertyApplier())
        parameter = DeploymentParameter(Identifier("offset"), 40)
        parameters = transformer.fd_parameter_set(parameter)
        annotation = Annotation("description")
        timing = transformer.fd_pdu_timing_cyclic_nested([annotation], Identifier("cyclic"), parameters)
        triggering = transformer.fd_pdu_triggering_nested(None, Identifier("trigger"), timing)
        self.assertEqual(timing.name, Identifier("cyclic"))
        self.assertEqual(timing.annotations, [annotation])
        self.assertEqual(timing.parameter_set, [parameter])
        self.assertEqual(triggering.timings, [timing])
        self.assertIs(timing.container, triggering)

    def test_original_mapping_callbacks(self):
        parameter = DeploymentParameter(Identifier("offset"), 1)
        parameters = ("parameter_set", [parameter])
        signal = CDEPLTransformer.fd_signal_mapping(Identifier("signal"), parameters)
        pdu = CDEPLTransformer.fd_pdu_mapping(Identifier("pdu"), parameters)
        self.assertEqual(signal.parameter_set, [parameter])
        self.assertEqual(pdu.parameter_set, [parameter])

    def test_registry_is_not_migrated(self):
        from score.parsers.franca_parser.transformer.pdu_cdepl_transformer import PduCdeplTransformer

        self.assertFalse(hasattr(CDEPLTransformer, "register_deployments"))
        self.assertFalse(hasattr(PduCdeplTransformer, "register_deployments"))


if __name__ == "__main__":
    unittest.main()
