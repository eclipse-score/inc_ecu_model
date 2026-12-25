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

# ruff: noqa: F403, F405

from lark import Token
from lark.tree import Tree

from score.ecu_model.data_types.identifier import Identifier as ValidIdentifier
from score.ecu_model.data_types.identifier import QualifiedName as FullyQualifiedName
from score.parsers.franca_parser.model.cdepl.cdepl_file import ComponentDeploymentModel
from score.parsers.franca_parser.model.cdepl.service_deployment import ServiceDeployment
from score.parsers.franca_parser.model.fcdl.components import Component, ComponentType, Prototype
from score.parsers.franca_parser.model.fcdl.fcdl_file import FCDLFile
from score.parsers.franca_parser.model.fcdl.realization import Realization
from score.parsers.franca_parser.model.fdepl.definition import *
from score.parsers.franca_parser.model.fdepl.fdepl_file import FDEPLFileModel
from score.parsers.franca_parser.model.fdepl.specification import *
from score.parsers.franca_parser.model.fdepl.type_collection_deployment import *
from score.parsers.franca_parser.model.fidl.fidl_file import *
from score.parsers.franca_parser.model.franca_file import *

DUMMY_NAMESPACE = FullyQualifiedName(
    root=[
        ValidIdentifier(root="example"),
        ValidIdentifier(root="components"),
    ]
)

VALID_FDEPL_FILE = FDEPLFileModel(
    file_path="Interface.fdepl",
    namespace=DUMMY_NAMESPACE,
)

VALID_IMPORTED_SERVICE_DEPLOYMENT = ServiceDeployment(
    name=ValidIdentifier(root="NodeBlackboxDeployment"),
)

VALID_REALIZATION = Realization(
    name=ValidIdentifier(root="etoken2000"),
)

VALID_DEVICE_COMPONENT = Component(
    name=ValidIdentifier(root="IntegrationNodeBlackbox"),
    type="device",
)

VALID_PROTOTYPE_DEVICE_DEPLOYMENT = Prototype(
    name=ValidIdentifier(root="IntegrationNodeBlackbox"),
    component_instance=VALID_DEVICE_COMPONENT,
)

VALID_ROOT_COMPONENT = Component(
    name=ValidIdentifier(root="System"),
    type=ComponentType.ROOT,
    prototypes=[VALID_PROTOTYPE_DEVICE_DEPLOYMENT],
)

TRANSFORMED_ARCH_SPEC_FILE = FDEPLFileModel(
    file_path="arch_spec.fdepl",
    namespace=FullyQualifiedName(root=[ValidIdentifier(root="system")]),
    imported_files=[],
    specifications=[
        DeploymentSpecification(
            name=FullyQualifiedName(root=[ValidIdentifier(root="test_deployment")]),
            annotations=[],
        )
    ],
)

TRANSFORMED_REALIZATION_FILE = FCDLFile(
    file_path="instance1.fcdl",
    namespace=DUMMY_NAMESPACE,
    realizations=[VALID_REALIZATION],
    components=[],
)

VALID_CURRENT_SERVICE_DEPLOYMENT = ServiceDeployment(
    name=ValidIdentifier(root="TestApplicationDeployment"),
    target=VALID_DEVICE_COMPONENT,
    prototype=VALID_PROTOTYPE_DEVICE_DEPLOYMENT,
    specification=TRANSFORMED_ARCH_SPEC_FILE.specifications[0],
)

TRANSFORMED_DEVICE_COMPONENT_FILE = FCDLFile(
    file_path="instance2.fcdl",
    namespace=DUMMY_NAMESPACE,
    realizations=[],
    components=[VALID_ROOT_COMPONENT],
)

TRANSFORMED_SERVICE_DEPL_IMPORTED_FILE = ComponentDeploymentModel(
    file_path="Instance2.cdepl",
    namespace=DUMMY_NAMESPACE,
    component_deployments=[],
    service_deployments=[VALID_IMPORTED_SERVICE_DEPLOYMENT],
)

VALID_CDEPL_CURRENT_FILE = ComponentDeploymentModel(
    file_path="Instance.cdepl",
    namespace=DUMMY_NAMESPACE,
    component_deployments=[],
    service_deployments=[VALID_CURRENT_SERVICE_DEPLOYMENT],
    imported_files=[
        ImportedNamespace(file_path=TRANSFORMED_REALIZATION_FILE.file_path, namespace=None),
        ImportedNamespace(file_path=TRANSFORMED_ARCH_SPEC_FILE.file_path, namespace=None),
        ImportedNamespace(file_path=TRANSFORMED_DEVICE_COMPONENT_FILE.file_path, namespace=None),
        ImportedNamespace(file_path=TRANSFORMED_SERVICE_DEPL_IMPORTED_FILE.file_path, namespace=None),
    ],
)

