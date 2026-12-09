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

"""Bazel rule for parsing Franca source targets into model registry pickles."""

def _franca_parse_impl(ctx):
    output = ctx.actions.declare_file(ctx.label.name + ".pkl")
    manifest = ctx.actions.declare_file(ctx.label.name + "_franca_files.json")
    import_roots = {}
    for file in ctx.files.srcs + ctx.files.deps:
        root = "/".join([part for part in [file.root.path, file.owner.workspace_root] if part])
        import_roots[root or "."] = True
    ctx.actions.write(
        output = manifest,
        content = json.encode({
            "deps": [file.path for file in ctx.files.deps],
            "import_roots": import_roots.keys(),
            "srcs": [file.path for file in ctx.files.srcs],
        }),
    )

    args = ctx.actions.args()
    args.add("--file-manifest", manifest)
    args.add_all(ctx.attr.import_uri_prefixes, before_each = "--import-uri-prefix")
    args.add_all(ctx.attr.defined, before_each = "--defined")
    if ctx.attr.need_preprocessor:
        args.add("--need-preprocessor")
    args.add("--output", output)

    ctx.actions.run(
        executable = ctx.executable._parser_runner,
        inputs = ctx.files.srcs + ctx.files.deps + [manifest],
        outputs = [output],
        arguments = [args],
        mnemonic = "FrancaModelParser",
        progress_message = "Parsing Franca model for %{label}",
    )

    return [DefaultInfo(files = depset([output]))]

_franca_parse = rule(
    implementation = _franca_parse_impl,
    attrs = {
        "defined": attr.string_list(),
        "deps": attr.label_list(allow_files = [".fidl", ".fdepl", ".cdepl"]),
        "import_uri_prefixes": attr.string_list(doc = "URI prefixes to strip; the first match is used. Each must end with '/'."),
        "need_preprocessor": attr.bool(default = False),
        "srcs": attr.label_list(allow_files = [".fidl", ".fdepl", ".cdepl"], mandatory = True),
        "_parser_runner": attr.label(
            default = Label("//score/parsers/franca_parser:franca_model_parser_runner"),
            cfg = "exec",
            executable = True,
        ),
    },
)

def franca_parse(name, srcs, deps = [], defined = [], need_preprocessor = False, import_uri_prefixes = [], **kwargs):
    """Create a Franca parsing action whose default output is a registry pickle."""
    _franca_parse(
        name = name,
        srcs = srcs,
        deps = deps,
        defined = defined,
        need_preprocessor = need_preprocessor,
        import_uri_prefixes = import_uri_prefixes,
        **kwargs
    )
