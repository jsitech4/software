# Grandmasters Arena v1.0

A local browser chess application with a real Stockfish WebAssembly opponent. Built in HTML, CSS, and JavaScript, with a small Node.js static server. No API key, subscription, or backend account is required. Internet access is required for the initial npm dependency installation. After that, the game runs locally.

## Run (Windows / VS Code / Codex)

1. Install Node.js 20 or later (22 LTS or a supported newer LTS recommended).
2. Extract this folder, open it in VS Code, then open its terminal.
3. Run:

```powershell
npm install
npm test
npm start
```

Open http://localhost:4173 in Edge or Chrome. Keep the terminal running. Ctrl+C stops the server. Do not open `public/index.html` directly with `file://` — Web Workers and the JavaScript module require the local HTTP server.

The npm Stockfish package contains several large engine builds, so the initial install can be substantial. The default application loads only the lite single-thread engine at runtime. Choose Full for a stronger search, with higher memory and initial load requirements. The server serves the matching WASM beside the worker. `PORT` can override the default port.

## Playing

Choose a side, opponent style, strength, search time, engine build and clock, then click Start new game. Click a piece and its destination, or drag it. Select the promotion piece when needed. White moves first. For maximum playing strength, choose Maximum strength, Unrestricted, Full and 10–30 seconds. Search strength also depends on hardware and time control; these are not certified human Elo ratings.

The other five opponent styles are experimental heuristics inspired by broad chess styles: Tal (attack), Karpov (positional), Kasparov (dynamic), Carlsen (solid/endgame), and Petrosian (defensive). With Unrestricted strength they examine three Stockfish candidate moves and prefer a style-relevant move only if it is close to the best evaluation at the same depth. They are not historical player models, and may select the same move. At reduced skill levels, Stockfish's internal weakening is used rather than combining it with the style selector. Maximum strength uses one principal variation and no stylistic bias.

Hint / analyse runs a three-line unrestricted analysis, highlights the first move and shows evaluation from White's perspective. Analysis is on demand, not a full post-game review. A new move clears it. Flip the board at any time. Undo in engine mode normally removes the last pair of moves, and in local mode removes one. PGN export/import, FEN loading, and local autosave are included. Restore saved is explicit so that opening the app does not overwrite a prior game. Clock restoration pauses timed games.

Replay controls below the board let you jump to the first position, step backwards and forwards, and return to the live board without altering the game. Keyboard shortcuts are available when a text field is not focused: Left/Right arrows replay positions, Home/End jump to first/live, F flips the board, H opens a hint, and U undoes when enabled. Sound effects can be disabled in Match setup.

Game tools accepts pasted FEN or PGN through **Load pasted game**, or a `.pgn` file through **Import PGN file**. A successful import reports its detected format and side to move. Imported positions entered while Training Arena is selected open as a normal local board instead of being replaced by a drill.

**Review last move** uses Stockfish to inspect the position before and after your latest move. It reports an engine preference, estimated centipawn loss, and a Best move / Good move / Inaccuracy / Mistake / Blunder label. This is an on-demand local analysis; longer searches generally produce more reliable feedback.

## Training Arena

Choose **Training arena**, select Tactical vision, Opening discipline, or Endgame technique, then start a new game. The arena currently provides six short, guided foundation drills. A drill:

- gives a clear objective and accepts only the teaching line;
- highlights the next move and explains the idea when you request a hint;
- records solved drills, hints, mistakes, and streaks in local browser storage; and
- produces a coach report that directs the next drill toward your lowest-scoring area.

The coach data never leaves the browser. The drills teach patterns and principles; use the regular Stockfish analysis after a drill or in a full game to explore alternatives more deeply. This is intentionally not represented as a substitute for a human coach or as a guarantee of playing strength.

### Example: load the position from your screenshot

Select Black and paste this reconstructed FEN into the import box, then click Load FEN:

```
7R/R2p2K1/P7/8/p2p4/1pkb3P/5QB1/8 b - - 0 1
```

The piece placement is inferred from the screenshot. Castling/en-passant rights and move counters are assumed because they are not available in the image.

## Structure

- `public/index.html`: board and controls
- `public/style.css`: responsive interface
- `public/app.js`: game, rules integration, clocks, import/export, storage
- `public/engine.js`: UCI worker adapter and style selection
- `server.mjs`: local HTTP server, correct WASM MIME type, dependency discovery
- `tests.mjs`: UCI parser, style guardrails, mocked UCI handshake, chess.js integration
- `CODEX_PROMPT.md`: instructions to continue and verify the project in Codex

## Known limits and verification

The app is for local training, not for assistance during third-party competitive games. It does not implement Chess960, online matchmaking, opening databases, endgame tablebases, or a trained human-style model. Standard game rules are delegated to chess.js; clock forfeits and draw handling are simplified (e.g. no formal claim procedure or full FIDE possible-mate adjudication on time). Imported games have no reconstructed historical clock values. Unicode pieces depend on installed fonts. The saved game does not store time elapsed since the last save. PGN records the move history; manual resignations and time forfeits are not recorded as formal PGN results in v1.

Source syntax and dependency-free/mocked tests were run in the authoring environment. npm registry DNS was unavailable, so the actual engine, chess.js integration, and browser UI could not be exercised end-to-end there. Run `npm install`, `npm test`, and the manual acceptance checklist in Codex on your system. Do not treat the application as fully validated until these pass.

## Dependencies / licensing

- chess.js (BSD-2-Clause): https://github.com/jhlywa/chess.js
- Stockfish.js (engine GPL-3.0): https://github.com/nmrugg/stockfish.js
- Stockfish upstream: https://github.com/official-stockfish/Stockfish

No engine binaries are bundled in this source ZIP; npm installs them separately. Preserve upstream notices and comply with GPL source obligations if redistributing the engine.