CDEPL_FILE_PACKAGE_TREE = Tree(
    Token("RULE", "fd_fqn"),
    [
        Tree(Token("RULE", "fd_valid_id"), [Token("SIMPLE_NAME", "example")]),
        Tree(
            Token("RULE", "fd_valid_id"),
            [Token("SIMPLE_NAME", "components")],
        ),
    ],
)

VALID_WHTBOX_WITH_FULL_QUALIFIED_NAME_TREE = Tree(
    Token("RULE", "fc_fqn"),
    [
        Tree(
            Token("RULE", "fc_valid_id"),
            [
                Token(
                    "franca_fcdl__SIMPLE_NAME",
                    "example",
                )
            ],
        ),
        Tree(
            Token("RULE", "fc_valid_id"),
            [
                Token(
                    "franca_fcdl__SIMPLE_NAME",
                    "components",
                )
            ],
        ),
        Tree(
            Token("RULE", "fc_valid_id"),
            [
                Token(
                    "franca_fcdl__SIMPLE_NAME",
                    "etoken2000",
                )
            ],
        ),
    ],
)

VALID_WHTBOX_WITH_UNQUALIFIED_NAME_TREE = Tree(
    Token("RULE", "fc_fqn"),
    [
        Tree(
            Token("RULE", "fc_valid_id"),
            [
                Token(
                    "franca_fcdl__SIMPLE_NAME",
                    "etoken2000",
                )
            ],
        )
    ],
)

VALID_SPEC_TREE = Tree(
    Token("RULE", "fd_fqn"),
    [
        Tree(
            Token("RULE", "fd_valid_id"),
            [Token("SIMPLE_NAME", "system")],
        ),
        Tree(
            Token("RULE", "fd_valid_id"),
            [Token("SIMPLE_NAME", "test_deployment")],
        ),
    ],
)

INVALID_SPEC_WITH_NO_TARGET_TREE = Tree(
    Token("RULE", "fd_fqn"),
    [
        Tree(
            Token("RULE", "fd_valid_id"),
            [Token("SIMPLE_NAME", "system")],
        ),
        Tree(
            Token("RULE", "fd_valid_id"),
            [Token("SIMPLE_NAME", "test_deploymentFake")],
        ),
    ],
)

VALID_DEVICE_COMP_TREE = Tree(
    Token("RULE", "fc_fqn"),
    [
        Tree(
            Token("RULE", "fc_valid_id"),
            [
                Token(
                    "franca_fcdl__SIMPLE_NAME",
                    "System",
                )
            ],
        ),
        Tree(
            Token("RULE", "fc_valid_id"),
            [
                Token(
                    "franca_fcdl__SIMPLE_NAME",
                    "IntegrationNodeBlackbox",
                )
            ],
        ),
    ],
)

INVALID_DEVICE_COMP_TREE = Tree(
    Token("RULE", "fc_fqn"),
    [
        Tree(
            Token("RULE", "fc_valid_id"),
            [
                Token(
                    "franca_fcdl__SIMPLE_NAME",
                    "System",
                )
            ],
        ),
        Tree(
            Token("RULE", "fc_valid_id"),
            [
                Token(
                    "franca_fcdl__SIMPLE_NAME",
                    "IntegrationNodeBlackboxFake",
                )
            ],
        ),
    ],
)

VALID_REALIZATION_DEPL_NAME_TREE = Tree(
    Token("RULE", "fd_valid_id"),
    [
        Token(
            "SIMPLE_NAME",
            "TestAppRealizationDeployment",
        )
    ],
)

VALID_BLKBOX_WITH_FULL_QUALIFIED_NAME_TREE = Tree(
    Token("RULE", "fd_fqn"),
    [
        Tree(
            Token("RULE", "fd_valid_id"),
            [
                Token(
                    "SIMPLE_NAME",
                    "example",
                )
            ],
        ),
        Tree(
            Token("RULE", "fd_valid_id"),
            [
                Token(
                    "SIMPLE_NAME",
                    "components",
                )
            ],
        ),
        Tree(
            Token("RULE", "fd_valid_id"),
            [
                Token(
                    "SIMPLE_NAME",
                    "NodeBlackboxDeployment",
                )
            ],
        ),
    ],
)

VALID_SERVICE_TREE = Tree(
    Token("RULE", "fd_fqn"),
    [
        Tree(
            Token("RULE", "fd_valid_id"),
            [
                Token(
                    "SIMPLE_NAME",
                    "TestApplicationDeployment",
                )
            ],
        )
    ],
)

