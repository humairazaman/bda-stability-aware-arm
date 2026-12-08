"""Export the representative rule labels from the verified STEP-11 artifacts."""

import argparse
import csv
import json
from pathlib import Path

from bda_arm.shared.ingestion import sha256_file
from bda_arm.shared.preprocessing import build_items, map_raw_category, parse_time_bin


ROOT = Path(__file__).resolve().parents[3]
ARTIFACT_ID = (
    "source-c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45"
    "__paper-independent-identity-categories-v1-0dab0e14-e35791df-79e4fe83"
)
TOKENS = (
    "ROAD_HIG", "WEATHER_RAI", "TIME_T5", "CAUSE_RAW_da8cfd7b639b9fbc",
    "VEHICLE_RAW_144fb9f4e409fe33", "VEHICLE_RAW_afa6cb8357c20323",
    "VEHICLE_RAW_6fd12143386a0d13", "COLLISION_RAW_ea982897fbbd5ea6",
    "COLLISION_RAW_41852db6f98319d4", "SEVERITY_MINOR", "SEVERITY_FATAL",
)
FIELDS = ("encoded_token", "source_feature", "source_column", "original_value",
          "value_type", "verification_source", "status")
MINING_YEARS = tuple(str(year) for year in range(2020, 2025))


def verified_file(path, expected_sha, expected_size=None):
    digest, size = sha256_file(path)
    if digest != expected_sha or (expected_size is not None and size != expected_size):
        raise ValueError(f"STEP-11 fingerprint mismatch: {path.relative_to(ROOT)}")
    return path


def mapping_rows():
    manifest_path = ROOT / "artifacts/manifests" / f"paper_input_{ARTIFACT_ID}.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest["artifact_id"] != ARTIFACT_ID or not manifest["validation_status"].startswith(
        "PREPROCESSING_VALIDATED;"
    ):
        raise ValueError("Expected the validated STEP-11 artifact")

    mapping_path = verified_file(ROOT / "configs/category_mappings.yaml", manifest["mapping_config_sha256"])
    schema_path = verified_file(ROOT / "configs/data_schema.yaml", manifest["schema_config_sha256"])
    code_path = verified_file(Path(__file__).with_name("preprocessing.py"), manifest["implementation_sha256"])
    mapping = json.loads(mapping_path.read_text(encoding="utf-8"))
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    vocabulary_entry = next(e for e in manifest["data_files"]["transactions"] if e["path"] == "vocabulary.json")
    vocabulary_path = verified_file(
        ROOT / manifest["outputs"]["transactions"] / vocabulary_entry["path"],
        vocabulary_entry["sha256"], vocabulary_entry["size_bytes"],
    )
    vocabulary = json.loads(vocabulary_path.read_text(encoding="utf-8"))
    if vocabulary["mapping_id"] != mapping["mapping_id"]:
        raise ValueError("Vocabulary and mapping configuration differ")
    features = {item["token"]: item for item in vocabulary["features"]}

    profile_entry = next(e for e in manifest["result_files"] if e["path"] == "category_profiles.csv")
    profile_path = verified_file(
        ROOT / manifest["outputs"]["results"] / profile_entry["path"],
        profile_entry["sha256"], profile_entry["size_bytes"],
    )
    with profile_path.open(encoding="utf-8", newline="") as stream:
        profile_rows = [(i, row) for i, row in enumerate(csv.DictReader(stream), 2)
                        if row["source_year"] in MINING_YEARS]

    for token in TOKENS:
        if token in vocabulary["severity_tokens"]:
            label = token.removeprefix("SEVERITY_")
            if build_items({}, label) != [token]:
                raise ValueError(f"Severity token differs from STEP-11 implementation: {token}")
            headers = list(dict.fromkeys(
                schema["fields"][field]["source_columns_by_year"][year]
                for field in mapping["severity"]["required_fields"] for year in MINING_YEARS
            ))
            yield (token, "severity_label", " / ".join(headers), label, "derived event class",
                   f"{mapping_path.relative_to(ROOT)}:22; {code_path.relative_to(ROOT)}:53; "
                   f"{schema_path.relative_to(ROOT)}:101; {vocabulary_path.relative_to(ROOT)}", "VERIFIED")
            continue

        saved = features[token]
        factor = saved["factor"]
        definition = mapping["factors"][factor]
        columns = dict.fromkeys(definition["source_columns_by_year"][year] for year in MINING_YEARS)
        source_column = " / ".join(column for column in columns if column is not None)
        vocabulary_reference = f"{vocabulary_path.relative_to(ROOT)} (features token {token})"
        if factor == "time":
            limits = next(row for row in mapping["time_bins"] if row["token"] == token)
            start, end = (f"{minute // 60:02d}:{minute % 60:02d}"
                          for minute in (limits["start_minute"], limits["end_minute"]))
            if any(parse_time_bin(value)[0] != token for value in (start, end, saved["raw_value"])):
                raise ValueError(f"Time bin differs from STEP-11 implementation: {token}")
            yield (token, factor, source_column, f"{start}–{end}", "derived inclusive time bin",
                   f"{mapping_path.relative_to(ROOT)}:37; {code_path.relative_to(ROOT)}:93; "
                   f"{vocabulary_reference}", "VERIFIED")
            continue

        matches = [(line, row["raw_value"]) for line, row in profile_rows
                   if row["factor"] == factor and row["source_column"] in columns
                   and map_raw_category(factor, row["raw_value"], definition.get("values")) == token]
        if {value for _, value in matches} != {saved["raw_value"]}:
            raise ValueError(f"Vocabulary value is absent or ambiguous in the frozen raw profiles: {token}")
        yield (token, factor, source_column, saved["raw_value"], "literal source category",
               f"{vocabulary_reference}; {profile_path.relative_to(ROOT)}:{matches[0][0]}", "VERIFIED")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "results/rule_token_mapping/representative_rule_tokens.csv")
    args = parser.parse_args()
    rows = list(mapping_rows())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(FIELDS)
        writer.writerows(rows)
    print(f"Verified {len(rows)} tokens. Wrote {args.output}")


if __name__ == "__main__":
    main()
