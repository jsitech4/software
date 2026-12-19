export const TRAINING_KEY = "grandmaster-arena-training-v1";
export const DAILY_TARGET = 10;
export const GUIDED_ARENA_POSITIONS = {
  tactics: {
    fen: "r1bq1rk1/pp1nbppp/2p1pn2/3p4/2PP4/2N1PN2/PP2BPPP/R1BQ1RK1 w - - 4 7",
    side: "w",
    title: "Adaptive tactical sparring",
    objective:
      "Build candidate moves, look for forcing ideas, and test them against a strong practical defence.",
    coaching: "Checks, captures, threats — then verify every reply.",
  },
  opening: {
    fen: "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
    title: "Adaptive opening sparring",
    objective:
      "Develop a sound opening plan, then adapt when the opponent chooses a different defence.",
    coaching: "Centre, development, king safety, then a clear plan.",
  },
  endgame: {
    fen: "8/5pk1/1p2p1p1/1P1rP3/2R5/5P2/5KPP/8 w - - 0 34",
    side: "w",
    title: "Adaptive endgame sparring",
    objective:
      "Calculate active king play, rook activity, and pawn structure against precise resistance.",
    coaching: "Activate king and rook; create or stop passed pawns.",
  },
};
export function recordGuidedChoice(alignment = {}, move, recommendation) {
  const recommendations = Number(alignment.recommendations) || 0;
  const followed = Number(alignment.followed) || 0;
  if (!recommendation) return { recommendations, followed };
  return {
    recommendations: recommendations + 1,
    followed: followed + Number(move === recommendation),
  };
}
const REVIEW_GAPS = [1, 3, 7, 14, 30];