INVALID_SERVICE_TREE = Tree(
    Token("RULE", "fd_fqn"),
    [
        Tree(
            Token("RULE", "fd_valid_id"),
            [
                Token(
                    "SIMPLE_NAME",
                    "TestApplicationDeploymentFake",
                )
            ],
        )
    ],
)

VALID_REALIZATION_DEPL_WITH_FQN_WHTBOX_TREE = Tree(
    Token("RULE", "start"),
    [
        Tree(
            Token("RULE", "fd_model"),
            [
                CDEPL_FILE_PACKAGE_TREE,
                Tree(
                    Token("RULE", "fd_definition"),
                    [
                        Tree(
                            Token("RULE", "fd_general"),
                            [
                                None,
                                None,
                                VALID_SPEC_TREE,
                                Tree(
                                    Token("RULE", "fd_overwritable_root_element"),
                                    [
                                        Tree(
                                            Token("RULE", "fd_realization"),
                                            [
                                                VALID_DEVICE_COMP_TREE,
                                                VALID_REALIZATION_DEPL_NAME_TREE,
                                                VALID_WHTBOX_WITH_FULL_QUALIFIED_NAME_TREE,
                                                VALID_BLKBOX_WITH_FULL_QUALIFIED_NAME_TREE,
                                                VALID_SERVICE_TREE,
                                            ],
                                        )
                                    ],
                                ),
                            ],
                        )
                    ],
                ),
            ],
        )
    ],
)

VALID_REALIZATION_DEPL_WITH_UQN_WHTBOX_TREE = Tree(
    Token("RULE", "start"),
    [
        Tree(
            Token("RULE", "fd_model"),
            [
                CDEPL_FILE_PACKAGE_TREE,
                Tree(
                    Token("RULE", "fd_definition"),
                    [
                        Tree(
                            Token("RULE", "fd_general"),
                            [
                                None,
                                None,
                                Tree(
                                    Token("RULE", "fd_fqn"),
                                    [
                                        Tree(
                                            Token("RULE", "fd_valid_id"),
                                            [
                                                Token(
                                                    "SIMPLE_NAME",
                                                    "test_deployment",
                                                )
                                            ],
                                        ),
                                    ],
                                ),
                                Tree(
                                    Token("RULE", "fd_overwritable_root_element"),
                                    [
                                        Tree(
                                            Token("RULE", "fd_realization"),
                                            [
                                                VALID_DEVICE_COMP_TREE,
                                                VALID_REALIZATION_DEPL_NAME_TREE,
                                                VALID_WHTBOX_WITH_UNQUALIFIED_NAME_TREE,
                                                Tree(
                                                    Token("RULE", "fd_fqn"),
                                                    [
                                                        Tree(
                                                            Token("RULE", "fd_valid_id"),
                                                            [
                                                                Token(
                                                                    "SIMPLE_NAME",
                                                                    "NodeBlackboxDeployment",
                                                                )
                                                            ],
                                                        )
                                                    ],
                                                ),
                                                VALID_SERVICE_TREE,
                                            ],
                                        ),
                                    ],
                                ),
                            ],
                        )
                    ],
                ),
            ],
        )
    ],
)

INVALID_REALIZATION_DEPL_WITHOUT_WHTBOX_TREE = Tree(
    Token("RULE", "start"),
    [
        Tree(
            Token("RULE", "fd_model"),
            [
                CDEPL_FILE_PACKAGE_TREE,
                Tree(
                    Token("RULE", "fd_definition"),
                    [
                        Tree(
                            Token("RULE", "fd_general"),
                            [
                                None,
                                None,
                                VALID_SPEC_TREE,
                                Tree(
                                    Token("RULE", "fd_overwritable_root_element"),
                                    [
                                        Tree(
                                            Token("RULE", "fd_realization"),
                                            [
                                                VALID_DEVICE_COMP_TREE,
                                                VALID_REALIZATION_DEPL_NAME_TREE,
                                                VALID_BLKBOX_WITH_FULL_QUALIFIED_NAME_TREE,
                                                VALID_SERVICE_TREE,
                                            ],
                                        )
                                    ],
                                ),
                            ],
                        )
                    ],
                ),
            ],
        )
    ],
)

INVALID_WHTBOX_HAS_NO_TARGET_TREE = Tree(
    Token("RULE", "fc_fqn"),
    [
        Tree(
            Token("RULE", "fc_valid_id"),
            [
                Token(
                    "franca_fcdl__SIMPLE_NAME",
                    "example",
                )
            ],
        ),
        Tree(
            Token("RULE", "fc_valid_id"),
            [
                Token(
                    "franca_fcdl__SIMPLE_NAME",
                    "components",
                )
            ],
        ),
        Tree(
            Token("RULE", "fc_valid_id"),
            [
                Token(
                    "franca_fcdl__SIMPLE_NAME",
                    "TestAppRealizationFake",
                )
            ],
        ),
    ],
)

