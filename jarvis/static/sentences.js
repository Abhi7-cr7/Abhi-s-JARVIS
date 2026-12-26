// Split streamed text into speakable sentences. Returns [ready, remainder].
export function takeSentences(buffer) {
  const ready = [];
  const end = /[.!?…।]+["')\]]*\s+|[。！？]+|\n+/g;
  let start = 0, match;
  while ((match = end.exec(buffer))) {
    const piece = buffer.slice(start, end.lastIndex).trim();
    // Very short pieces ("Dr." or "1.") stay attached to what follows.
    if (piece.length < 12) continue;
    ready.push(piece);
    start = end.lastIndex;
  }
  return [ready, buffer.slice(start)];
}