const BASE_PUZZLES = [
  {
    id: "fork-check",
    theme: "tactics",
    side: "w",
    title: "Knight fork with tempo",
    level: "Foundation",
    fen: "4k3/8/4q3/3N4/8/8/8/K7 w - - 0 1",
    objective: "Use a checking move to fork the king and queen.",
    hint: "A knight check can also attack e6.",
    success:
      "Excellent. Nc7+ attacks both the king on e8 and the queen on e6. Win the queen next.",
    line: [{ move: "d5c7" }],
  },
  {
    id: "back-rank",
    theme: "tactics",
    side: "w",
    title: "The boxed-in king",
    level: "Foundation",
    fen: "6k1/5ppp/8/8/Q7/8/8/4K3 w - - 0 1",
    objective: "Find the one-move back-rank checkmate.",
    hint: "The queen can enter on e8 along the long diagonal.",
    success:
      "Checkmate. Before calculating, always notice whether the enemy king has an escape square.",
    line: [{ move: "a4e8" }],
  },
  {
    id: "diagonal-mate",
    theme: "tactics",
    side: "w",
    title: "The long diagonal",
    level: "Foundation",
    fen: "6k1/5ppp/8/8/6Q1/8/8/6K1 w - - 0 1",
    objective: "Use the queen’s diagonal to close the king’s escape net.",
    hint: "Trace the diagonal from g4 toward c8.",
    success:
      "Well spotted. Qc8# checks along the eighth rank while the king’s own pawns seal every exit.",
    line: [{ move: "g4c8" }],
  },
  {
    id: "open-e4",
    theme: "opening",
    side: "w",
    title: "Develop with purpose",
    level: "Foundation",
    fen: "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
    objective:
      "Claim the centre, develop a knight, then pressure the pinned knight.",
    hint: "Start with the central pawn that frees your queen and bishop.",
    success:
      "Good opening habits: centre, development, then purposeful pressure. Do not chase memorisation before these rules.",
    line: [
      { move: "e2e4", reply: "e7e5" },
      { move: "g1f3", reply: "b8c6" },
      { move: "f1b5" },
    ],
  },
  {
    id: "open-d4",
    theme: "opening",
    side: "w",
    title: "Build the centre",
    level: "Foundation",
    fen: "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
    objective:
      "Set up the classical pawn centre without moving the same piece twice.",
    hint: "The d-pawn claims central space and opens your c1 bishop.",
    success:
      "Strong. You have built a broad centre while developing naturally. Next, develop the c1 bishop and castle.",
    line: [
      { move: "d2d4", reply: "d7d5" },
      { move: "g1f3", reply: "g8f6" },
      { move: "c2c4" },
    ],
  },
  {
    id: "open-caro",
    theme: "opening",
    side: "w",
    title: "Meet the Caro-Kann",
    level: "Foundation",
    fen: "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
    objective: "Build central space and support it with development.",
    hint: "After e4 and ...c6, stake out d4 before developing the queenside knight.",
    success:
      "Excellent. You have claimed the centre and developed behind it without wasting a tempo.",
    line: [
      { move: "e2e4", reply: "c7c6" },
      { move: "d2d4", reply: "d7d5" },
      { move: "b1c3" },
    ],
  },
  {
    id: "queen-promotion",
    theme: "endgame",
    side: "w",
    title: "Promote with checkmate",
    level: "Foundation",
    fen: "7k/6P1/5K2/8/8/8/8/8 w - - 0 1",
    objective: "Convert the advanced pawn immediately.",
    hint: "Promotion is strongest when it comes with check.",
    success:
      "Precisely played. The new queen covers the escape net, while your king protects g7.",
    line: [{ move: "g7g8q" }],
  },
  {
    id: "king-activity",
    theme: "endgame",
    side: "w",
    title: "Activate the king",
    level: "Foundation",
    fen: "8/8/5k2/8/3K4/8/8/8 w - - 0 1",
    objective:
      "Bring your king closer without stepping into the enemy king’s zone.",
    hint: "Move one square toward the enemy king, but never adjacent to it.",
    success:
      "Correct. In endgames, an active king is a fighting piece. Keep it close to the action.",
    line: [{ move: "d4e4" }],
  },
  {
    id: "rook-mate",
    theme: "endgame",
    side: "w",
    title: "Rook to the edge",
    level: "Foundation",
    fen: "7k/8/5K2/8/8/8/8/R7 w - - 0 1",
    objective: "Use the rook and king together to finish the game.",
    hint: "Put the rook on the same rank as the enemy king.",
    success:
      "Checkmate. Your king removes g7 and the rook controls the entire eighth rank.",
    line: [{ move: "a1a8" }],
  },
];

