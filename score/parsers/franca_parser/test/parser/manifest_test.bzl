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

"""Analysis tests for Franca parser actions."""

load("@bazel_skylib//lib:unittest.bzl", "analysistest", "asserts")

def _manifest_test_impl(ctx):
    env = analysistest.begin(ctx)
    target_name = ctx.attr.target_under_test.label.name
    actions = [
        action
        for action in analysistest.target_actions(env)
        if action.mnemonic == "FileWrite" and
           any([output.basename == target_name + "_franca_files.json" for output in action.outputs.to_list()])
    ]
    asserts.equals(env, 1, len(actions), "Expected one manifest write action")
    if len(actions) != 1:
        return analysistest.end(env)

    manifest = json.decode(actions[0].content)
    srcs = [path for paths in manifest["srcs"].values() for path in paths]
    deps = [path for paths in manifest["deps"].values() for path in paths]
    asserts.equals(env, sorted(ctx.attr.expected_srcs), sorted([path.split("/")[-1] for path in srcs]))
    asserts.equals(env, sorted(ctx.attr.expected_deps), sorted([path.split("/")[-1] for path in deps]))
    for path in srcs + deps:
        asserts.true(env, not path.startswith("../"), "Paths must not include external repository prefixes")
        asserts.true(env, not path.startswith("external/"), "Paths must not include Bazel external prefixes")
        asserts.true(env, not path.startswith("bazel-bin/"), "Paths must not include Bazel output prefixes")
        asserts.true(env, not path.startswith("bazel-out/"), "Paths must not include Bazel output prefixes")
    asserts.equals(env, ["deps", "srcs"], sorted(manifest.keys()))
    return analysistest.end(env)

manifest_test = analysistest.make(
    _manifest_test_impl,
    attrs = {
        "expected_deps": attr.string_list(),
        "expected_srcs": attr.string_list(),
    },
)

def _parser_arguments_test_impl(ctx):
    env = analysistest.begin(ctx)
    actions = [action for action in analysistest.target_actions(env) if action.mnemonic == "FrancaModelParser"]
    asserts.equals(env, 1, len(actions), "Expected one Franca parser action")
    if len(actions) != 1:
        return analysistest.end(env)

    action = actions[0]
    argv = action.argv
    asserts.true(env, "--file-manifest" in argv)
    for removed_flag in ["--src", "--dep", "--import-root"]:
        asserts.true(env, removed_flag not in argv, "Did not expect {}".format(removed_flag))
    asserts.equals(env, ctx.attr.interface_design_only, "--interface-design-only" in argv)
    asserts.equals(env, ctx.attr.interface_depl_only, "--interface-depl-only" in argv)
    pickle_flag = "--model-pickles"
    asserts.equals(env, bool(ctx.attr.expected_pickle), pickle_flag in argv)
    if ctx.attr.expected_pickle and pickle_flag in argv:
        pickle_path = argv[argv.index(pickle_flag) + 1]
        asserts.equals(env, ctx.attr.expected_pickle, pickle_path.split("/")[-1])
        asserts.true(env, pickle_path in [file.path for file in action.inputs.to_list()])
    return analysistest.end(env)

parser_arguments_test = analysistest.make(
    _parser_arguments_test_impl,
    attrs = {
        "expected_pickle": attr.string(),
        "interface_depl_only": attr.bool(),
        "interface_design_only": attr.bool(),
    },
)
