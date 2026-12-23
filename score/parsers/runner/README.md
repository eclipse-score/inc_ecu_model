# Parser Runner

The runner exposes a common entry point for interface-model inputs and a
lower-level rule for merging registry pickle outputs.

`score_ecu_model_parser` parses Franca and Protobuf inputs and produces an
aggregate pickle. An optional text output provides a JSON view of the model.

```starlark
score_ecu_model_parser(
    name = "interface_model",
    franca_srcs = [":service.fidl"],
    franca_deps = [":common.fidl"],
    protobuf_deps = [":payload_proto"],
    interface_design_only = True,
)
```

Set `interface_design_only` to parse Franca design information without
deployment. Set `interface_depl_only` to parse deployment files using exactly
one model pickle in `model_pickles`. Other modes do not accept `model_pickles`.
The pickle must contain the FIDL design file graph used by deployment parsing.
Protobuf inputs are parsed normally.
Relative source paths in a design pickle are interpreted relative to the
parser's working directory.
Regenerate older design pickles if relative imports are ambiguous across
different build roots.

```starlark
score_ecu_model_parser(
    name = "deployed_interface_model",
    franca_srcs = [":service.fdepl"],
    model_pickles = [":interface_model"],
    interface_depl_only = True,
)
```

The `load_and_merge` rule remains available when parser targets or model
pickles have already been built independently. It accepts any number of target
labels or pickle file labels in a single `parsers` list. Each target must
provide exactly one default output file produced by `ModelRegistry.serialize()`.

```starlark
load_and_merge(
	name = "merged_model",
	parsers = [":parser_a", ":parser_b", ":parser_c"],
	out = "merged_model.pkl",
)
```

Inputs must be trusted pickle files containing ECU model objects. Their model
classes must be importable in the runner's Python environment.
Duplicate model element UUIDs are rejected. An empty list produces an empty registry.

Run the integration demo:

```sh
bazel run //score/parsers/runner/test/int/runner:load_and_merge_demo
```

Build the equivalent Bazel action and its artifacts:

```sh
bazel build //score/parsers/runner/test/int/runner:load_and_merge_build_demo
```

Build the unified parser entry point with both Franca and Protobuf inputs:

```sh
bazel build //score/parsers/runner/test/int/runner:score_ecu_model_parser_build_demo
```

The aggregate pickle is also produced by `ModelRegistry.serialize()` and can
be loaded with `ModelRegistry.deserialize()` or used as an input to another
merge. The optional JSON output contains a `data_types` mapping keyed by model UUID.