const OPENING_CURRICULUM = [
  [
    "master-capablanca",
    "Master game · Capablanca's technique",
    "d2d4 d7d5 c2c4 e7e6 b1c3 g8f6 c1g5 f8e7 e2e3",
  ],
  [
    "master-kasparov",
    "Master game · Kasparov's attack",
    "e2e4 d7d6 d2d4 g8f6 b1c3 g7g6 c1e3 f8g7 d1d2 c7c6 f2f3 b7b5",
  ],
  [
    "master-morphy",
    "Master game · Morphy’s Opera",
    "e2e4 e7e5 g1f3 d7d6 d2d4 c8g4 d4e5 g4f3 d1f3",
  ],
  ["italian", "Italian Game", "e2e4 e7e5 g1f3 b8c6 f1c4"],
  ["ruy-lopez", "Ruy Lopez", "e2e4 e7e5 g1f3 b8c6 f1b5"],
  ["scotch", "Scotch Game", "e2e4 e7e5 g1f3 b8c6 d2d4"],
  ["four-knights", "Four Knights", "e2e4 e7e5 g1f3 b8c6 b1c3 g8f6"],
  ["petrov", "Petrov Defence", "e2e4 e7e5 g1f3 g8f6 f3e5"],
  ["philidor", "Philidor Defence", "e2e4 e7e5 g1f3 d7d6 d2d4"],
  ["giuoco-piano", "Giuoco Piano", "e2e4 e7e5 g1f3 b8c6 f1c4 f8c5"],
  ["bishop-opening", "Bishop’s Opening", "e2e4 e7e5 f1c4 g8f6 d2d3"],
  ["open-sicilian", "Open Sicilian", "e2e4 c7c5 g1f3 d7d6 d2d4"],
  ["alapin", "Alapin Sicilian", "e2e4 c7c5 c2c3 d7d5 e4e5"],
  ["closed-sicilian", "Closed Sicilian", "e2e4 c7c5 b1c3 b8c6 g2g3"],
  ["sicilian-classical", "Sicilian Classical", "e2e4 c7c5 g1f3 e7e6 d2d4"],
  ["caro-classical", "Caro-Kann Classical", "e2e4 c7c6 d2d4 d7d5 b1c3"],
  ["caro-advance", "Caro-Kann Advance", "e2e4 c7c6 d2d4 d7d5 e4e5"],
  ["french-classical", "French Classical", "e2e4 e7e6 d2d4 d7d5 b1c3"],
  ["french-tarrasch", "French Tarrasch", "e2e4 e7e6 d2d4 d7d5 g1f3"],
  ["scandinavian", "Scandinavian Defence", "e2e4 d7d5 e4d5 d8d5 b1c3"],
  ["pirc", "Pirc Defence", "e2e4 d7d6 d2d4 g8f6 b1c3"],
  ["modern", "Modern Defence", "e2e4 g7g6 d2d4 f8g7 b1c3"],
  ["owen", "Owen’s Defence", "e2e4 b7b6 d2d4 c8b7"],
  ["qgd", "Queen’s Gambit Declined", "d2d4 d7d5 c2c4 e7e6 b1c3"],
  ["slav", "Slav Defence", "d2d4 d7d5 c2c4 c7c6 b1c3"],
  ["qga", "Queen’s Gambit Accepted", "d2d4 d7d5 c2c4 d5c4 g1f3"],
  ["kings-indian", "King’s Indian Defence", "d2d4 g8f6 c2c4 g7g6 b1c3"],
  ["nimzo-indian", "Nimzo-Indian Defence", "d2d4 g8f6 c2c4 e7e6 b1c3"],
  ["benoni", "Benoni Structure", "d2d4 g8f6 c2c4 c7c5 d4d5"],
  ["dutch", "Dutch Defence", "d2d4 f7f5 e2e4 f5e4"],
  ["grunfeld", "Grünfeld Defence", "d2d4 g8f6 c2c4 g7g6 b1c3"],
  ["english", "English Opening", "c2c4 e7e5 b1c3 g8f6"],
  ["english-symmetrical", "Symmetrical English", "c2c4 c7c5 b1c3 b8c6"],
  ["reti", "Réti Opening", "g1f3 d7d5 c2c4"],
  ["reti-kings", "Réti Fianchetto", "g1f3 g8f6 c2c4 g7g6"],
  ["london", "London System", "d2d4 d7d5 c1f4"],
  ["vienna", "Vienna Game", "e2e4 e7e5 b1c3 g8f6 f2f4"],
  ["kings-gambit", "King’s Gambit", "e2e4 e7e5 f2f4 e5f4 g1f3"],
  ["smith-morra", "Smith-Morra Gambit", "e2e4 c7c5 d2d4 c5d4 d1d4"],
  ["center-game", "Center Game", "e2e4 e7e5 d2d4 e5d4 d1d4"],
  ["veresov", "Veresov Opening", "d2d4 g8f6 b1c3"],
  ["austrian", "Austrian Attack", "e2e4 d7d6 d2d4 g8f6 b1c3"],
  ["st-george", "St. George Defence", "e2e4 a7a6 d2d4 b7b5"],
  ["qgd-development", "Queen’s Gambit Development", "d2d4 d7d5 c2c4 c8f5"],
  ["qgd-orthodox", "Queen’s Gambit Orthodox", "d2d4 d7d5 c2c4 e7e6 b1c3 g8f6"],
  ["ponziani", "Ponziani Opening", "e2e4 e7e5 g1f3 b8c6 c2c3"],
  ["rossolimo", "Rossolimo Sicilian", "e2e4 c7c5 g1f3 b8c6 f1b5"],
  ["english-four-knights", "English Four Knights", "c2c4 g8f6 b1c3 e7e5"],
];

