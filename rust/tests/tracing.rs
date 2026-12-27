// SPDX-License-Identifier: Apache-2.0
#![cfg(feature = "tracing")]

use slopdam::tracing::CleanFields;
use slopdam::{Options, Sanitizer};
use std::io;
use std::sync::{Arc, Mutex};

#[derive(Clone, Default)]
struct Buffer(Arc<Mutex<Vec<u8>>>);

impl io::Write for Buffer {
    fn write(&mut self, b: &[u8]) -> io::Result<usize> {
        self.0.lock().unwrap().extend_from_slice(b);
        Ok(b.len())
    }
    fn flush(&mut self) -> io::Result<()> {
        Ok(())
    }
}

fn logged(fields: CleanFields, log: impl FnOnce()) -> String {
    let buf = Buffer::default();
    let out = buf.clone();
    let subscriber = tracing_subscriber::fmt()
        .with_writer(move || buf.clone())
        .with_ansi(false)
        .without_time()
        .with_target(false)
        .fmt_fields(fields)
        .finish();
    tracing::subscriber::with_default(subscriber, log);
    let bytes = out.0.lock().unwrap().clone();
    String::from_utf8(bytes).unwrap()
}

#[test]
fn cleans_the_message_and_keeps_fields() {
    let out = logged(CleanFields::default(), || {
        tracing::info!(rows = 3, "✅ **Saved** — done 🎉")
    });
    assert_eq!(out, " INFO Saved: done rows=3\n");
}

#[test]
fn dev_profile() {
    let dev = Sanitizer::new(&Options {
        profile: "dev".into(),
        ..Default::default()
    })
    .unwrap();
    let out = logged(CleanFields::new(dev), || {
        tracing::warn!(path = "/var/log — x", "⚠️ Disk at 91% — check")
    });
    assert_eq!(out, " WARN [WARN] Disk at 91% - check path=\"/var/log — x\"\n");
}