INVALID_REALIZATION_DEPL_WITH_WHTBOX_NO_TARGET_TREE = Tree(
    Token("RULE", "start"),
    [
        Tree(
            Token("RULE", "fd_model"),
            [
                CDEPL_FILE_PACKAGE_TREE,
                Tree(
                    Token("RULE", "fd_definition"),
                    [
                        Tree(
                            Token("RULE", "fd_general"),
                            [
                                None,
                                None,
                                VALID_SPEC_TREE,
                                Tree(
                                    Token("RULE", "fd_overwritable_root_element"),
                                    [
                                        Tree(
                                            Token("RULE", "fd_realization"),
                                            [
                                                VALID_DEVICE_COMP_TREE,
                                                VALID_REALIZATION_DEPL_NAME_TREE,
                                                INVALID_WHTBOX_HAS_NO_TARGET_TREE,
                                                VALID_BLKBOX_WITH_FULL_QUALIFIED_NAME_TREE,
                                                VALID_SERVICE_TREE,
                                            ],
                                        )
                                    ],
                                ),
                            ],
                        )
                    ],
                ),
            ],
        )
    ],
)

INVALID_REALIZATION_DEPL_WITH_SPEC_NO_TARGET_TREE = Tree(
    Token("RULE", "start"),
    [
        Tree(
            Token("RULE", "fd_model"),
            [
                CDEPL_FILE_PACKAGE_TREE,
                Tree(
                    Token("RULE", "fd_definition"),
                    [
                        Tree(
                            Token("RULE", "fd_general"),
                            [
                                None,
                                None,
                                INVALID_SPEC_WITH_NO_TARGET_TREE,
                                Tree(
                                    Token("RULE", "fd_overwritable_root_element"),
                                    [
                                        Tree(
                                            Token("RULE", "fd_realization"),
                                            [
                                                VALID_DEVICE_COMP_TREE,
                                                VALID_REALIZATION_DEPL_NAME_TREE,
                                                VALID_WHTBOX_WITH_FULL_QUALIFIED_NAME_TREE,
                                                VALID_BLKBOX_WITH_FULL_QUALIFIED_NAME_TREE,
                                                VALID_SERVICE_TREE,
                                            ],
                                        )
                                    ],
                                ),
                            ],
                        )
                    ],
                ),
            ],
        )
    ],
)

INVALID_REALIZATION_DEPL_WITH_NO_DEVICE_COMP_TREE = Tree(
    Token("RULE", "start"),
    [
        Tree(
            Token("RULE", "fd_model"),
            [
                CDEPL_FILE_PACKAGE_TREE,
                Tree(
                    Token("RULE", "fd_definition"),
                    [
                        Tree(
                            Token("RULE", "fd_general"),
                            [
                                None,
                                None,
                                VALID_SPEC_TREE,
                                Tree(
                                    Token("RULE", "fd_overwritable_root_element"),
                                    [
                                        Tree(
                                            Token("RULE", "fd_realization"),
                                            [
                                                INVALID_DEVICE_COMP_TREE,
                                                VALID_REALIZATION_DEPL_NAME_TREE,
                                                VALID_WHTBOX_WITH_FULL_QUALIFIED_NAME_TREE,
                                                VALID_BLKBOX_WITH_FULL_QUALIFIED_NAME_TREE,
                                                VALID_SERVICE_TREE,
                                            ],
                                        )
                                    ],
                                ),
                            ],
                        )
                    ],
                ),
            ],
        )
    ],
)

INVALID_REALIZATION_DEPL_WITH_SVC_DEPL_NO_TARGET_TREE = Tree(
    Token("RULE", "start"),
    [
        Tree(
            Token("RULE", "fd_model"),
            [
                CDEPL_FILE_PACKAGE_TREE,
                Tree(
                    Token("RULE", "fd_definition"),
                    [
                        Tree(
                            Token("RULE", "fd_general"),
                            [
                                None,
                                None,
                                VALID_SPEC_TREE,
                                Tree(
                                    Token("RULE", "fd_overwritable_root_element"),
                                    [
                                        Tree(
                                            Token("RULE", "fd_realization"),
                                            [
                                                VALID_DEVICE_COMP_TREE,
                                                VALID_REALIZATION_DEPL_NAME_TREE,
                                                VALID_WHTBOX_WITH_FULL_QUALIFIED_NAME_TREE,
                                                VALID_BLKBOX_WITH_FULL_QUALIFIED_NAME_TREE,
                                                INVALID_SERVICE_TREE,
                                            ],
                                        )
                                    ],
                                ),
                            ],
                        )
                    ],
                ),
            ],
        )
    ],
)