function openingLine(moves) {
  const sequence = moves.split(" ");
  return sequence.reduce((line, move, index) => {
    if (index % 2 === 0) line.push({ move });
    else line.at(-1).reply = move;
    return line;
  }, []);
}
const OPENING_PUZZLES = OPENING_CURRICULUM.map(([id, title, moves]) => ({
  id: `opening-${id}`,
  theme: "opening",
  side: "w",
  title,
  level: "Foundation",
  fen: "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
  objective:
    "Play the principled developing sequence and notice how each move supports the centre or king safety.",
  hint: "Ask which developing move improves your control of the centre without moving the same piece twice.",
  success:
    "Well played. Recognising healthy development patterns is the foundation of opening understanding.",
  line: openingLine(moves),
}));

const FILES = "abcdefgh";
function transformSquare(square, variant) {
  const file = FILES.indexOf(square[0]),
    rank = Number(square[1]);
  const mirror = variant === "mirror" || variant === "rotate";
  const flip = variant === "flip" || variant === "rotate";
  return `${FILES[mirror ? 7 - file : file]}${flip ? 9 - rank : rank}`;
}
function transformFen(fen, variant) {
  const [board, turn] = fen.split(" ");
  const mirror = variant === "mirror" || variant === "rotate";
  const flip = variant === "flip" || variant === "rotate";
  const swap = flip;
  let ranks = board.split("/");
  if (mirror) ranks = ranks.map((rank) => [...rank].reverse().join(""));
  if (flip) ranks = ranks.reverse();
  if (swap)
    ranks = ranks.map((rank) =>
      [...rank]
        .map((piece) =>
          /[a-z]/.test(piece)
            ? piece.toUpperCase()
            : /[A-Z]/.test(piece)
              ? piece.toLowerCase()
              : piece,
        )
        .join(""),
    );
  return `${ranks.join("/")} ${swap ? (turn === "w" ? "b" : "w") : turn} - - 0 1`;
}
function transformPuzzle(puzzle, variant) {
  const swap = variant === "flip" || variant === "rotate";
  const mapMove = (move) =>
    `${transformSquare(move.slice(0, 2), variant)}${transformSquare(move.slice(2, 4), variant)}${move.slice(4)}`;
  return {
    ...puzzle,
    id: `${puzzle.id}-${variant}`,
    title: `${variant === "mirror" ? "Mirror" : variant === "flip" ? "Opposite side" : "Rotated board"} · ${puzzle.title}`,
    side: swap ? (puzzle.side === "w" ? "b" : "w") : puzzle.side,
    fen: transformFen(puzzle.fen, variant),
    objective: `${puzzle.objective} Play the same idea from a fresh board perspective.`,
    line: puzzle.line.map((step) => ({
      move: mapMove(step.move),
      ...(step.reply ? { reply: mapMove(step.reply) } : {}),
    })),
  };
}
const CURRICULUM = [...BASE_PUZZLES, ...OPENING_PUZZLES];
export const PUZZLES = [
  ...CURRICULUM,
  ...CURRICULUM.map((puzzle) => transformPuzzle(puzzle, "mirror")),
  ...CURRICULUM.map((puzzle) => transformPuzzle(puzzle, "flip")),
  ...CURRICULUM.map((puzzle) => transformPuzzle(puzzle, "rotate")),
];

