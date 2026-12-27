// SPDX-License-Identifier: Apache-2.0
/// <reference lib="dom" />
/**
 * Clean text while it streams, one finished line at a time.
 *
 *   import { cleanStream } from "@slopdam/core/stream";
 *   for await (const piece of cleanStream(chunks)) process.stdout.write(piece);
 *
 * cleanTransform() gives the same as a web TransformStream, for response.body piped through a
 * TextDecoderStream. StreamCleaner is the engine under both: feed(chunk) returns the text that
 * is ready, close() the rest.
 *
 * Joining every piece gives exactly Sanitizer.clean() of the whole text. A line is cleaned as
 * soon as its line break arrives; the last line waits for the end of the stream. Each piece
 * after the first starts with the line break that separates it from the one before.
 */
import { LINE_BREAK, splitlines } from "./pyregex.js";
import { Sanitizer, type LogLevel, type SanitizerOptions } from "./sanitizer.js";

export interface StreamOptions extends SanitizerOptions {
  /** dev: the log level of the text; a status tag the level already says is dropped. */
  logLevel?: LogLevel;
  /** Use this sanitizer instead of building one from the options. */
  sanitizer?: Sanitizer;
}

// A line that no rule changes. Cleaning "x\n" + line treats line as a later line of a longer
// text: its indent stays, and rules anchored at the start of the text (the dev status tag) skip it.
const ANCHOR = "x";
const BREAKS = new RegExp(LINE_BREAK.source, "g");

export class StreamCleaner {
  readonly sanitizer: Sanitizer;
  private readonly logLevel: LogLevel | undefined;
  private pending = ""; // text after the last line break
  private head: string[] = []; // raw lines before the first line that keeps any text
  private started = false;
  private closed = false;

  constructor(options: StreamOptions = {}) {
    const { sanitizer, logLevel, ...rest } = options;
    if (sanitizer && Object.keys(rest).length) throw new TypeError("give a sanitizer or options, not both");
    this.sanitizer = sanitizer ?? new Sanitizer(rest);
    this.logLevel = logLevel;
  }

  feed(chunk: string): string {
    if (this.closed) throw new Error("feed() after close()");
    if (typeof chunk !== "string") throw new TypeError(`chunks must be strings, not ${typeof chunk}`);
    const text = this.pending + chunk;
    let out = "";
    let start = 0;
    BREAKS.lastIndex = 0;
    for (let m = BREAKS.exec(text); m; m = BREAKS.exec(text)) {
      // Hold back a final "\r": "\n" may come next.
      if (m[0] === "\r" && m.index + 1 === text.length) break;
      out += this.line(text.slice(start, m.index));
      start = m.index + m[0].length;
    }
    this.pending = text.slice(start);
    return out;
  }

  close(): string {
    if (this.closed) return "";
    this.closed = true;
    const rest = this.pending;
    this.pending = "";
    return splitlines(rest).map((l) => this.line(l)).join("");
  }

  private line(line: string): string {
    if (!this.started) {
      // Until a line keeps text, the lines so far are the start of the text: clean them together.
      this.head.push(line);
      const out = this.sanitizer.clean(this.head.join("\n"), this.logLevel);
      if (out) {
        this.started = true;
        this.head = [];
      }
      return out;
    }
    // "" when the line is dropped, else "\n" and the cleaned line
    return this.sanitizer.clean(ANCHOR + "\n" + line, this.logLevel).slice(ANCHOR.length);
  }
}

/** Yield cleaned text for each finished line of chunks (an iterable or async iterable of strings). */
export async function* cleanStream(
  chunks: AsyncIterable<string> | Iterable<string>,
  options: StreamOptions = {},
): AsyncGenerator<string, void, undefined> {
  const cleaner = new StreamCleaner(options);
  for await (const chunk of chunks) {
    const out = cleaner.feed(chunk);
    if (out) yield out;
  }
  const out = cleaner.close();
  if (out) yield out;
}

/** A web TransformStream of strings that cleans each finished line (Node 20+, browsers, Deno, Bun). */
export function cleanTransform(options: StreamOptions = {}): TransformStream<string, string> {
  const cleaner = new StreamCleaner(options);
  return new TransformStream<string, string>({
    transform(chunk, controller) {
      const out = cleaner.feed(chunk);
      if (out) controller.enqueue(out);
    },
    flush(controller) {
      const out = cleaner.close();
      if (out) controller.enqueue(out);
    },
  });
}
