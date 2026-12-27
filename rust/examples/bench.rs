// SPDX-License-Identifier: Apache-2.0
// Time Sanitizer::clean on each line of a JSON-lines file of {"input": ...} rows and print the
// per-line times in nanoseconds as a JSON array. scripts/bench_lines.py runs it:
//   cargo run --release --example bench -- FILE PROFILE LEVEL

use slopdam::{Options, Sanitizer};
use std::time::Instant;

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let lines: Vec<String> = std::fs::read_to_string(&args[1])
        .unwrap()
        .lines()
        .map(|l| {
            serde_json::from_str::<serde_json::Value>(l).unwrap()["input"]
                .as_str()
                .unwrap()
                .to_string()
        })
        .collect();
    let s = Sanitizer::new(&Options {
        profile: args[2].clone(),
        level: args[3].clone(),
        ..Default::default()
    })
    .unwrap();
    for l in &lines {
        s.clean(l); // warm up
    }
    let ns: Vec<u128> = lines
        .iter()
        .map(|l| {
            let t = Instant::now();
            s.clean(l);
            t.elapsed().as_nanos()
        })
        .collect();
    println!("{}", serde_json::to_string(&ns).unwrap());
}
