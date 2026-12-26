# Synthetic data only

`synthetic/` contains ten invented ExampleCtl/SampleCtl queries across the five
proposed query categories, ten short documents/chunks and twenty authored
positive/explicit-zero judgments. The examples describe fictional tools.

`split_manifest.json` explicitly labels them synthetic. They test schemas,
offset/evidence mapping, ID consistency, development splits and error handling.
They are not a benchmark, human agreement study, retrieval-quality result or
scientific pilot. Do not mix them with downloaded or annotated real data.
