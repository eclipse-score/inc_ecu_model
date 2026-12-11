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

"""Bazel macros for parsing interface-model inputs and merging parser pickles."""

load("//score/parsers/franca_parser:franca_parser.bzl", "franca_parse")
load("//score/parsers/protobuf_parser:proto_parser.bzl", "protobuf_parse")

def _validate_params(
        franca_srcs,
        franca_deps,
        model_pickles,
        defined,
        need_preprocessor,
        import_uri_prefixes,
        interface_design_only,
        interface_depl_only):
    if franca_srcs:
        return
    if interface_design_only or interface_depl_only:
        fail("interface_design_only and interface_depl_only require Franca source inputs")
    if franca_deps:
        fail("franca_deps require franca_srcs")
    if defined or need_preprocessor or import_uri_prefixes:
        fail("Franca parser options require franca_srcs")
    if model_pickles:
        fail("model_pickles require franca_srcs")

def score_ecu_model_parser(
        name,
        franca_srcs = [],
        franca_deps = [],
        protobuf_deps = [],
        model_pickles = [],
        defined = [],
        need_preprocessor = False,
        import_uri_prefixes = [],
        interface_design_only = False,
        interface_depl_only = False,
        validate_model = False,
        out = None,
        txt_out = None,
        **kwargs):
    """Parse interface-model inputs with their frontends and merge the resulting registry pickles.

    Franca and Protobuf inputs are parsed independently. Deployment-only parsing
    uses one previously generated Franca design pickle.

    Args:
        name: Target name.
        franca_srcs: Franca source file labels.
        franca_deps: Franca dependency file labels.
        protobuf_deps: Protobuf targets providing descriptors.
        model_pickles: Exactly one model registry pickle label when interface_depl_only is set.
        defined: Symbols defined for Franca preprocessing.
        need_preprocessor: Whether to preprocess Franca inputs.
        import_uri_prefixes: URI prefixes to strip from Franca imports.
        interface_design_only: Select and parse FIDL files.
        interface_depl_only: Select and parse FDEPL and CDEPL files using an existing design model.
        validate_model: Validate input registries during the final merge.
        out: Optional output pickle name; defaults to the target name with a .pkl suffix.
        txt_out: Optional human-readable JSON output name.
        **kwargs: Common Bazel attributes forwarded to the generated targets.
    """
    _validate_params(
        franca_srcs = franca_srcs,
        franca_deps = franca_deps,
        model_pickles = model_pickles,
        defined = defined,
        need_preprocessor = need_preprocessor,
        import_uri_prefixes = import_uri_prefixes,
        interface_design_only = interface_design_only,
        interface_depl_only = interface_depl_only,
    )

    parser_targets = []
    if franca_srcs:
        franca_target = name + "_franca_parse"
        franca_parse(
            name = franca_target,
            srcs = franca_srcs,
            deps = franca_deps,
            defined = defined,
            need_preprocessor = need_preprocessor,
            import_uri_prefixes = import_uri_prefixes,
            interface_design_only = interface_design_only,
            interface_depl_only = interface_depl_only,
            model_pickles = model_pickles,
            **kwargs
        )
        parser_targets.append(":" + franca_target)

    if protobuf_deps:
        protobuf_target = name + "_protobuf_parse"
        protobuf_parse(
            name = protobuf_target,
            protobuf_deps = protobuf_deps,
            **kwargs
        )
        parser_targets.append(":" + protobuf_target)

    load_and_merge(
        name = name,
        out = out or name + ".pkl",
        parsers = parser_targets,
        txt_out = txt_out,
        validate_model = validate_model,
        **kwargs
    )

def _load_and_merge_impl(ctx):
    registry_files = []
    for parser_target in ctx.attr.parsers:
        target_files = parser_target[DefaultInfo].files.to_list()
        if len(target_files) != 1:
            fail("Parser target {} must provide exactly one registry pickle".format(parser_target.label))
        registry_files.extend(target_files)

    output_files = [ctx.outputs.out]
    args = ctx.actions.args()
    args.add_all(registry_files, before_each = "--registry-pickle")
    args.add("--output", ctx.outputs.out)
    if ctx.attr.validate_model:
        args.add("--validate-model")
    if ctx.outputs.txt_out:
        args.add("--text-output", ctx.outputs.txt_out)
        output_files.append(ctx.outputs.txt_out)

    ctx.actions.run(
        executable = ctx.executable._runner,
        inputs = registry_files,
        outputs = output_files,
        arguments = [args],
        mnemonic = "LoadAndMergeModels",
        progress_message = "Loading and merging IDL models for %{label}",
    )

    return [DefaultInfo(files = depset(output_files))]

load_and_merge = rule(
    implementation = _load_and_merge_impl,
    attrs = {
        "out": attr.output(mandatory = True, doc = "Final model pickle output."),
        "parsers": attr.label_list(
            allow_files = True,
            doc = "Targets each producing one pickle serialized by ModelRegistry.serialize().",
        ),
        "txt_out": attr.output(doc = "Optional human-readable merged output."),
        "validate_model": attr.bool(
            default = False,
            doc = "Validate parser model structure before merging model elements.",
        ),
        "_runner": attr.label(
            default = Label("//score/parsers/runner:run_load_and_merge"),
            executable = True,
            cfg = "exec",
        ),
    },
)
