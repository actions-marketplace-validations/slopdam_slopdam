// SPDX-License-Identifier: Apache-2.0
// Differential check against the Python reference: SLOPDAM_DIFF_CASES names a JSON-lines file of
// {"i": input, "r": reader output, "d": dev output} written by Python. Skipped when it is not set.

use slopdam::{Options, Sanitizer};

#[test]
fn matches_python_on_random_inputs() {
    let Ok(path) = std::env::var("SLOPDAM_DIFF_CASES") else {
        return;
    };
    let reader = Sanitizer::default();
    let dev = Sanitizer::new(&Options {
        profile: "dev".into(),
        ..Default::default()
    })
    .unwrap();
    let (mut n, mut bad) = (0, Vec::new());
    for line in std::fs::read_to_string(path).unwrap().lines() {
        let c: serde_json::Value = serde_json::from_str(line).unwrap();
        let input = c["i"].as_str().unwrap();
        let (r, d) = (reader.clean(input), dev.clean(input));
        n += 1;
        if let Some(want) = c.get("f") {
            // Python counts code points; this crate counts bytes.
            let cp = |b: usize| input[..b].chars().count();
            let got: Vec<serde_json::Value> = reader
                .findings(input)
                .into_iter()
                .map(|f| serde_json::json!([f.rule_id, cp(f.start), cp(f.end), f.text, f.fix]))
                .collect();
            if &serde_json::Value::Array(got.clone()) != want {
                bad.push(format!("findings {input:?}\n  got  {got:?}\n  want {want}"));
            }
        }
        if r != c["r"].as_str().unwrap() || d != c["d"].as_str().unwrap() {
            bad.push(format!(
                "{input:?}\n  reader {r:?} want {:?}\n  dev    {d:?} want {:?}",
                c["r"], c["d"]
            ));
        }
    }
    assert!(
        bad.is_empty(),
        "{} of {n} differ, first ones:\n{}",
        bad.len(),
        bad[..bad.len().min(5)].join("\n")
    );
}
