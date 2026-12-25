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

visibility(["//..."])

def _repository_relative_path(file):
    parts = file.short_path.split("/")
    if len(parts) >= 3 and parts[0] == "..":
        parts = parts[2:]
    if not parts or ".." in parts:
        fail("Could not derive a repository-relative Franca path from {}".format(file.short_path))
    return "/".join(parts)

def _add_grouped_file(groups, file):
    relative_path = _repository_relative_path(file)
    if file.path == relative_path:
        prefix = ""
    else:
        suffix = "/" + relative_path
        if not file.path.endswith(suffix):
            fail("Could not derive a physical prefix for {} from {}".format(relative_path, file.path))
        prefix = file.path[:-len(relative_path)]

    files = groups.get(prefix)
    if files == None:
        files = []
        groups[prefix] = files
    if relative_path not in files:
        files.append(relative_path)

def _franca_parse_impl(ctx):
    if ctx.attr.interface_design_only:
        extensions = ["fidl"]
    elif ctx.attr.interface_depl_only:
        extensions = ["fdepl", "cdepl"]
    else:
        extensions = None

    srcs = ctx.files.srcs
    deps = ctx.files.deps
    if extensions != None:
        srcs = [file for file in srcs if file.extension in extensions]
        deps = [file for file in deps if file.extension in extensions]
    output = ctx.actions.declare_file(ctx.label.name + ".pkl")
    manifest = ctx.actions.declare_file(ctx.label.name + "_franca_files.json")
    src_groups = {}
    dep_groups = {}
    for file in srcs:
        _add_grouped_file(src_groups, file)
    for file in deps:
        _add_grouped_file(dep_groups, file)
    ctx.actions.write(
        output = manifest,
        content = json.encode({
            "deps": dep_groups,
            "srcs": src_groups,
        }),
    )

    args = ctx.actions.args()
    args.add("--file-manifest", manifest)
    args.add_all(ctx.attr.import_uri_prefixes, before_each = "--import-uri-prefix")
    args.add_all(ctx.attr.defined, before_each = "--defined")
    if ctx.attr.need_preprocessor:
        args.add("--need-preprocessor")
    if ctx.attr.interface_design_only:
        args.add("--interface-design-only")
    if ctx.attr.interface_depl_only:
        args.add("--interface-depl-only")
    args.add_all(ctx.files.model_pickles, before_each = "--model-pickles")
    if ctx.attr.pdu_enabled:
        args.add("--pdu_enabled")
    args.add("--output", output)

    inputs = srcs + deps + [manifest]
    inputs.extend(ctx.files.model_pickles)
    progress_message = "Parsing Franca model for %{label}"
    if ctx.attr.interface_depl_only and ctx.files.model_pickles:
        progress_message = "WARNING: Using the supplied FIDL design pickle for deployment parsing; ensure it is current for %{label}"

    ctx.actions.run(
        executable = ctx.executable._parser_runner,
        inputs = inputs,
        outputs = [output],
        arguments = [args],
        mnemonic = "FrancaModelParser",
        progress_message = progress_message,
    )

    return [DefaultInfo(files = depset([output]))]

_franca_parse = rule(
    implementation = _franca_parse_impl,
    attrs = {
        "defined": attr.string_list(),
        "deps": attr.label_list(allow_files = True),
        "import_uri_prefixes": attr.string_list(doc = "URI prefixes to strip; the first match is used. Each must end with '/'."),
        "interface_depl_only": attr.bool(default = False, doc = "Parse deployment files using a prior FIDL design pickle."),
        "interface_design_only": attr.bool(default = False, doc = "Generate a FIDL-only design model."),
        "model_pickles": attr.label_list(
            allow_files = [".pkl"],
            doc = "One model registry pickle input; interface_depl_only requires a FIDL design graph.",
        ),
        "need_preprocessor": attr.bool(default = False),
        "pdu_enabled": attr.bool(default = False),
        "srcs": attr.label_list(allow_files = True, mandatory = True),
        "_parser_runner": attr.label(
            default = Label("//score/parsers/franca_parser:franca_model_parser_runner"),
            cfg = "exec",
            executable = True,
        ),
    },
)

def franca_parse(name, srcs, deps = [], defined = [], need_preprocessor = False, import_uri_prefixes = [], interface_design_only = False, interface_depl_only = False, model_pickles = [], pdu_enabled = False, **kwargs):
    """Create a Franca parsing action whose output is a registry pickle."""
    _franca_parse(
        name = name,
        srcs = srcs,
        deps = deps,
        defined = defined,
        interface_depl_only = interface_depl_only,
        interface_design_only = interface_design_only,
        model_pickles = model_pickles,
        need_preprocessor = need_preprocessor,
        pdu_enabled = pdu_enabled,
        import_uri_prefixes = import_uri_prefixes,
        **kwargs
    )
