import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { parseInfo, chooseMove, Engine } from "./public/engine.js";
import {
  PUZZLES,
  GUIDED_ARENA_POSITIONS,
  recordGuidedChoice,
  blankStats,
  recordAttempt,
  coachReport,
  pickPuzzle,
  markForReview,
  dueReviewIds,
  dailyProgress,
} from "./public/training.js";
test("parse UCI principal variations and reject bounds", () => {
  assert.deepEqual(
    parseInfo("info depth 15 multipv 2 score cp -35 nodes 10 pv e2e4 e7e5"),
    { depth: 15, rank: 2, kind: "cp", score: -35, pv: ["e2e4", "e7e5"] },
  );
  assert.equal(parseInfo("info depth 20 score cp 10 lowerbound pv e2e4"), null);
  assert.equal(parseInfo("info depth 8 score mate 3 pv h7h8q").kind, "mate");
});
test("style selection is constrained by score and preserves forced mate", () => {
  const legal = [
    { lan: "g1f3", to: "f3", san: "Nf3", piece: "n", color: "w" },
    { lan: "e2e4", to: "e4", san: "e4", piece: "p", color: "w" },
  ];
  const result = {
    best: "g1f3",
    lines: [
      { depth: 12, kind: "cp", score: 20, pv: ["g1f3"] },
      { depth: 12, kind: "cp", score: 18, pv: ["e2e4"] },
    ],
  };
  assert.equal(chooseMove(result, legal, "best"), "g1f3");
  assert.equal(chooseMove(result, legal, "positional"), "e2e4");
  result.lines[1].score = -50;
  assert.equal(chooseMove(result, legal, "positional"), "g1f3");
  result.lines[0].kind = "mate";
  assert.equal(chooseMove(result, legal, "attack"), "g1f3");
});
test("UCI adapter handshakes, streams info and completes", async () => {
  const previous = globalThis.Worker;
  const commands = [];
  globalThis.Worker = class {
    postMessage(c) {
      commands.push(c);
      const response =
        c === "uci"
          ? "uciok"
          : c === "isready"
            ? "readyok"
            : c.startsWith("go ")
              ? "info depth 10 score cp 12 pv e2e4\nbestmove e2e4"
              : null;
      if (response) queueMicrotask(() => this.onmessage({ data: response }));
    }
    terminate() {}
  };
  try {
    const engine = new Engine(() => {});
    const r = await engine.search("/mock.js", {
      fen: "test",
      startFen: "start",
      moves: ["e2e4", "e7e5"],
      time: 10,
    });
    assert.equal(r.best, "e2e4");
    assert.equal(r.lines[0].score, 12);
    assert.ok(commands.includes("position fen start moves e2e4 e7e5"));
    engine.close();
  } finally {
    globalThis.Worker = previous;
  }
});
test("chess.js rule integration (requires npm install)", async (t) => {
  let Chess;
  try {
    ({ Chess } = await import("chess.js"));
  } catch (e) {
    if (e.code === "ERR_MODULE_NOT_FOUND") {
      t.skip("Dependencies not installed");
      return;
    }
    throw e;
  }
  const g = new Chess();
  assert.equal(g.moves().length, 20);
  assert.throws(() => g.move("e2e5"));
  for (const m of ["f3", "e5", "g4", "Qh4#"]) g.move(m);
  assert.ok(g.isCheckmate());
  const promo = new Chess("4k3/P7/8/8/8/8/8/4K3 w - - 0 1");
  assert.equal(
    promo.moves({ square: "a7", verbose: true }).filter((x) => x.promotion)
      .length,
    4,
  );
  promo.move("a7a8n");
  assert.equal(promo.get("a8").type, "n");
  const other = new Chess();
  other.loadPgn(g.pgn());
  assert.equal(other.fen(), g.fen());
});
test("training lines are legal and coach tracks the skill area", async () => {
  const { Chess } = await import("chess.js");
  assert.ok(PUZZLES.length >= 200);
  for (const puzzle of PUZZLES) {
    const game = new Chess(puzzle.fen);
    for (const step of puzzle.line) {
      assert.doesNotThrow(
        () => game.move(step.move),
        `${puzzle.id}: learner move`,
      );
      if (step.reply)
        assert.doesNotThrow(() => game.move(step.reply), `${puzzle.id}: reply`);
    }
  }
  let stats = blankStats();
  stats = recordAttempt(stats, {
    theme: "tactics",
    id: "fork-check",
    solved: true,
    hints: 1,
    mistakes: 0,
  });
  stats = recordAttempt(stats, {
    theme: "opening",
    id: "open-e4",
    solved: false,
    mistakes: 2,
  });
  assert.equal(stats.solved, 1);
  assert.equal(stats.completed[0], "fork-check");
  assert.equal(coachReport(stats).weakest, "opening");
  assert.equal(pickPuzzle("tactics", ["fork-check"]).id, "back-rank");
});
test("training schedules review, daily progress, and rating updates", () => {
  let stats = blankStats();
  stats = markForReview(stats, "fork-check");
  assert.ok(dueReviewIds(stats).includes("fork-check"));
  const before = stats.rating;
  stats = recordAttempt(stats, {
    theme: "tactics",
    id: "fork-check",
    solved: true,
    puzzleRating: 1400,
  });
  assert.equal(dailyProgress(stats), 1);
  assert.ok(stats.rating > before);
  assert.ok(!stats.review.includes("fork-check"));
});
test("adaptive arena positions are legal and playable", async () => {
  const { Chess } = await import("chess.js");
  assert.deepEqual(Object.keys(GUIDED_ARENA_POSITIONS), [
    "tactics",
    "opening",
    "endgame",
  ]);
  for (const [theme, position] of Object.entries(GUIDED_ARENA_POSITIONS)) {
    const game = new Chess(position.fen);
    assert.ok(game.moves().length > 0, `${theme} has legal moves`);
    assert.ok(!game.isGameOver(), `${theme} is not already complete`);
  }
});
test("guided coach alignment tracks recommendations without forcing moves", () => {
  let alignment = recordGuidedChoice({}, "e2e4", "e2e4");
  assert.deepEqual(alignment, { recommendations: 1, followed: 1 });
  alignment = recordGuidedChoice(alignment, "g1f3", "d2d4");
  assert.deepEqual(alignment, { recommendations: 2, followed: 1 });
  assert.deepEqual(recordGuidedChoice(alignment, "b1c3", null), alignment);
});
test("screenshot position FEN loads with Black to move", async () => {
  const { Chess } = await import("chess.js");
  const game = new Chess("7R/R2p2K1/P7/8/p2p4/1pkb3P/5QB1/8 b - - 0 1");
  assert.equal(game.turn(), "b");
  assert.equal(game.get("c3").type, "k");
  assert.equal(game.get("h8").type, "r");
  assert.ok(game.moves().length > 0);
});
test("check and checkmate positions are detected", async () => {
  const { Chess } = await import("chess.js");
  const check = new Chess("7k/6Q1/7K/8/8/8/8/8 b - - 0 1");
  assert.ok(check.isCheck());
  assert.ok(check.isCheckmate());
  const liveCheck = new Chess("7k/6Q1/8/6K1/8/8/8/8 b - - 0 1");
  assert.ok(liveCheck.isCheck());
  assert.ok(!liveCheck.isCheckmate());
});
test("every app control reference resolves to one interface element", async () => {
  const [html, app, serviceWorker] = await Promise.all([
    readFile(new URL("./public/index.html", import.meta.url), "utf8"),
    readFile(new URL("./public/app.js", import.meta.url), "utf8"),
    readFile(new URL("./public/sw.js", import.meta.url), "utf8"),
  ]);
  const ids = [...html.matchAll(/\bid="([^"]+)"/g)].map((match) => match[1]);
  const references = [
    ...new Set([...app.matchAll(/\$\("([^"]+)"\)/g)].map((match) => match[1])),
  ];
  assert.deepEqual(
    references.filter((id) => !ids.includes(id)),
    [],
    "app.js references a missing interface element",
  );
  assert.deepEqual(
    ids.filter((id, index) => ids.indexOf(id) !== index),
    [],
    "index.html contains duplicate IDs",
  );
  const appScript = html.match(/src="(\/app\.js\?v=\d+)"/)?.[1];
  assert.ok(appScript, "index.html must reference a versioned app script");
  assert.ok(
    serviceWorker.includes(`"${appScript}"`),
    "service worker must cache the current app script",
  );
  const styleSheets = [
    ...html.matchAll(/href="(\/[^\"]+\.css\?v=\d+)"/g),
  ].map((match) => match[1]);
  for (const styleSheet of styleSheets)
    assert.ok(
      serviceWorker.includes(`"${styleSheet}"`),
      `service worker must cache ${styleSheet}`,
    );
  for (const asset of ["/engine.js", "/vendor/chess.js", "/config.json"])
    assert.ok(
      serviceWorker.includes(`"${asset}"`),
      `service worker must cache ${asset}`,
    );
  assert.ok(
    !app.includes('$("mode").value = "training"'),
    "training must not select the hidden New Game mode option",
  );
  assert.match(
    html,
    /id="startGuidedGame"/,
    "the Training Arena must offer adaptive guided sparring",
  );
  assert.match(
    app,
    /function startGuidedGame\(\)/,
    "guided sparring must initialize a playable live game",
  );
  assert.match(
    app,
    /training\?\.kind !== "guidedGame"/,
    "guided sparring must not be constrained to a fixed drill line",
  );
  assert.match(
    app,
    /kind: "guidedGame"[\s\S]{0,700}recommendations: 0[\s\S]{0,80}followed: 0/,
    "guided sparring must initialise coach-alignment tracking",
  );
  assert.match(
    app,
    /if \(typeof value === "string"\) localStorage\.setItem\(key, value\);\s*else localStorage\.removeItem\(key\);/,
    "restoring an incomplete backup must clear stale training data",
  );
});
