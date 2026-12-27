// SPDX-License-Identifier: Apache-2.0
//! `tracing` support (feature `tracing`): a field formatter for `tracing_subscriber::fmt` that
//! cleans each event's message as it is written. The event itself is not changed, so other
//! layers still see the original.
//!
//! ```
//! # #[cfg(feature = "tracing")] {
//! use slopdam::tracing::CleanFields;
//! let subscriber = tracing_subscriber::fmt().fmt_fields(CleanFields::default()).finish();
//! # let _ = subscriber; }
//! ```

use crate::Sanitizer;
use std::fmt;
use tracing_core::field::{Field, Visit};
use tracing_subscriber::field::RecordFields;
use tracing_subscriber::fmt::format::Writer;
use tracing_subscriber::fmt::FormatFields;

/// Writes the `message` field cleaned by a [`Sanitizer`], then the other fields as `key=value`,
/// the way `tracing_subscriber`'s default field formatter does.
pub struct CleanFields {
    sanitizer: Sanitizer,
}

impl CleanFields {
    /// Clean with this sanitizer, for example the dev profile for log files.
    pub fn new(sanitizer: Sanitizer) -> Self {
        CleanFields { sanitizer }
    }
}

impl Default for CleanFields {
    /// The reader profile at the basic level.
    fn default() -> Self {
        CleanFields::new(Sanitizer::default())
    }
}

#[derive(Default)]
struct Collect {
    message: Option<String>,
    rest: Vec<(&'static str, String)>,
}

impl Visit for Collect {
    fn record_str(&mut self, field: &Field, value: &str) {
        if field.name() == "message" {
            self.message = Some(value.to_string());
        } else {
            self.rest.push((field.name(), format!("{value:?}")));
        }
    }

    fn record_debug(&mut self, field: &Field, value: &dyn fmt::Debug) {
        if field.name() == "message" {
            self.message = Some(format!("{value:?}"));
        } else {
            self.rest.push((field.name(), format!("{value:?}")));
        }
    }
}

impl<'writer> FormatFields<'writer> for CleanFields {
    fn format_fields<R: RecordFields>(&self, mut writer: Writer<'writer>, fields: R) -> fmt::Result {
        let mut c = Collect::default();
        fields.record(&mut c);
        let mut first = true;
        if let Some(message) = c.message {
            writer.write_str(&self.sanitizer.clean(&message))?;
            first = false;
        }
        for (key, value) in c.rest {
            if !first {
                writer.write_char(' ')?;
            }
            write!(writer, "{key}={value}")?;
            first = false;
        }
        Ok(())
    }
}
