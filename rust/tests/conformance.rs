// SPDX-License-Identifier: Apache-2.0
// Every case in spec/conformance.json, for both profiles, and the embedded spec matches spec/.
// These read ../spec, so they run in the repository and are skipped in the published crate;
// in CI a missing spec is an error.

use slopdam::{Options, Sanitizer, LEVEL_CRITICAL, LEVEL_DEBUG, LEVEL_ERROR, LEVEL_INFO, LEVEL_WARNING};
use std::path::Path;

fn spec_dir() -> Option<&'static Path> {
    let dir = Path::new(concat!(env!("CARGO_MANIFEST_DIR"), "/../spec"));
    assert!(dir.exists() || std::env::var_os("CI").is_none(), "../spec is missing");
    dir.exists().then_some(dir)
}

#[test]
fn embedded_spec_matches_the_repository() {
    let Some(dir) = spec_dir() else { return };
    let repo = std::fs::read_to_string(dir.join("rules.json")).unwrap();
    let embedded = include_str!("../src/spec.json");
    assert!(
        repo == embedded,
        "rust/src/spec.json is out of date: copy spec/rules.json over it"
    );
}

#[test]
fn conformance() {
    let Some(dir) = spec_dir() else { return };
    let cases: serde_json::Value =
        serde_json::from_str(&std::fs::read_to_string(dir.join("conformance.json")).unwrap()).unwrap();
    let (mut n, mut failed) = (0, Vec::new());
    for group in cases["groups"].as_array().unwrap() {
        for case in group["cases"].as_array().unwrap() {
            let opts = &case["options"];
            let level = opts["level"].as_str().unwrap_or("basic");
            let dash = opts["dash_inline"].as_str().unwrap_or("colon");
            let levelno = opts["log_level"]
                .as_str()
                .map(|l| match l.to_ascii_uppercase().as_str() {
                    "DEBUG" => LEVEL_DEBUG,
                    "INFO" => LEVEL_INFO,
                    "WARNING" => LEVEL_WARNING,
                    "ERROR" => LEVEL_ERROR,
                    _ => LEVEL_CRITICAL,
                });
            let input = case["input"].as_str().unwrap();
            for profile in ["reader", "dev"] {
                let s = Sanitizer::new(&Options {
                    profile: profile.into(),
                    level: level.into(),
                    dash_inline: dash.into(),
                    ..Default::default()
                })
                .unwrap();
                let got = s.clean_level(input, levelno);
                let want = case[profile].as_str().unwrap();
                n += 1;
                if got != want {
                    failed.push(format!(
                        "{} {profile}: {input:?} -> {got:?}, want {want:?}",
                        group["id"]
                    ));
                } else if s.clean_level(want, levelno) != want {
                    failed.push(format!("{} {profile}: not idempotent on {want:?}", group["id"]));
                }
            }
        }
    }
    assert!(
        failed.is_empty(),
        "{} of {n} failed:\n{}",
        failed.len(),
        failed.join("\n")
    );
}
