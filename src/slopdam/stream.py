# SPDX-License-Identifier: Apache-2.0
"""Clean text while it streams, one finished line at a time.

    from slopdam.stream import clean_stream

    for piece in clean_stream(chunks):            # chunks: any iterable of str
        print(piece, end="", flush=True)

``aclean_stream`` does the same for an async iterable. ``StreamCleaner`` is the engine under
both: ``feed(chunk)`` returns the text that is ready, ``close()`` the rest.

Joining every piece gives exactly ``Sanitizer.clean()`` of the whole text. A line is cleaned
as soon as its line break arrives; the last line waits for the end of the stream. Each piece
after the first starts with the line break that separates it from the one before, so a line
is printed when it is finished and nothing waits on the next one.
"""
from __future__ import annotations

from typing import AsyncIterable, AsyncIterator, Iterable, Iterator, Optional

from .rules import Sanitizer

# A line that no rule changes. Cleaning "x\n" + line treats line as a later line of a longer
# text: its indent stays, and rules anchored at the start of the text (the dev status tag) skip it.
_ANCHOR = "x"


class StreamCleaner:
    """Feed text in pieces; get back the cleaned text of every finished line."""

    def __init__(self, sanitizer: Optional[Sanitizer] = None, levelno: Optional[int] = None, **options) -> None:
        if sanitizer is not None and options:
            raise TypeError("give a sanitizer or options, not both")
        self.sanitizer = sanitizer or Sanitizer(**options)
        self.levelno = levelno
        self._pending = ""  # text after the last line break
        self._head: list = []  # raw lines before the first line that keeps any text
        self._started = False  # whether any text has been returned
        self._closed = False

    def feed(self, chunk: str) -> str:
        if self._closed:
            raise ValueError("feed() after close()")
        if not isinstance(chunk, str):
            raise TypeError(f"chunks must be str, not {type(chunk).__name__}")
        lines = (self._pending + chunk).splitlines(keepends=True)
        # A line is finished once a line break follows it. Hold back a final "\r": "\n" may come next.
        last = lines[-1] if lines else ""
        self._pending = lines.pop() if last and (last.splitlines()[0] == last or last.endswith("\r")) else ""
        return "".join(self._line(line.splitlines()[0]) for line in lines)

    def close(self) -> str:
        if self._closed:
            return ""
        self._closed = True
        rest, self._pending = self._pending, ""
        return "".join(self._line(line) for line in rest.splitlines())

    def _line(self, line: str) -> str:
        if not self._started:
            # Until a line keeps text, the lines so far are the start of the text: clean them together.
            self._head.append(line)
            out = self.sanitizer.clean("\n".join(self._head), self.levelno)
            if out:
                self._started, self._head = True, []
            return out
        out = self.sanitizer.clean(_ANCHOR + "\n" + line, self.levelno)
        return out[len(_ANCHOR):]  # "" when the line is dropped, else "\n" and the cleaned line


def clean_stream(chunks: Iterable[str], sanitizer: Optional[Sanitizer] = None, levelno: Optional[int] = None,
                 **options) -> Iterator[str]:
    """Yield cleaned text for each finished line of ``chunks``; options as for ``Sanitizer``."""
    cleaner = StreamCleaner(sanitizer, levelno, **options)
    for chunk in chunks:
        out = cleaner.feed(chunk)
        if out:
            yield out
    out = cleaner.close()
    if out:
        yield out


async def aclean_stream(chunks: AsyncIterable[str], sanitizer: Optional[Sanitizer] = None,
                        levelno: Optional[int] = None, **options) -> AsyncIterator[str]:
    """``clean_stream`` for an async iterable, such as the text deltas of a streaming model response."""
    cleaner = StreamCleaner(sanitizer, levelno, **options)
    async for chunk in chunks:
        out = cleaner.feed(chunk)
        if out:
            yield out
    out = cleaner.close()
    if out:
        yield out