export function blankStats() {
  return {
    attempts: 0,
    solved: 0,
    hints: 0,
    mistakes: 0,
    streak: 0,
    rating: 1200,
    daily: { date: "", solved: 0 },
    programStart: "",
    history: [],
    completed: [],
    review: [],
    schedule: [],
    themes: { tactics: {}, opening: {}, endgame: {} },
  };
}
export function normaliseStats(value) {
  const base = blankStats();
  if (!value || typeof value !== "object") return base;
  for (const key of [
    "attempts",
    "solved",
    "hints",
    "mistakes",
    "streak",
    "rating",
  ])
    if (Number.isFinite(value[key])) base[key] = Math.max(0, value[key]);
  if (Array.isArray(value.completed))
    base.completed = value.completed.filter((id) => typeof id === "string");
  if (Array.isArray(value.review))
    base.review = value.review.filter((id) => typeof id === "string");
  if (value.daily && typeof value.daily === "object") {
    base.daily.date =
      typeof value.daily.date === "string" ? value.daily.date : "";
    base.daily.solved = Number.isFinite(value.daily.solved)
      ? Math.max(0, value.daily.solved)
      : 0;
  }
  if (Array.isArray(value.schedule))
    base.schedule = value.schedule
      .filter(
        (item) =>
          item && typeof item.id === "string" && typeof item.due === "string",
      )
      .map((item) => ({
        id: item.id,
        due: item.due,
        stage: Math.max(0, Number(item.stage) || 0),
      }));
  if (typeof value.programStart === "string")
    base.programStart = value.programStart;
  if (Array.isArray(value.history))
    base.history = value.history
      .filter(
        (item) =>
          item && typeof item.date === "string" && Number.isFinite(item.rating),
      )
      .slice(-60)
      .map((item) => ({
        date: item.date,
        rating: item.rating,
        theme: item.theme,
        solved: !!item.solved,
      }));
  for (const theme of Object.keys(base.themes))
    if (value.themes?.[theme] && typeof value.themes[theme] === "object")
      for (const key of ["attempts", "solved", "hints", "mistakes"])
        if (Number.isFinite(value.themes[theme][key]))
          base.themes[theme][key] = Math.max(0, value.themes[theme][key]);
  return base;
}
export function recordAttempt(
  stats,
  { theme, id, solved, hints = 0, mistakes = 0, puzzleRating = 1200 },
) {
  const next = normaliseStats(stats),
    area = next.themes[theme] || (next.themes[theme] = {});
  next.attempts++;
  area.attempts = (area.attempts || 0) + 1;
  next.hints += hints;
  area.hints = (area.hints || 0) + hints;
  next.mistakes += mistakes;
  area.mistakes = (area.mistakes || 0) + mistakes;
  if (solved) {
    next.solved++;
    area.solved = (area.solved || 0) + 1;
    next.streak++;
    if (id && !next.completed.includes(id)) next.completed.push(id);
    if (id) next.review = next.review.filter((item) => item !== id);
    const today = new Date().toISOString().slice(0, 10);
    if (next.daily.date !== today) next.daily = { date: today, solved: 0 };
    next.daily.solved++;
    if (id) {
      const previous = next.schedule.find((item) => item.id === id);
      const stage = Math.min(
        (previous?.stage || 0) + 1,
        REVIEW_GAPS.length - 1,
      );
      const due = new Date(Date.now() + REVIEW_GAPS[stage] * 86400000)
        .toISOString()
        .slice(0, 10);
      next.schedule = next.schedule.filter((item) => item.id !== id);
      next.schedule.push({ id, due, stage });
    }
  } else next.streak = 0;
  const expected = 1 / (1 + 10 ** ((puzzleRating - next.rating) / 400));
  next.rating = Math.max(
    400,
    Math.round(next.rating + 24 * ((solved ? 1 : 0) - expected)),
  );
  const date = new Date().toISOString().slice(0, 10);
  if (!next.programStart) next.programStart = date;
  next.history.push({ date, rating: next.rating, theme, solved: !!solved });
  next.history = next.history.slice(-60);
  return next;
}
export function markForReview(stats, id) {
  const next = normaliseStats(stats);
  if (id && !next.review.includes(id)) next.review.push(id);
  if (id && !next.schedule.some((item) => item.id === id))
    next.schedule.push({
      id,
      due: new Date().toISOString().slice(0, 10),
      stage: 0,
    });
  return next;
}
export function dueReviewIds(
  stats,
  date = new Date().toISOString().slice(0, 10),
) {
  const data = normaliseStats(stats);
  return [
    ...new Set([
      ...data.review,
      ...data.schedule
        .filter((item) => item.due <= date)
        .map((item) => item.id),
    ]),
  ];
}
export function dailyProgress(
  stats,
  date = new Date().toISOString().slice(0, 10),
) {
  const data = normaliseStats(stats);
  return data.daily.date === date ? data.daily.solved : 0;
}
export function weeklyPlan(stats, now = new Date()) {
  const data = normaliseStats(stats);
  const start = data.programStart
    ? new Date(`${data.programStart}T00:00:00`)
    : now;
  const week = Math.max(
    1,
    Math.min(12, Math.floor((now - start) / 604800000) + 1),
  );
  const plans = [
    "Build calculation habits: checks, captures, threats, and clean one-move tactics.",
    "Train forks, pins, skewers, and basic mating nets without rushing.",
    "Practise candidate-move discipline and review every missed tactic.",
    "Develop a White repertoire around central control and rapid development.",
    "Build a Black response to 1.e4 and learn the plans behind the moves.",
    "Build a Black response to 1.d4 and identify common pawn structures.",
    "Study king-and-pawn endings: opposition, key squares, and passed pawns.",
    "Study rook-endgame essentials: activity, Lucena ideas, and Philidor defence.",
    "Convert advantages: improve pieces, simplify correctly, and avoid counterplay.",
    "Use your own-game mistakes to train calculation and decision-making.",
    "Play longer sparring games, review deeply, and repair recurring weaknesses.",
    "Consolidate: repeat due reviews, test every track, and set the next rating target.",
  ];
  return { week, plan: plans[week - 1] };
}
export function themeScore(area = {}) {
  return !area.attempts
    ? 0
    : Math.round(
        100 * ((area.solved || 0) / area.attempts) -
          8 * (area.hints || 0) -
          5 * (area.mistakes || 0),
      );
}
export function coachReport(stats) {
  const data = normaliseStats(stats),
    themes = ["tactics", "opening", "endgame"],
    labels = {
      tactics: "tactical vision",
      opening: "opening discipline",
      endgame: "endgame technique",
    },
    plans = {
      tactics:
        "Before every move, scan forcing checks, captures, and threats in that order.",
      opening:
        "Prioritise central space, development, and king safety before memorising variations.",
      endgame:
        "Activate the king, improve the worst-placed piece, and calculate pawn races precisely.",
    },
    weakest = [...themes].sort(
      (a, b) => themeScore(data.themes[a]) - themeScore(data.themes[b]),
    )[0];
  if (!data.attempts)
    return {
      weakest,
      headline: "Start with a baseline drill",
      body: "Complete one drill in each area. The coach will then identify the skill that needs the most work.",
    };
  const solvedRate = Math.round((100 * data.solved) / data.attempts);
  return {
    weakest,
    headline: `${solvedRate}% drill conversion`,
    body: `Your current priority is ${labels[weakest]}. ${plans[weakest]} Repeat a drill without a hint, then compare your candidate move with analysis.`,
  };
}
export function pickPuzzle(
  theme,
  completed = [],
  review = [],
  format = "guided",
  skipId = null,
) {
  const pool = PUZZLES.filter((p) => p.theme === theme);
  const candidates = pool.filter((puzzle) => puzzle.id !== skipId);
  const available = candidates.length ? candidates : pool;
  if (format === "review") {
    const revisit = available.find((puzzle) => review.includes(puzzle.id));
    if (revisit) return revisit;
  }
  return available.find((p) => !completed.includes(p.id)) || available[0];
}
