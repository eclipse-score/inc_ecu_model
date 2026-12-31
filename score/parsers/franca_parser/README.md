# Franca Interface Parsing

This package parses Franca files and transforms them into the shared ECU model.

## How to use

### Python (internal)

The parser implementation is internal to the Franca parser package.

Use `FrancaParser` to parse the input files, then `FrancaFileGraphTransformer` to transform them:

```python
from score.parsers.franca_parser.parser import FrancaParser
from score.parsers.franca_parser.transformer.file_graph_transformer import FrancaFileGraphTransformer

parsed_files = FrancaParser(root_files, dependency_files).parse_files()
graph = FrancaFileGraphTransformer(parsed_files)
graph.transform_files()
```

`FrancaParser` supports `.fidl`, `.fcdl`, `.fsdl`, `.fdepl`, and `.cdepl` sources.
Nested FCDL devices are preserved in the Franca parser's private model but ignored
when building the shared ECU model. Multiple top-level FCDL device declarations with
the same fully qualified name in a parsed file graph are rejected.
To use the PDU deployment grammar for `.fdepl` and `.cdepl`, enable it explicitly:

```python
parsed_files = FrancaParser(root_files, dependency_files, pdu_enabled=True).parse_files()
```
Use `--interface-design-only` for design parsing, then `--interface-depl-only`
with one `--model-pickles` path for deployment parsing.
Both modes accept mixed inputs: design-only selects FIDL files, while deployment-only
selects FDEPL and CDEPL files and uses the design pickle instead of FIDL sources.
Without either mode, the existing parsing behavior is unchanged.
The runner accepts input files only through `--file-manifest`. Its `srcs` and `deps`
values map temporary physical prefixes to repository-relative file paths. Prefixes
are used only to open files; imports, deduplication, transformed models, and pickles
use repository-relative paths as file identities.

### Bazel

Use the shared parser macro to generate a registry pickle:

```python
load("@score_inc_ecu_model//score/parsers/runner:parsers.bzl", "score_ecu_model_parser")

score_ecu_model_parser(
    name="my_model",
    franca_srcs=["my_interface.fidl"],
    interface_design_only=True,
)
```

The lower-level `franca_parse` macro uses `interface_design_only`,
`interface_depl_only`, and `model_pickles` for these modes.

Applications deserializing a registry containing a Franca design graph can depend on
`@score_inc_ecu_model//score/parsers/franca_parser/model` for its model types, rather than the parser implementation.
Add the relevant shared ECU model targets as direct dependencies too, including
`@score_inc_ecu_model//score/ecu_model` for `ModelRegistry`.

## Tests

Run the parser test suite with:

```sh
bazel test --config=ruff //score/parsers/franca_parser/...
```

The parser-to-model integration test can also be run separately:

```sh
bazel test //score/parsers/franca_parser/test/parser:fidl_registry_integration_test --test_output=errors
```
