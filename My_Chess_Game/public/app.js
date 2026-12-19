import { Chess } from "/vendor/chess.js";
import { Engine, chooseMove } from "./engine.js";
import {
  TRAINING_KEY,
  PUZZLES,
  GUIDED_ARENA_POSITIONS,
  recordGuidedChoice,
  blankStats,
  normaliseStats,
  recordAttempt,
  coachReport,
  pickPuzzle,
  markForReview,
  dueReviewIds,
  dailyProgress,
  DAILY_TARGET,
  themeScore,
  weeklyPlan,
} from "./training.js?v=7";
const $ = (id) => document.getElementById(id);
const PIECES = { p: "♟", n: "♞", b: "♝", r: "♜", q: "♛", k: "♚" };
const COLORS = { w: "White", b: "Black" };
const SKILLS = { beginner: 0, club: 5, expert: 12, master: 18, max: 20 };
const TRAINING_THEMES = ["tactics", "opening", "endgame"];
const TRAINING_LABELS = {
  tactics: "Tactical vision",
  opening: "Opening discipline",
  endgame: "Endgame technique",
};
const SETUP = [
  "mode",
  "trainingTheme",
  "side",
  "style",
  "strength",
  "grandmasterFocus",
  "think",
  "build",
  "time",
  "guides",
  "sound",
  "contrast",
  "pieceSize",
  "motion",
  "boardTheme",
  "pieceSet",
];
const KEY = "grandmaster-arena-v1";
const SETTINGS_KEY = "grandmaster-arena-settings-v1";
const LIBRARY_KEY = "grandmaster-arena-library-v1";
const REMOTE_PUZZLES_KEY = "grandmaster-arena-fresh-puzzles-v1";
const REMOTE_PUZZLE_URL = "https://lichess.org/api/puzzle/next";
const PERSONAL_PUZZLES_KEY = "grandmaster-arena-personal-puzzles-v1";
const IMPROVEMENT_PLAN_KEY = "grandmaster-arena-improvement-plan-v1";
let game = new Chess(),
  selected = null,
  targets = [],
  orientation = "w",
  player = "w",
  settings = {},
  config = null,
  busy = false,
  generation = 0,
  hintMove = null,
  clock = { w: 0, b: 0, inc: 0, enabled: false, paused: false, last: 0 },
  snapshots = [],
  ended = null,
  startFen = game.fen(),
  training = null,
  trainer = loadTrainer(),
  reviewPly = null,
  audioContext = null,
  moveReviews = [],
  resultShownFor = null,
  completedGameKey = null,
  grandmasterReportKey = null,
  clockToneSecond = null,
  trainingFormat = "guided",
  lastTrainingSecond = null,
  loadingFreshPuzzle = false;
function setEngineStatus(message = "") {
  const status = $("engineStatus");
  const visible = /error|unavailable|config/i.test(message);
  status.hidden = !visible;
  status.textContent = visible ? message : "";
}
const engine = new Engine(setEngineStatus);
const configPromise = fetch("/config.json")
  .then((r) => {
    if (!r.ok) throw Error("Config unavailable");
    return r.json();
  })
  .then((c) => {
    config = c;
    if (!c.full) $("build").querySelector("[value=full]").disabled = true;
    if (c.full && $("mode").value === "grandmaster")
      $("build").value = "full";
    return c;
  });
configPromise.catch((e) => {
  setEngineStatus(e.message);
});
function loadTrainer() {
  try {
    return normaliseStats(JSON.parse(localStorage.getItem(TRAINING_KEY)));
  } catch {
    return blankStats();
  }
}
function saveTrainer() {
  try {
    localStorage.setItem(TRAINING_KEY, JSON.stringify(trainer));
  } catch {}
}
async function saveTextFile(name, type, contents) {
  const blob = new Blob([contents], { type });
  const native = window.Capacitor?.isNativePlatform?.() === true;
  const file = typeof File === "undefined" ? null : new File([blob], name, { type });
  if (native && file && navigator.canShare?.({ files: [file] })) {
    try {
      await navigator.share({ title: "Grandmasters Arena", files: [file] });
      return "shared";
    } catch (error) {
      if (error?.name === "AbortError") return "cancelled";
    }
  }
  const link = document.createElement("a");
  const url = URL.createObjectURL(blob);
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  return "downloaded";
}
async function backupTraining() {
  const data = {
    version: 1,
    exportedAt: new Date().toISOString(),
    settings: localStorage.getItem(SETTINGS_KEY),
    trainer: localStorage.getItem(TRAINING_KEY),
    personalPuzzles: localStorage.getItem(PERSONAL_PUZZLES_KEY),
    improvementPlan: localStorage.getItem(IMPROVEMENT_PLAN_KEY),
    freshPuzzles: localStorage.getItem(REMOTE_PUZZLES_KEY),
    games: localStorage.getItem(LIBRARY_KEY),
  };
  const result = await saveTextFile(
    "grandmasters-arena-training-backup.json",
    "application/json",
    JSON.stringify(data),
  );
  if (result !== "cancelled")
    $("coachMessage").textContent =
      result === "shared" ? "Backup ready to share or save." : "Backup downloaded.";
}
async function restoreTrainingBackup(file) {
  if (!file) return;
  const request = generation;
  try {
    const backup = JSON.parse(await file.text());
    if (request !== generation) return;
    if (!backup || backup.version !== 1)
      throw Error("This is not a Grandmasters Arena backup.");
    for (const [key, value] of [
      [SETTINGS_KEY, backup.settings],
      [TRAINING_KEY, backup.trainer],
      [PERSONAL_PUZZLES_KEY, backup.personalPuzzles],
      [IMPROVEMENT_PLAN_KEY, backup.improvementPlan],
      [REMOTE_PUZZLES_KEY, backup.freshPuzzles],
      [LIBRARY_KEY, backup.games],
    ])
      if (typeof value === "string") localStorage.setItem(key, value);
      else localStorage.removeItem(key);
    restoreSettings();
    trainer = loadTrainer();
    applyBoardTheme();
    applyPieceSet();
    applyAccessibility();
    renderLibrary();
    updateCoach();
    $("coachMessage").textContent = "Training backup restored locally.";
  } catch (error) {
    if (request === generation)
      $("coachMessage").textContent =
        error.message || "Could not restore that backup.";
  }
}
function remotePuzzleCache() {
  try {
    const entries = JSON.parse(localStorage.getItem(REMOTE_PUZZLES_KEY));
    return Array.isArray(entries) ? entries : [];
  } catch {
    return [];
  }
}
function cacheRemotePuzzle(puzzle) {
  try {
    const entries = remotePuzzleCache().filter(
      (entry) => entry.id !== puzzle.id,
    );
    entries.unshift(puzzle);
    localStorage.setItem(
      REMOTE_PUZZLES_KEY,
      JSON.stringify(entries.slice(0, 500)),
    );
  } catch {}
}
function personalPuzzles() {
  try {
    const entries = JSON.parse(localStorage.getItem(PERSONAL_PUZZLES_KEY));
    return Array.isArray(entries) ? entries : [];
  } catch {
    return [];
  }
}
function savePersonalPuzzle(puzzle) {
  try {
    const entries = personalPuzzles().filter((entry) => entry.id !== puzzle.id);
    entries.unshift(puzzle);
    localStorage.setItem(
      PERSONAL_PUZZLES_KEY,
      JSON.stringify(entries.slice(0, 100)),
    );
  } catch {}
}
function improvementPlans() {
  try {
    const plans = JSON.parse(localStorage.getItem(IMPROVEMENT_PLAN_KEY));
    return Array.isArray(plans) ? plans : [];
  } catch {
    return [];
  }
}
function saveImprovementPlans(plans) {
  try {
    localStorage.setItem(IMPROVEMENT_PLAN_KEY, JSON.stringify(plans.slice(0, 20)));
  } catch {}
}
function pendingImprovementPlan() {
  return improvementPlans().find((plan) => plan.status !== "completed");
}
function arenaRank(rating) {
  const levels = [
    [400, "Apprentice", 1000],
    [1000, "Club player", 1300],
    [1300, "Tournament player", 1600],
    [1600, "Expert", 1900],
    [1900, "Candidate Master", 2200],
    [2200, "Master", 2500],
    [2500, "Grandmaster", null],
  ];
  return [...levels].reverse().find(([minimum]) => rating >= minimum);
}
function improvementTheme(reviews) {
  const critical = [...reviews].sort((a, b) => b.loss - a.loss)[0];
  if (!critical) return "tactics";
  if (grandmasterPhase(critical.ply) === "Endgame") return "endgame";
  if (/[x+#]/.test(critical.san || "")) return "tactics";
  return "opening";
}
function scheduleImprovementPlan() {
  if (settings.mode !== "grandmaster" || !resultInfo()) return null;
  const reviewed = moveReviews.filter((review) => review.color === player);
  if (!reviewed.length) return null;
  const key = gameKey();
  const existing = improvementPlans();
  const prior = existing.find((plan) => plan.gameKey === key);
  if (prior) return prior;
  const critical = [...reviewed].sort((a, b) => b.loss - a.loss)[0];
  const theme = improvementTheme(reviewed);
  const plan = {
    id: `challenge-${key}`,
    gameKey: key,
    theme,
    puzzleId: critical?.before && critical?.best ? `personal-${critical.before}-${critical.best}` : null,
    label: `${TRAINING_LABELS[theme]} repair plan`,
    status: "pending",
    createdAt: new Date().toISOString(),
  };
  saveImprovementPlans([plan, ...existing.filter((item) => item.status !== "completed")]);
  return plan;
}
function completeImprovementPlan(id) {
  if (!id) return;
  saveImprovementPlans(
    improvementPlans().map((plan) =>
      plan.id === id
        ? { ...plan, status: "completed", completedAt: new Date().toISOString() }
        : plan,
    ),
  );
}
function createPersonalPuzzle(move, best, fen, loss) {
  if (!best || !fen || loss < 100) return;
  const position = new Chess(fen);
  let bestSan = best;
  try {
    bestSan = position.move(best).san;
  } catch {
    return;
  }
  savePersonalPuzzle({
    id: `personal-${fen}-${best}`,
    theme: "tactics",
    side: fen.split(" ")[1],
    title: `Your missed chance after ${move.san}`,
    level: `${Math.round(loss)} cp to recover`,
    fen,
    objective:
      "Find the stronger move your analysis identified in your own game.",
    hint: "Look for the forcing move that changes the evaluation immediately.",
    success: `Correct. ${bestSan} was the engine’s first choice in your game.`,
    line: [{ move: best }],
    source: "Personal mistake",
  });
}
function practicePersonalMistake() {
  const puzzle = personalPuzzles()[0];
  if (!puzzle) return;
  cancel();
  trainingFormat = "review";
  settings = readSettings();
  settings.mode = "training";
  $("trainingTheme").value = puzzle.theme;
  saveSettings();
  loadTrainingPuzzle(puzzle.theme, "review", {}, puzzle);
  training.message =
    "This position came from your own analysed game. Take your time and calculate the better continuation.";
  updateCoach();
}
function startImprovementPlan() {
  const plan = pendingImprovementPlan();
  if (!plan) return;
  const puzzle = personalPuzzles().find((item) => item.id === plan.puzzleId);
  if (puzzle) {
    startSpecificTraining(
      puzzle,
      "Challenge repair plan: solve the critical position from your game without relying on the hint.",
      { improvementPlanId: plan.id },
    );
    return;
  }
  startTraining(plan.theme, "review");
  if (training) {
    training.improvementPlanId = plan.id;
    training.message = `Challenge repair plan: strengthen ${TRAINING_LABELS[plan.theme].toLowerCase()} before your next Grandmaster Challenge.`;
    updateCoach();
  }
}
function startSpecificTraining(puzzle, message = "", session = {}) {
  if (!puzzle) return;
  cancel();
  trainingFormat = "guided";
  settings = readSettings();
  settings.mode = "training";
  $("trainingTheme").value = puzzle.theme;
  applyBoardTheme();
  applyPieceSet();
  saveSettings();
  loadTrainingPuzzle(puzzle.theme, "guided", session, puzzle);
  if (message) training.message = message;
  updateCoach();
}
function startRepertoire(side) {
  const puzzle = PUZZLES.find(
    (item) =>
      item.theme === "opening" &&
      item.side === side &&
      item.id.startsWith("opening-"),
  );
  startSpecificTraining(
    puzzle,
    `Repertoire training as ${COLORS[side]}. Learn the purpose of every developing move, not only the sequence.`,
  );
}
function startMasterLesson(name = "morphy") {
  const puzzle = PUZZLES.find((item) => item.id === `opening-master-${name}`);
  startSpecificTraining(
    puzzle,
    `Master-game model: study the plans behind each move, then carry the idea into your own games.`,
  );
}
function puzzleTheme(themes = []) {
  if (
    themes.some((theme) =>
      /endgame|pawnEndgame|rookEndgame|bishopEndgame|knightEndgame|queenEndgame/.test(
        theme,
      ),
    )
  )
    return "endgame";
  if (themes.includes("opening")) return "opening";
  return "tactics";
}
function lineFromSolution(solution) {
  return solution.reduce((line, move, index) => {
    if (index % 2 === 0) line.push({ move });
    else line.at(-1).reply = move;
    return line;
  }, []);
}
function parseRemotePuzzle(payload) {
  const source = payload?.puzzle;
  if (
    !source?.id ||
    !source?.fen ||
    !Array.isArray(source.solution) ||
    !source.solution.length
  )
    throw Error("The puzzle provider returned an incomplete position.");
  const theme = puzzleTheme(source.themes);
  return {
    id: `fresh-${source.id}`,
    theme,
    side: source.fen.split(" ")[1],
    title: `Fresh ${TRAINING_LABELS[theme]} puzzle`,
    level: `Rated ${source.rating}`,
    rating: source.rating,
    fen: source.fen,
    objective: "Find the strongest continuation before revealing the line.",
    hint: "Start with forcing moves: checks, captures, and direct threats.",
    success:
      "Strong calculation. Review the full line and identify the tactical point that made it work.",
    line: lineFromSolution(source.solution),
    source: "Fresh puzzle",
  };
}
async function startFreshPuzzle() {
  if (loadingFreshPuzzle) return;
  const request = generation;
  loadingFreshPuzzle = true;
  const button = $("loadFreshPuzzle");
  button.disabled = true;
  button.textContent = "Loading fresh puzzle…";
  try {
    const response = await fetch(REMOTE_PUZZLE_URL, {
      headers: { Accept: "application/json" },
    });
    if (!response.ok) throw Error("The fresh-puzzle service is unavailable.");
    const puzzle = parseRemotePuzzle(await response.json());
    if (request !== generation) return;
    cacheRemotePuzzle(puzzle);
    cancel();
    trainingFormat = "guided";
    settings = readSettings();
    settings.mode = "training";
    $("trainingTheme").value = puzzle.theme;
    applyBoardTheme();
    applyPieceSet();
    applyAccessibility();
    saveSettings();
    loadTrainingPuzzle(puzzle.theme, "guided", {}, puzzle);
    training.message =
      "Fresh rated position loaded. Calculate first; use the hint only after choosing a candidate move.";
    updateCoach();
  } catch (error) {
    if (request === generation)
      $("coachMessage").textContent =
        error.message ||
        "Could not load a fresh puzzle. Your offline curriculum is still ready.";
  } finally {
    loadingFreshPuzzle = false;
    button.disabled = false;
    button.textContent = "Fresh rated puzzle";
  }
}
function updateCoach() {
  const report = coachReport(trainer),
    active = settings.mode === "training" && training,
    guidedGame = active && training.kind === "guidedGame",
    solvedRate = trainer.attempts
      ? Math.round((100 * trainer.solved) / trainer.attempts)
      : null,
    currentTheme = active ? training.puzzle.theme : report.weakest,
    format = active ? training.format : trainingFormat,
    dueReviews = dueReviewIds(trainer),
    dailySolved = dailyProgress(trainer),
    improvement = pendingImprovementPlan();
  $("coachScore").textContent = guidedGame
    ? `Move ${Math.floor(game.history().length / 2) + 1}${training.recommendations ? ` · ${training.followed}/${training.recommendations} coach` : ""}`
    : active
    ? `${Math.min(training.index + 1, training.puzzle.line.length)}/${training.puzzle.line.length}`
    : trainer.attempts
      ? report.headline
      : "Ready";
  $("trainingAccuracy").textContent =
    solvedRate === null ? "—" : `${solvedRate}%`;
  $("trainingStreak").textContent = trainer.streak;
  $("trainingSolved").textContent =
    `${trainer.completed.length}/${PUZZLES.length + remotePuzzleCache().length}`;
  $("trainingRating").textContent = trainer.rating;
  $("trainingDaily").textContent = `${dailySolved}/${DAILY_TARGET}`;
  $("trainingReviewCount").textContent = dueReviews.length;
  const [minimum, rank, nextRating] = arenaRank(trainer.rating);
  $("trainingRank").textContent = rank;
  $("trainingRankDetail").textContent = nextRating
    ? `${nextRating - trainer.rating} rating to ${arenaRank(nextRating)[1]}.`
    : "Top arena rank achieved. Defend it with deep review and precise play.";
  $("trainingRankProgress").style.width = `${nextRating ? Math.round(((trainer.rating - minimum) / (nextRating - minimum)) * 100) : 100}%`;
  for (const theme of TRAINING_THEMES) {
    const area = trainer.themes[theme] || {},
      available = PUZZLES.filter((puzzle) => puzzle.theme === theme).length,
      solved = trainer.completed.filter(
        (id) => PUZZLES.find((puzzle) => puzzle.id === id)?.theme === theme,
      ).length,
      track = document.querySelector(`[data-training-track="${theme}"]`),
      trackText = $(`track${theme[0].toUpperCase() + theme.slice(1)}`);
    track.classList.toggle("active", currentTheme === theme);
    track.classList.toggle("recommended", report.weakest === theme);
    trackText.textContent = area.attempts
      ? `${solved}/${available} solved`
      : `${available} drills`;
  }
  for (const button of document.querySelectorAll("[data-training-format]"))
    button.classList.toggle("active", button.dataset.trainingFormat === format);
  const masteryIds = {
    tactics: "masteryTactics",
    opening: "masteryOpening",
    endgame: "masteryEndgame",
  };
  for (const theme of TRAINING_THEMES)
    $(masteryIds[theme]).style.width =
      `${Math.max(0, Math.min(100, themeScore(trainer.themes[theme])))}%`;
  const achievements = [
    ["achievementDaily", dailySolved >= DAILY_TARGET, "Daily goal complete"],
    ["achievementStreak", trainer.streak >= 3, "3-drill streak achieved"],
    [
      "achievementRating",
      trainer.rating >= 1400,
      "1400 training rating reached",
    ],
  ];
  for (const [id, unlocked, label] of achievements) {
    const badge = $(id);
    badge.classList.toggle("unlocked", unlocked);
    if (unlocked) badge.textContent = label;
  }
  const roadmap = weeklyPlan(trainer);
  $("curriculumWeek").textContent = `Week ${roadmap.week} of 12`;
  $("curriculumPlan").textContent = roadmap.plan;
  const trend = $("ratingTrend"),
    history = trainer.history.length
      ? trainer.history.slice(-16)
      : [{ rating: trainer.rating }],
    low = Math.min(...history.map((item) => item.rating)),
    high = Math.max(...history.map((item) => item.rating), low + 1);
  trend.replaceChildren();
  for (const item of history) {
    const bar = document.createElement("span");
    bar.style.height = `${25 + Math.round(((item.rating - low) / (high - low)) * 75)}%`;
    if (item.solved === false) bar.className = "down";
    bar.title = `Training rating: ${item.rating}`;
    trend.append(bar);
  }
  $("dailyPlan").textContent = improvement
    ? `Challenge repair ready: ${improvement.label}. Complete it to close the loop from your last critical moment.`
    : dueReviews.length
    ? `${dueReviews.length} review${dueReviews.length === 1 ? "" : "s"} due. Retrieve the ideas you missed before starting new material.`
    : dailySolved < DAILY_TARGET
      ? `Today’s plan: ${DAILY_TARGET - dailySolved} more solve${DAILY_TARGET - dailySolved === 1 ? "" : "s"} to reach your daily target. Focus on ${TRAINING_LABELS[report.weakest].toLowerCase()}.`
      : trainer.completed.length >= PUZZLES.length
        ? "Curriculum complete. Keep your streak alive with a timed sprint or repeat a track without hints."
        : `Today’s plan: train ${TRAINING_LABELS[report.weakest].toLowerCase()} and solve one position without a hint.`;
  $("drillMeta").textContent = guidedGame
    ? "LIVE COACHING"
    : active
    ? `${TRAINING_LABELS[training.puzzle.theme].toUpperCase()} · ${training.puzzle.level}${training.puzzle.source ? ` · ${training.puzzle.source.toUpperCase()}` : ""}`
    : "ADAPTIVE COACH";
  $("drillStep").textContent = guidedGame
    ? game.turn() === player
      ? "Your move · recommendation ready"
      : "Coach opponent is thinking"
    : active
    ? training.format === "sprint"
      ? `${Math.max(0, Math.ceil((training.endsAt - Date.now()) / 1000))}s · ${training.score} solved`
      : `Move ${Math.min(training.index + 1, training.puzzle.line.length)} of ${training.puzzle.line.length}`
    : `Focus: ${TRAINING_LABELS[report.weakest]}`;
  $("drillTitle").textContent = guidedGame
    ? training.puzzle.title
    : active
    ? `${training.puzzle.level} / ${training.puzzle.title}`
    : "Your coach report";
  $("drillObjective").textContent = guidedGame
    ? "Play any legal move. After your opponent responds, compare your plan with the coach recommendation."
    : active
    ? training.puzzle.objective
    : trainer.attempts
      ? report.headline
      : "Choose a focus and start training.";
  $("coachMessage").textContent = guidedGame
    ? training.message || "The live guide on the board will adapt after every opponent move."
    : active
    ? training.message ||
      "Find the move yourself. Use Hint / analyse only when you are ready to learn from it."
    : trainer.attempts
      ? report.body
      : "";
  $("drillProgress").style.width =
    `${guidedGame ? 0 : active ? (training.index / training.puzzle.line.length) * 100 : (trainer.completed.length / PUZZLES.length) * 100}%`;
  $("trainingHint").disabled = !active || !!ended || busy;
  $("trainingRestart").disabled = !active;
  $("practiceMyMistake").disabled = personalPuzzles().length === 0;
  $("nextDrill").textContent = active
    ? guidedGame
      ? "Start a focused drill"
      : "New recommended drill"
    : "Start recommended drill";
  $("trainingNext").textContent = guidedGame ? "Focus drill" : "Next drill";
  $("startGuidedGame").textContent = `Play adaptive ${TRAINING_LABELS[$("trainingTheme").value].toLowerCase()}`;
  document.body.classList.toggle("training-active", !!active);
}
function loadTrainingPuzzle(
  theme,
  format,
  session = {},
  suppliedPuzzle = null,
) {
  const puzzle =
    suppliedPuzzle ||
    pickPuzzle(
      theme,
      trainer.completed,
      dueReviewIds(trainer),
      format,
      session.skipId,
    );
  game = new Chess(puzzle.fen);
  player = puzzle.side;
  orientation = player;
  startFen = puzzle.fen;
  snapshots = [];
  moveReviews = [];
  resultShownFor = null;
  completedGameKey = null;
  grandmasterReportKey = null;
  reviewPly = null;
  ended = null;
  training = {
    kind: "drill",
    puzzle,
    index: 0,
    hints: 0,
    mistakes: 0,
    message: session.message || "",
    format,
    score: session.score || 0,
    endsAt:
      session.endsAt || (format === "sprint" ? Date.now() + 180000 : null),
    improvementPlanId: session.improvementPlanId || null,
  };
  lastTrainingSecond = null;
  clock = {
    w: 0,
    b: 0,
    inc: 0,
    enabled: false,
    paused: false,
    last: performance.now(),
  };
  resetSelection();
  clearAnalysis();
  render();
  updateCoach();
  save();
  closeTrainingArena();
}
function startTraining(theme, format = trainingFormat) {
  cancel();
  trainingFormat = format;
  settings = readSettings();
  settings.mode = "training";
  $("trainingTheme").value = theme;
  applyBoardTheme();
  applyPieceSet();
  applyAccessibility();
  saveSettings();
  loadTrainingPuzzle(theme, format);
}
function startGuidedGame() {
  cancel();
  trainingFormat = "guided";
  settings = readSettings();
  settings.mode = "training";
  applyBoardTheme();
  applyPieceSet();
  applyAccessibility();
  saveSettings();
  const theme = $("trainingTheme").value;
  const position = GUIDED_ARENA_POSITIONS[theme];
  player = position.side || (settings.side === "b" ? "b" : "w");
  orientation = player;
  game = new Chess(position.fen);
  startFen = game.fen();
  snapshots = [];
  moveReviews = [];
  resultShownFor = null;
  completedGameKey = null;
  grandmasterReportKey = null;
  reviewPly = null;
  ended = null;
  training = {
    kind: "guidedGame",
    puzzle: {
      theme,
      title: position.title,
      level: "Live coach",
      objective: position.objective,
      coaching: position.coaching,
      line: [],
    },
    index: 0,
    hints: 0,
    mistakes: 0,
    recommendations: 0,
    followed: 0,
    message: `Play your own move. After the opponent replies, the ${TRAINING_LABELS[theme].toLowerCase()} coach will show its recommended continuation.`,
    format: "guided",
    score: 0,
    endsAt: null,
  };
  setClock();
  lastTrainingSecond = null;
  resetSelection();
  clearAnalysis();
  render();
  updateCoach();
  closeTrainingArena();
  if (game.turn() === player) queueMicrotask(() => search(true));
  else maybeEngine();
}
function trainingHint() {
  if (!training || ended || busy) return;
  if (training.kind === "guidedGame") {
    training.hints++;
    training.message = "Coach recommendation refreshed. Compare it with the move you were considering, then play any legal move.";
    search(true);
    updateCoach();
    return;
  }
  const step = training.puzzle.line[training.index];
  hintMove = step.move;
  training.hints++;
  training.message = `Hint: ${training.puzzle.hint}`;
  render();
  updateCoach();
  search(true);
}
function nextTrainingDrill() {
  if (!training) return;
  if (training.kind === "guidedGame") {
    startTraining(training.puzzle.theme, trainingFormat);
    return;
  }
  const current = training;
  cancel();
  loadTrainingPuzzle(current.puzzle.theme, current.format, {
    endsAt: current.endsAt,
    score: current.score,
    skipId: current.puzzle.id,
  });
}
function completeTraining() {
  if (!training || training.recorded) return;
  training.recorded = true;
  trainer = recordAttempt(trainer, {
    theme: training.puzzle.theme,
    id: training.puzzle.id,
    solved: true,
    hints: training.hints,
    mistakes: training.mistakes,
    puzzleRating: training.puzzle.rating || 1200,
  });
  completeImprovementPlan(training.improvementPlanId);
  saveTrainer();
}
function readSettings() {
  return Object.fromEntries(SETUP.map((k) => [k, $(k).value]));
}
function saveSettings() {
  try {
    localStorage.setItem(SETTINGS_KEY, JSON.stringify(readSettings()));
  } catch {}
}
function applyBoardTheme() {
  document.body.dataset.boardTheme = $("boardTheme").value;
}
function applyPieceSet() {
  document.body.dataset.pieceSet = $("pieceSet").value;
}
function applyAccessibility() {
  document.body.dataset.contrast = $("contrast").value;
  document.body.dataset.pieceSize = $("pieceSize").value;
  document.body.dataset.motion = $("motion").value;
}
function applyGrandmasterMode() {
  const active = $("mode").value === "grandmaster";
  document.body.classList.toggle("grandmaster-mode", active);
  if (!active) return;
  $("style").value = "best";
  $("strength").value = "max";
  if (config?.full) $("build").value = "full";
  if (+$("think").value < 10000) $("think").value = "10000";
}
function restoreSettings() {
  try {
    const saved = JSON.parse(localStorage.getItem(SETTINGS_KEY));
    if (!saved || typeof saved !== "object") return;
    const hadLegacyTrainingMode = saved.mode === "training";
    if (hadLegacyTrainingMode) saved.mode = "engine";
    for (const key of SETUP) {
      const select = $(key),
        value = saved[key];
      if ([...select.options].some((option) => option.value === value))
        select.value = value;
    }
    if (hadLegacyTrainingMode) saveSettings();
  } catch {}
}
function displayedGame() {
  if (reviewPly === null) return game;
  const shown = new Chess(startFen);
  for (const move of game.history({ verbose: true }).slice(0, reviewPly))
    shown.move(move.lan);
  return shown;
}
function reviewTo(ply) {
  const total = game.history().length;
  if (!total) return;
  reviewPly = Math.max(0, Math.min(total, ply));
  if (reviewPly === total) reviewPly = null;
  resetSelection();
  render();
}
function review(delta) {
  const total = game.history().length;
  if (!total) return;
  reviewTo((reviewPly === null ? total : reviewPly) + delta);
}
function humanTurn() {
  return (
    reviewPly === null &&
    !busy &&
    !ended &&
    !game.isGameOver() &&
    (settings.mode === "local" ||
      settings.mode === "training" ||
      game.turn() === player) &&
    !clock.paused
  );
}
function clearAnalysis() {
  hintMove = null;
  $("lines").replaceChildren();
  $("evaluation").textContent = "—";
  $("evalFill").style.height = "50%";
  $("analysisNote").textContent =
    "Request a hint to see the top three variations.";
}
function moveTone(move) {
  if (settings.sound !== "yes" || typeof AudioContext === "undefined") return;
  try {
    audioContext ??= new AudioContext();
    if (audioContext.state === "suspended") audioContext.resume();
    const oscillator = audioContext.createOscillator(),
      gain = audioContext.createGain(),
      mate = /#/.test(move.san),
      check = /\+/.test(move.san),
      capture = !!move.captured;
    oscillator.frequency.value = mate ? 740 : check ? 590 : capture ? 410 : 320;
    oscillator.type = mate ? "triangle" : "sine";
    gain.gain.setValueAtTime(0.045, audioContext.currentTime);
    gain.gain.exponentialRampToValueAtTime(
      0.001,
      audioContext.currentTime + 0.09,
    );
    oscillator.connect(gain).connect(audioContext.destination);
    oscillator.start();
    oscillator.stop(audioContext.currentTime + 0.1);
  } catch {}
}
function updateSoundToggle() {
  const muted = $("sound").value !== "yes";
  const button = $("soundToggle");
  button.dataset.muted = muted;
  button.textContent = muted ? "♪̸" : "♪";
  button.setAttribute("aria-label", muted ? "Enable sound" : "Mute sound");
  button.title = muted ? "Enable sound" : "Mute sound";
}
function toggleSound() {
  $("sound").value = $("sound").value === "yes" ? "no" : "yes";
  settings.sound = $("sound").value;
  saveSettings();
  updateSoundToggle();
}
function clockTone(seconds) {
  if (settings.sound !== "yes" || typeof AudioContext === "undefined") return;
  try {
    audioContext ??= new AudioContext();
    if (audioContext.state === "suspended") audioContext.resume();
    const oscillator = audioContext.createOscillator(),
      gain = audioContext.createGain();
    oscillator.frequency.value = seconds <= 5 ? 960 : 760;
    oscillator.type = "square";
    gain.gain.setValueAtTime(0.018, audioContext.currentTime);
    gain.gain.exponentialRampToValueAtTime(
      0.001,
      audioContext.currentTime + 0.05,
    );
    oscillator.connect(gain).connect(audioContext.destination);
    oscillator.start();
    oscillator.stop(audioContext.currentTime + 0.06);
  } catch {}
}
function cancel() {
  generation++;
  busy = false;
  engine.close();
  setEngineStatus();
  if ($("promotion").open) $("promotion").close();
}
function resetSelection() {
  selected = null;
  targets = [];
}
function setClock() {
  const [secs, inc] = settings.time.split(",").map(Number);
  clock = {
    w: secs * 1000,
    b: secs * 1000,
    inc: inc * 1000,
    enabled: secs > 0,
    paused: false,
    last: performance.now(),
  };
  clockToneSecond = null;
}
function begin(next = new Chess(), restoredReviews = []) {
  cancel();
  applyGrandmasterMode();
  settings = readSettings();
  applyBoardTheme();
  applyPieceSet();
  applyAccessibility();
  saveSettings();
  if (settings.mode === "training")
    return startTraining(settings.trainingTheme);
  training = null;
  reviewPly = null;
  moveReviews = Array.isArray(restoredReviews) ? restoredReviews : [];
  resultShownFor = null;
  completedGameKey = null;
  document.body.classList.remove("training-active");
  document.body.classList.toggle(
    "grandmaster-active",
    settings.mode === "grandmaster",
  );
  player =
    settings.side === "random"
      ? Math.random() < 0.5
        ? "w"
        : "b"
      : settings.side;
  orientation = player;
  game = next;
  startFen = game.history({ verbose: true })[0]?.before || game.fen();
  snapshots = [];
  ended = null;
  setClock();
  resetSelection();
  clearAnalysis();
  render();
  updateCoach();
  save();
  maybeEngine();
}
function tick() {
  const now = performance.now();
  if (training?.format === "sprint" && !ended) {
    const seconds = Math.ceil((training.endsAt - Date.now()) / 1000);
    if (seconds <= 0) {
      ended = `Sprint complete — ${training.score} position${training.score === 1 ? "" : "s"} solved.`;
      training.message =
        "Review the marked positions, then repeat the track for a cleaner score.";
      resetSelection();
      render();
      updateCoach();
      save();
    } else if (seconds !== lastTrainingSecond) {
      lastTrainingSecond = seconds;
      updateCoach();
    }
  }
  if (clock.enabled && !clock.paused && !ended && !game.isGameOver()) {
    const turn = game.turn();
    clock[turn] = Math.max(0, clock[turn] - (now - clock.last));
    const seconds = Math.ceil(clock[turn] / 1000);
    if (
      clock[turn] > 0 &&
      clock[turn] <= 10000 &&
      seconds !== clockToneSecond
    ) {
      clockToneSecond = seconds;
      clockTone(seconds);
    }
    if (clock[turn] === 0) {
      ended = `${COLORS[turn]} ran out of time. ${COLORS[turn === "w" ? "b" : "w"]} wins on time (simplified clock rule).`;
      cancel();
      resetSelection();
      render();
      save();
    }
  }
  clock.last = now;
  updateClock();
}
function fmt(ms) {
  const s = Math.ceil(ms / 1000);
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}
function updateClock() {
  const top = orientation === "w" ? "b" : "w";
  for (const [id, c] of [
    ["topClock", top],
    ["bottomClock", orientation],
  ]) {
    const el = $(id);
    el.textContent = clock.enabled ? fmt(clock[c]) : "∞";
    const active =
      clock.enabled &&
      !clock.paused &&
      !ended &&
      !game.isGameOver() &&
      game.turn() === c;
    el.classList.toggle("active", active);
    el.classList.toggle(
      "time-warning",
      active && clock[c] <= 30000 && clock[c] > 10000,
    );
    el.classList.toggle("time-critical", active && clock[c] <= 10000);
  }
}
function statusText() {
  if (reviewPly !== null)
    return `Reviewing position after move ${reviewPly} of ${game.history().length}`;
  if (ended) return ended;
  if (game.isGameOver()) return resultInfo()?.summary || "Game complete.";
  if (settings.mode === "training" && training?.kind === "guidedGame")
    return game.turn() === player
      ? "Your turn — use the live coach recommendation or play your own plan."
      : "Coach opponent is thinking…";
  if (settings.mode === "training" && training)
    return `${training.puzzle.theme[0].toUpperCase() + training.puzzle.theme.slice(1)} drill / move ${training.index + 1} of ${training.puzzle.line.length}`;
  if (game.isCheckmate())
    return `Checkmate — ${COLORS[game.turn() === "w" ? "b" : "w"]} wins.`;
  if (game.isStalemate()) return "Draw — stalemate.";
  if (game.isThreefoldRepetition()) return "Draw — threefold repetition.";
  if (game.isInsufficientMaterial()) return "Draw — insufficient material.";
  if (game.isDraw()) return "Draw.";
  if (clock.paused) return "Paused — resume to continue.";
  if (busy)
    return ["engine", "sparring", "grandmaster"].includes(settings.mode) &&
      game.turn() !== player
      ? settings.mode === "sparring"
        ? `Sparring partner is thinking at training rating ${trainer.rating}…`
        : "Opponent is thinking…"
      : "Analysing position…";
  return `${COLORS[game.turn()]} to move${game.isCheck() ? " — check!" : ""}`;
}
function squareLabel(s, p) {
  return (
    s +
    (p
      ? " " +
        COLORS[p.color] +
        " " +
        {
          p: "pawn",
          n: "knight",
          b: "bishop",
          r: "rook",
          q: "queen",
          k: "king",
        }[p.type]
      : "")
  );
}
function openingInfo() {
  const line = game
    .history({ verbose: true })
    .map((m) => m.lan)
    .join(" ");
  const openings = [
    ["e2e4 e7e5 g1f3 b8c6 f1b5", "Ruy Lopez"],
    ["e2e4 e7e5 g1f3 b8c6 f1c4", "Italian Game"],
    ["e2e4 c7c5", "Sicilian Defense"],
    ["e2e4 c7c6", "Caro-Kann Defense"],
    ["e2e4 e7e6", "French Defense"],
    ["d2d4 d7d5 c2c4", "Queen’s Gambit"],
    ["d2d4 g8f6 c2c4 g7g6", "King’s Indian Defense"],
    ["d2d4 g8f6 c2c4 e7e6", "Indian Defense"],
    ["c2c4", "English Opening"],
    ["g1f3", "Réti Opening"],
  ];
  const match = openings.find(([moves]) => line.startsWith(moves));
  return match?.[1] || "";
}
function resultInfo() {
  if (!ended && !game.isGameOver()) return null;
  if (ended) return { title: "Game complete", summary: ended };
  if (game.isCheckmate()) {
    const winner = COLORS[game.turn() === "w" ? "b" : "w"];
    return { title: "Checkmate", summary: `${winner} wins by checkmate.` };
  }
  if (game.isStalemate())
    return { title: "Draw", summary: "Draw by stalemate." };
  if (game.isThreefoldRepetition())
    return { title: "Draw", summary: "Draw by threefold repetition." };
  if (game.isInsufficientMaterial())
    return { title: "Draw", summary: "Draw by insufficient material." };
  return { title: "Draw", summary: "The game is drawn." };
}
function gameKey() {
  return `${startFen}|${game.pgn()}|${ended || ""}`;
}
function materialTrail() {
  const values = { p: 1, n: 3, b: 3, r: 5, q: 9, k: 0 },
    trail = [0];
  let score = 0;
  for (const move of game.history({ verbose: true })) {
    if (move.captured)
      score += (move.color === "w" ? 1 : -1) * values[move.captured];
    if (move.promotion)
      score += (move.color === "w" ? 1 : -1) * (values[move.promotion] - 1);
    trail.push(score);
  }
  return trail;
}
function reviewStats() {
  if (!moveReviews.length) return null;
  const average =
    moveReviews.reduce((sum, item) => sum + item.loss, 0) / moveReviews.length;
  return {
    accuracy: Math.max(0, Math.round(100 - average / 10)),
    count: moveReviews.length,
    labels: moveReviews.reduce(
      (all, item) => ((all[item.label] = (all[item.label] || 0) + 1), all),
      {},
    ),
  };
}
function keyMoment() {
  return moveReviews.reduce(
    (worst, review) => (!worst || review.loss > worst.loss ? review : worst),
    null,
  );
}
function recordMoveReview(
  move,
  loss,
  ply = game.history().length,
  score = null,
  best = null,
  before = null,
) {
  const item = {
    ply,
    lan: move.lan,
    san: move.san,
    label: moveLabel(loss),
    loss: Math.round(loss),
    score,
    color: move.color,
    best: best || null,
    before: before || null,
  };
  const index = moveReviews.findIndex((review) => review.ply === item.ply);
  if (index < 0) moveReviews.push(item);
  else moveReviews[index] = item;
  if (move.color === player || settings.mode === "local")
    createPersonalPuzzle(move, best, before, loss);
}
function reviewAccuracy(reviews) {
  if (!reviews.length) return null;
  const average = reviews.reduce((sum, item) => sum + item.loss, 0) / reviews.length;
  return Math.max(0, Math.round(100 - average / 10));
}
function grandmasterPhase(ply) {
  if (ply <= 20) return "Opening";
  if (ply <= 70) return "Middlegame";
  return "Endgame";
}
function grandmasterMomentReason(review) {
  if (review.loss > 250)
    return "This was the decisive swing. Before moving, scan every check, capture, and threat.";
  if (review.loss > 100)
    return "The position changed sharply here. Compare candidate moves before committing.";
  if (review.loss > 45)
    return "A more accurate continuation kept the position under control.";
  return "This was one of your most instructive decisions in a well-played game.";
}
function renderGrandmasterReport({ preparing = false } = {}) {
  const report = $("grandmasterReport");
  const active = settings.mode === "grandmaster" && !!resultInfo();
  report.hidden = !active;
  if (!active) return;
  const status = $("grandmasterReportStatus");
  const phaseScores = $("grandmasterPhaseScores");
  const styleScores = $("grandmasterStyleScores");
  const moments = $("grandmasterCriticalMoments");
  const next = $("grandmasterNextFocus");
  const train = $("trainChallengeFocus");
  const reviewed = moveReviews.filter((review) => review.color === player);
  const accuracy = reviewAccuracy(reviewed);
  $("grandmasterReportAccuracy").textContent = accuracy === null ? "Reviewing" : `${accuracy}%`;
  status.textContent = preparing || !reviewed.length
    ? "Preparing your engine-backed challenge report..."
    : `${reviewed.length} of your moves reviewed against Grandmaster strength.`;
  const phases = ["Opening", "Middlegame", "Endgame"];
  phaseScores.replaceChildren();
  for (const phase of phases) {
    const score = reviewAccuracy(reviewed.filter((review) => grandmasterPhase(review.ply) === phase));
    const card = document.createElement("div");
    const label = document.createElement("span");
    const value = document.createElement("strong");
    label.textContent = phase;
    value.textContent = score === null ? "--" : `${score}%`;
    card.append(label, value);
    phaseScores.append(card);
  }
  const quiet = (review) => !/[x+#=]/.test(review.san || "");
  const underPressure = (review) =>
    Number.isFinite(review.score) && (review.color === "w" ? review.score < -50 : review.score > 50);
  const styles = [
    ["Attacking", reviewed.filter((review) => /[x+#=]/.test(review.san || ""))],
    ["Defensive", reviewed.filter(underPressure)],
    ["Tactical", reviewed.filter((review) => /[x+#]/.test(review.san || ""))],
    ["Positional", reviewed.filter(quiet)],
    ["Endgame", reviewed.filter((review) => grandmasterPhase(review.ply) === "Endgame")],
  ];
  styleScores.replaceChildren();
  for (const [name, reviews] of styles) {
    const score = reviewAccuracy(reviews) ?? accuracy;
    const row = document.createElement("div");
    const label = document.createElement("span");
    const meter = document.createElement("div");
    const fill = document.createElement("i");
    const value = document.createElement("strong");
    row.className = "grandmaster-style-score";
    label.textContent = name;
    fill.style.width = `${score ?? 0}%`;
    value.textContent = score === null ? "--" : `${score}%`;
    meter.append(fill);
    row.append(label, meter, value);
    styleScores.append(row);
  }
  moments.replaceChildren();
  for (const review of [...reviewed].sort((a, b) => b.loss - a.loss).slice(0, 3)) {
    const item = document.createElement("li");
    const title = document.createElement("strong");
    const detail = document.createElement("span");
    const best = review.best ? ` Best: ${review.best}.` : "";
    title.textContent = `Move ${Math.ceil(review.ply / 2)}: ${review.san}`;
    detail.textContent = `${review.label} (${review.loss} cp).${best} ${grandmasterMomentReason(review)}`;
    item.append(title, detail);
    moments.append(item);
  }
  if (!moments.children.length) {
    const item = document.createElement("li");
    item.textContent = preparing ? "Critical moments will appear when the review is complete." : "No reviewed critical moments were available.";
    moments.append(item);
  }
  const weakest = styles
    .map(([name, reviews]) => ({ name, score: reviewAccuracy(reviews) ?? accuracy ?? 0 }))
    .sort((a, b) => a.score - b.score)[0];
  next.textContent = accuracy === null
    ? "Next focus will be selected from your reviewed moves."
    : `Next challenge focus: ${weakest.name}. ${weakest.score < 75 ? "Build accuracy here before raising the pace." : "Keep this area sharp while increasing calculation depth."}`;
  const plan = improvementPlans().find((item) => item.gameKey === gameKey());
  train.hidden = preparing || !plan || plan.status === "completed";
  if (!train.hidden) train.textContent = `Train ${plan.label}`;
}
function scheduleGrandmasterReport(id) {
  if (settings.mode !== "grandmaster" || grandmasterReportKey === id) return;
  grandmasterReportKey = id;
  if (game.history().length < 2) {
    renderGrandmasterReport();
    $("grandmasterReportStatus").textContent =
      "Play at least one full move to create an engine-backed challenge report.";
    return;
  }
  renderGrandmasterReport({ preparing: true });
  queueMicrotask(() => analyseGame(true));
}
function renderOpening() {
  const name = openingInfo();
  $("openingName").textContent = name ? `Opening: ${name}` : "";
}
function recommendedMoveName(move) {
  if (!move) return "Calculating…";
  try {
    return new Chess(game.fen()).move(move).san;
  } catch {
    return move;
  }
}
function renderTrainingGuide() {
  const active =
    settings.mode === "training" &&
    training?.kind === "guidedGame" &&
    reviewPly === null &&
    !ended &&
    !game.isGameOver();
  const guide = $("trainingGuide");
  guide.hidden = !active;
  if (!active) return;
  const last = game.history({ verbose: true }).at(-1);
  const justReceivedOpponentMove = last && last.color !== player && game.turn() === player;
  $("trainingGuideOpponent").textContent = justReceivedOpponentMove
    ? `Opponent: ${last.san}`
    : "Your move.";
  $("trainingGuideMove").textContent = busy
    ? "Coach is calculating"
    : `Recommended: ${recommendedMoveName(hintMove)}`;
  $("trainingGuideAdvice").textContent = hintMove
    ? training.puzzle.coaching
    : "Coach calculation in progress.";
}
function renderReviewSummary() {
  const stats = reviewStats(),
    score = $("reviewScore"),
    markers = $("reviewMarkers"),
    insight = $("reviewInsight"),
    practice = $("practiceKeyMoment");
  score.replaceChildren();
  markers.replaceChildren();
  const value = document.createElement("strong"),
    caption = document.createElement("span");
  if (!stats) {
    value.textContent = "—";
    caption.textContent = "Analyse game to calculate accuracy and move labels.";
    score.append(value, caption);
    insight.textContent =
      "Run analysis to identify a position worth practising.";
    practice.disabled = true;
    return;
  }
  value.textContent = `${stats.accuracy}%`;
  caption.textContent = `accuracy across ${stats.count} reviewed move${stats.count === 1 ? "" : "s"}`;
  score.append(value, caption);
  for (const [label, count] of Object.entries(stats.labels)) {
    const marker = document.createElement("span");
    marker.className = "review-marker " + label.toLowerCase().replace(" ", "");
    marker.textContent = `${count} ${label}${count === 1 ? "" : "s"}`;
    markers.append(marker);
  }
  const pivotal = keyMoment();
  practice.disabled = !pivotal;
  insight.textContent = pivotal
    ? `Key moment: before ${pivotal.san} on move ${Math.ceil(pivotal.ply / 2)} (${pivotal.label.toLowerCase()}).`
    : "No key position is available yet.";
}
function renderMaterialGraph() {
  const engineTrail = moveReviews
      .map((review) => review.score)
      .filter((score) => Number.isFinite(score)),
    usingEngine = engineTrail.length > 1,
    trail = usingEngine ? engineTrail : materialTrail(),
    graph = $("reviewGraph");
  $("reviewGraphLabel").textContent = usingEngine
    ? "ENGINE EVALUATION"
    : "MATERIAL BALANCE";
  graph.replaceChildren();
  const limit = Math.max(...trail.map((value) => Math.abs(value)), 1);
  for (const value of trail) {
    const bar = document.createElement("span");
    bar.style.height = `${18 + Math.round((Math.abs(value) / limit) * 34)}px`;
    if (value < 0) bar.className = "negative";
    bar.title = usingEngine
      ? `Engine: ${(value / 100).toFixed(2)}`
      : `Material: ${value > 0 ? "+" : ""}${value}`;
    graph.append(bar);
  }
}
function practiceKeyMoment() {
  const pivotal = keyMoment();
  if (!pivotal) return;
  const history = game.history({ verbose: true });
  const position = new Chess(startFen);
  for (const move of history.slice(0, Math.max(0, pivotal.ply - 1)))
    position.move(move.lan);
  $("mode").value = "local";
  $("side").value = position.turn();
  $("gameResult").close();
  begin(position);
  $("status").textContent =
    `Practice the position before ${pivotal.san}. Find a stronger move.`;
}
function library() {
  try {
    const saved = JSON.parse(localStorage.getItem(LIBRARY_KEY));
    return Array.isArray(saved) ? saved : [];
  } catch {
    return [];
  }
}
function saveLibrary(items) {
  try {
    localStorage.setItem(LIBRARY_KEY, JSON.stringify(items.slice(0, 30)));
  } catch {}
}
function renderLibrary() {
  const target = $("gameLibrary");
  target.replaceChildren();
  const games = library();
  if (!games.length) {
    const empty = document.createElement("p");
    empty.className = "library-empty";
    empty.textContent = "Completed games will appear here.";
    target.append(empty);
    return;
  }
  for (const entry of games) {
    const row = document.createElement("div"),
      text = document.createElement("div"),
      title = document.createElement("strong"),
      meta = document.createElement("span"),
      button = document.createElement("button");
    row.className = "library-game";
    title.textContent = entry.result || "Completed game";
    meta.textContent = `${entry.opening || "Unclassified opening"} · ${new Date(entry.date).toLocaleDateString()}`;
    text.append(title, meta);
    button.textContent = "Review";
    button.onclick = () => loadLibraryGame(entry.id);
    row.append(text, button);
    target.append(row);
  }
}
function archiveGame() {
  const info = resultInfo();
  if (!info || settings.mode === "training") return;
  const id = gameKey(),
    entry = {
      id,
      date: new Date().toISOString(),
      result: info.summary,
      opening: openingInfo(),
      pgn: game.pgn(),
      settings: readSettings(),
      reviews: moveReviews,
    };
  const games = library().filter((game) => game.id !== id);
  games.unshift(entry);
  saveLibrary(games);
  completedGameKey = id;
  renderLibrary();
}
function loadLibraryGame(id) {
  const entry = library().find((game) => game.id === id);
  if (!entry) return;
  for (const [key, value] of Object.entries(entry.settings || {})) {
    const select = $(key);
    if (select && [...select.options].some((option) => option.value === value))
      select.value = value;
  }
  applyBoardTheme();
  applyPieceSet();
  applyAccessibility();
  const next = new Chess();
  try {
    next.loadPgn(entry.pgn);
    begin(next, entry.reviews);
    if ($("gameResult").open) $("gameResult").close();
    reviewTo(0);
    closeGameTools();
  } catch {
    $("status").textContent = "This saved game could not be loaded.";
  }
}
function syncCompletedGame() {
  const info = resultInfo();
  const guidedGame = training?.kind === "guidedGame";
  if (!info || (settings.mode === "training" && !guidedGame)) return;
  const id = gameKey();
  if (!guidedGame && completedGameKey !== id) archiveGame();
  $("resultTitle").textContent = guidedGame
    ? "Training game complete"
    : info.title;
  $("resultSummary").textContent = guidedGame && training.recommendations
    ? `${info.summary} Coach alignment: ${training.followed}/${training.recommendations}.`
    : info.summary;
  renderReviewSummary();
  renderMaterialGraph();
  renderGrandmasterReport({
    preparing: settings.mode === "grandmaster" && !moveReviews.length,
  });
  if (resultShownFor !== id) {
    resultShownFor = id;
    if (!$("gameResult").open) $("gameResult").showModal();
  }
  if (!guidedGame) scheduleGrandmasterReport(id);
}
function renderCaptured(position = game) {
  const captures = { w: [], b: [] };
  for (const move of position.history({ verbose: true }))
    if (move.captured) captures[move.color].push(PIECES[move.captured]);
  const top = orientation === "w" ? "b" : "w";
  $("topCaptured").textContent = captures[top].join("");
  $("bottomCaptured").textContent = captures[orientation].join("");
}
function render() {
  const shown = displayedGame(),
    board = $("board");
  board.replaceChildren();
  const files = orientation === "w" ? "abcdefgh" : "hgfedcba",
    ranks = orientation === "w" ? "87654321" : "12345678";
  const last = shown.history({ verbose: true }).at(-1);
  for (let r = 0; r < 8; r++)
    for (let f = 0; f < 8; f++) {
      const s = files[f] + ranks[r],
        p = shown.get(s),
        b = document.createElement("button");
      b.type = "button";
      b.className = "sq" + ((r + f) % 2 ? " dark" : "");
      b.dataset.square = s;
      b.setAttribute("aria-label", squareLabel(s, p));
      if (last && (s === last.from || s === last.to)) b.classList.add("last");
      if (s === selected) b.classList.add("selected");
      if (shown.isCheck() && p?.type === "k" && p.color === shown.turn())
        b.classList.add("check");
      if (
        hintMove &&
        (s === hintMove.slice(0, 2) || s === hintMove.slice(2, 4))
      )
        b.classList.add("hinted");
      if (settings.guides === "yes" && targets.some((m) => m.to === s)) {
        b.classList.add("legal");
        if (p) b.classList.add("capture");
      }
      if (p) {
        const piece = document.createElement("span");
        piece.className = "piece " + (p.color === "w" ? "white" : "black");
        piece.textContent = PIECES[p.type];
        piece.draggable = humanTurn() && p.color === game.turn();
        piece.addEventListener("dragstart", (e) => {
          e.dataTransfer.setData("text/plain", s);
          e.dataTransfer.effectAllowed = "move";
        });
        b.append(piece);
      }
      if (f === 0) {
        const c = document.createElement("span");
        c.className = "coord rank";
        c.textContent = ranks[r];
        b.append(c);
      }
      if (r === 7) {
        const c = document.createElement("span");
        c.className = "coord file";
        c.textContent = files[f];
        b.append(c);
      }
      b.addEventListener("click", () => clickSquare(s));
      b.addEventListener("dragover", (e) => {
        if (humanTurn()) e.preventDefault();
      });
      b.addEventListener("drop", (e) => {
        e.preventDefault();
        const from = e.dataTransfer.getData("text/plain");
        if (humanTurn() && /^[a-h][1-8]$/.test(from)) attempt(from, s);
      });
      board.append(b);
    }
  const alert = $("boardAlert"),
    alertText = shown.isCheckmate()
      ? "Checkmate"
      : shown.isCheck()
        ? "Check"
        : "";
  alert.hidden = !alertText;
  alert.textContent = alertText;
  const top = orientation === "w" ? "b" : "w";
  const opponentName = training?.kind === "guidedGame" ? "Coach" : "Stockfish";
  const name = (c) =>
    `${COLORS[c]} · ${settings.mode === "local" ? "Local player" : c === player ? "You" : opponentName}`;
  $("topPlayer").textContent = name(top);
  $("bottomPlayer").textContent = name(orientation);
  renderCaptured(shown);
  $("status").textContent = statusText();
  $("undo").disabled = reviewPly !== null || busy || game.history().length === 0;
  $("undo").disabled ||= settings.mode === "training";
  $("hint").disabled = busy || reviewPly !== null || !!ended || game.isGameOver();
  $("bestMoveCheck").disabled =
    busy ||
    reviewPly !== null ||
    !!ended ||
    game.isGameOver() ||
    !(settings.mode === "grandmaster" || training?.kind === "guidedGame");
  document.body.classList.toggle(
    "grandmaster-active",
    settings.mode === "grandmaster",
  );
  $("tablebase").disabled =
    busy || shown.board().flat().filter(Boolean).length > 7;
  const canAnalyse = !busy && game.history().length >= 2;
  $("reviewLast").disabled = busy || reviewPly !== null || game.history().length === 0;
  $("analyseGame").disabled = !canAnalyse;
  $("analyseResult").disabled = !canAnalyse;
  $("resign").disabled =
    reviewPly !== null || !!ended || game.isGameOver() || settings.mode === "local";
  $("pause").disabled =
    reviewPly !== null || !clock.enabled || !!ended || game.isGameOver();
  $("pause").textContent = clock.paused ? "Resume clock" : "Pause clock";
  updateClock();
  renderHistory();
  renderOpening();
  renderTrainingGuide();
  syncCompletedGame();
}
function renderHistory() {
  const total = game.history().length;
  $("reviewFirstBoard").disabled = !total || reviewPly === 0;
  $("reviewPrevBoard").disabled = !total || reviewPly === 0;
  $("reviewNextBoard").disabled = !total || reviewPly === null;
  $("reviewLastBoard").disabled = !total || reviewPly === null;
  const el = $("history");
  el.replaceChildren();
  if (!total) {
    const empty = document.createElement("span");
    empty.className = "history-empty";
    empty.textContent = "No moves yet.";
    el.append(empty);
    return;
  }
  const rows = new Map();
  for (const m of game.history({ verbose: true })) {
    const n = +m.before.split(" ")[5];
    if (!rows.has(n)) rows.set(n, ["", ""]);
    rows.get(n)[m.color === "w" ? 0 : 1] = m.san;
  }
  for (const [n, ms] of rows) {
    for (const [i, v] of [n + ".", ...ms].entries()) {
      const span = document.createElement("span");
      span.textContent = v || "…";
      if (!i) span.className = "num";
      el.append(span);
    }
  }
  el.scrollTop = el.scrollHeight;
}
function clickSquare(s) {
  if (!humanTurn()) return;
  if (selected && targets.some((m) => m.to === s)) {
    attempt(selected, s);
    return;
  }
  const p = game.get(s);
  if (p?.color === game.turn()) {
    selected = s;
    targets = game.moves({ square: s, verbose: true });
  } else resetSelection();
  render();
}
function attempt(from, to) {
  if (!humanTurn()) return;
  const moves = game
    .moves({ verbose: true })
    .filter((m) => m.from === from && m.to === to);
  if (!moves.length) {
    resetSelection();
    render();
    return;
  }
  if (moves.some((m) => m.promotion)) {
    const el = $("promotionOptions");
    el.replaceChildren();
    for (const m of moves) {
      const b = document.createElement("button");
      b.textContent = PIECES[m.promotion];
      b.setAttribute("aria-label", m.promotion);
      b.onclick = () => {
        $("promotion").close();
        if (humanTurn()) play(m.lan);
      };
      el.append(b);
    }
    $("promotion").showModal();
  } else play(moves[0].lan);
}
function play(lan) {
  tick();
  reviewPly = null;
  if (ended || game.isGameOver()) return false;
  const before = { w: clock.w, b: clock.b };
  const coachMove =
    training?.kind === "guidedGame" && hintMove
      ? { lan: hintMove, san: recommendedMoveName(hintMove) }
      : null;
  try {
    const m = game.move(lan);
    if (settings.mode === "training" && training?.kind !== "guidedGame") {
      const step = training.puzzle.line[training.index];
      if (m.lan !== step.move) {
        game.undo();
        training.mistakes++;
        trainer = markForReview(trainer, training.puzzle.id);
        saveTrainer();
        const explanation =
          new Chess(game.fen()).move(step.move)?.san || step.move;
        training.message = `Not this time. The training line begins ${explanation}. Re-read the objective, then identify the forcing idea before trying again.`;
        resetSelection();
        render();
        updateCoach();
        return false;
      }
      moveTone(m);
      if (step.reply) {
        const reply = game.move(step.reply);
        moveTone(reply);
      }
      training.index++;
      resetSelection();
      clearAnalysis();
      if (training.index === training.puzzle.line.length) {
        completeTraining();
        if (training.format === "sprint" && training.endsAt > Date.now()) {
          loadTrainingPuzzle(training.puzzle.theme, "sprint", {
            endsAt: training.endsAt,
            score: training.score + 1,
            message: "Correct. Keep the momentum going.",
          });
          return true;
        }
        ended =
          "Drill complete. Start the next recommended drill when you are ready.";
        training.message = training.puzzle.success;
      } else
        training.message =
          "Good. Keep the same idea in mind for the next move.";
      render();
      updateCoach();
      save();
      return true;
    }
    if (training?.kind === "guidedGame" && m.color === player) {
      if (coachMove) {
        Object.assign(
          training,
          recordGuidedChoice(training, m.lan, coachMove.lan),
        );
      }
      training.message = coachMove
        ? m.lan === coachMove.lan
          ? `You played the coach recommendation: ${m.san}. Watch for the opponent’s most testing reply.`
          : `You played ${m.san}; the coach recommended ${coachMove.san}. Your line is still valid training material — the coach will adapt after the reply.`
        : `You played ${m.san}. The coach will prepare guidance after the opponent replies.`;
    }
    moveTone(m);
    snapshots.push(before);
    if (clock.enabled) clock[m.color] += clock.inc;
    clock.last = performance.now();
    resetSelection();
    clearAnalysis();
    render();
    save();
    maybeEngine();
    if (training?.kind === "guidedGame" && game.turn() === player && !game.isGameOver()) {
      training.message = "Opponent responded. The coach is calculating your recommended continuation.";
      queueMicrotask(() => search(true));
    }
    return true;
  } catch (e) {
    $("status").textContent = "Illegal move: " + e.message;
    return false;
  }
}
function whiteScore(l, turn) {
  return l.score * (turn === "w" ? 1 : -1);
}
function adaptiveSparringSkill() {
  const rating = trainer.rating || 1200;
  if (rating < 900) return 2;
  if (rating < 1100) return 5;
  if (rating < 1300) return 8;
  if (rating < 1500) return 12;
  if (rating < 1750) return 16;
  return 20;
}
async function checkTablebase() {
  if (busy) return;
  const position = displayedGame();
  const pieces = position.board().flat().filter(Boolean).length;
  if (pieces > 7) {
    $("analysisNote").textContent =
      "Tablebases cover positions with seven pieces or fewer.";
    return;
  }
  const id = ++generation;
  busy = true;
  $("tablebase").disabled = true;
  $("analysisNote").textContent = "Checking perfect endgame play…";
  try {
    const response = await fetch(
      `https://tablebase.lichess.ovh/standard?fen=${encodeURIComponent(position.fen())}`,
    );
    if (!response.ok) throw Error("Tablebase service is unavailable.");
    const result = await response.json();
    if (id !== generation) return;
    $("evaluation").textContent = String(
      result.category || "tablebase",
    ).toUpperCase();
    $("analysisNote").textContent =
      `Perfect-play result: ${result.category || "unknown"}.`;
    const lines = $("lines");
    lines.replaceChildren();
    for (const move of (result.moves || []).slice(0, 3)) {
      const row = document.createElement("div");
      row.className = "line";
      const label = document.createElement("b");
      label.textContent = move.category || "move";
      row.append(label, document.createTextNode(move.san || move.uci));
      lines.append(row);
    }
  } catch (error) {
    if (id === generation)
      $("analysisNote").textContent = error.message || "Tablebase lookup failed.";
  } finally {
    if (id === generation) {
      busy = false;
      render();
    }
  }
}
function showAnalysis(lines, fen) {
  if (!lines.length) return;
  const turn = fen.split(" ")[1],
    first = lines[0],
    white = whiteScore(first, turn);
  const label = (l) => {
    const v = whiteScore(l, turn);
    return l.kind === "mate"
      ? (v > 0 ? "+" : "−") + "M" + Math.abs(v)
      : (v / 100 >= 0 ? "+" : "") + (v / 100).toFixed(2);
  };
  $("evaluation").textContent = label(first);
  $("evalFill").style.height =
    (first.kind === "mate"
      ? white > 0
        ? 100
        : 0
      : 50 + 47 * Math.tanh(white / 400)) + "%";
  $("analysisNote").textContent =
    `Depth ${first.depth} · scores from White's perspective`;
  const el = $("lines");
  el.replaceChildren();
  for (const l of lines.slice(0, 3)) {
    const sim = new Chess(fen);
    const san = [];
    for (const u of l.pv.slice(0, 12)) {
      try {
        san.push(sim.move(u).san);
      } catch {
        break;
      }
    }
    const d = document.createElement("div");
    d.className = "line";
    const b = document.createElement("b");
    b.textContent = label(l);
    d.append(b, document.createTextNode(san.join(" ")));
    el.append(d);
  }
}
function showGrandmasterRecommendation(lines, fen) {
  const focus = settings.grandmasterFocus || "all";
  const labels = {
    all: "All-round recommendation",
    attack: "Attacking recommendation",
    defense: "Defensive recommendation",
    tactical: "Tactical recommendation",
    positional: "Positional recommendation",
    endgame: "Endgame recommendation",
  };
  const guidance = {
    all: "Use it as the strongest practical continuation, then compare the candidate lines below.",
    attack: "Look for forcing threats, king exposure, and active piece coordination.",
    defense: "First neutralize the opponent's forcing threat, then improve your least active piece.",
    tactical: "Calculate checks, captures, and threats before committing to the move.",
    positional: "Compare pawn structure, square control, and the quality of every piece.",
    endgame: "Prioritize king activity, passed pawns, and the most accurate conversion plan.",
  };
  let move = "the top engine move";
  try {
    const board = new Chess(fen);
    move = board.move(lines[0].pv[0]).san;
  } catch {}
  $("analysisNote").textContent =
    `${labels[focus]}: ${move}. ${guidance[focus]}`;
}
function bestMoveCheck() {
  if (settings.mode === "grandmaster") search("grandmaster");
  else if (training?.kind === "guidedGame") search(true);
}
async function search(isHint = false) {
  if (busy || ended || game.isGameOver()) return;
  busy = true;
  updateCoach();
  resetSelection();
  render();
  const grandmasterCheck = isHint === "grandmaster",
    analysisRequest = isHint === true || grandmasterCheck,
    guidedSparring = training?.kind === "guidedGame",
    id = ++generation,
    fen = game.fen(),
    turn = game.turn();
  try {
    await configPromise;
    if (id !== generation) return;
    const url = config[settings.build] || config.lite;
    const style = settings.mode === "grandmaster" || guidedSparring ? "best" : settings.style,
      skill = analysisRequest
        ? 20
        : settings.mode === "grandmaster" || guidedSparring
          ? 20
        : settings.mode === "sparring"
          ? adaptiveSparringSkill()
          : SKILLS[settings.strength];
    let time = analysisRequest
      ? Math.max(1500, +settings.think)
      : settings.mode === "grandmaster"
        ? Math.max(10000, +settings.think)
        : guidedSparring
          ? Math.max(1800, +settings.think)
        : +settings.think;
    if (clock.enabled && !analysisRequest)
      time = Math.max(30, Math.min(time, clock[turn] - 150));
    const multi = analysisRequest
      ? 3
      : style !== "best" && skill === 20
        ? 3
        : 1;
    const result = await engine.search(
      url,
      {
        fen,
        startFen,
        moves: game.history({ verbose: true }).map((m) => m.lan),
        time,
        skill,
        multi,
      },
      (lines) => {
        if (analysisRequest && id === generation) showAnalysis(lines, fen);
      },
    );
    if (id !== generation || game.fen() !== fen) return;
    busy = false;
    if (analysisRequest) {
      hintMove = result.best;
      showAnalysis(result.lines, fen);
      if (grandmasterCheck)
        showGrandmasterRecommendation(result.lines, fen);
      render();
      updateCoach();
    } else {
      const choice =
        multi > 1
          ? chooseMove(result, game.moves({ verbose: true }), style)
          : result.best;
      if (!play(choice)) {
        $("status").textContent =
          "Engine did not return a legal move. Undo or start again.";
      }
      updateCoach();
    }
  } catch (e) {
    if (id !== generation) return;
    busy = false;
    render();
    updateCoach();
    setEngineStatus("Engine unavailable");
    $("status").textContent = e.message + " — start a new game to retry.";
  }
}
function moveLabel(loss) {
  if (loss <= 15) return "Best move";
  if (loss <= 45) return "Good move";
  if (loss <= 100) return "Inaccuracy";
  if (loss <= 250) return "Mistake";
  return "Blunder";
}
async function reviewLastMove() {
  const history = game.history({ verbose: true }),
    last = history.at(-1);
  if (!last) {
    $("analysisNote").textContent = "Make a move first, then review it.";
    return;
  }
  if (busy) return;
  busy = true;
  resetSelection();
  render();
  const id = ++generation;
  try {
    await configPromise;
    if (id !== generation) return;
    const url = config[settings.build] || config.lite,
      before = last.before,
      after = game.fen(),
      prior = history.slice(0, -1).map((m) => m.lan),
      allMoves = history.map((m) => m.lan),
      time = Math.max(1500, +settings.think),
      beforeResult = await engine.search(
        url,
        { fen: before, startFen, moves: prior, time, skill: 20, multi: 3 },
        (lines) => {
          if (id === generation) showAnalysis(lines, before);
        },
      );
    if (id !== generation) return;
    const afterResult = await engine.search(url, {
      fen: after,
      startFen,
      moves: allMoves,
      time,
      skill: 20,
      multi: 1,
    });
    if (id !== generation) return;
    busy = false;
    const setup = new Chess(before),
      best = setup.move(beforeResult.best)?.san || beforeResult.best,
      bestLine = beforeResult.lines[0],
      afterLine = afterResult.lines[0],
      bestWhite =
        bestLine && bestLine.kind === "cp"
          ? whiteScore(bestLine, before.split(" ")[1])
          : null,
      afterWhite =
        afterLine && afterLine.kind === "cp"
          ? whiteScore(afterLine, after.split(" ")[1])
          : null,
      loss =
        bestWhite === null || afterWhite === null
          ? null
          : Math.max(
              0,
              last.color === "w"
                ? bestWhite - afterWhite
                : afterWhite - bestWhite,
            );
    if (loss !== null)
      recordMoveReview(
        last,
        loss,
        game.history().length,
        afterWhite,
        best,
        before,
      );
    showAnalysis(beforeResult.lines, before);
    $("analysisNote").textContent =
      loss === null
        ? `After ${last.san}, the engine preferred ${best}.`
        : `${moveLabel(loss)} · ${Math.round(loss)} centipawns lost. Engine preference: ${best}.`;
    if (resultInfo()) archiveGame();
    render();
  } catch (e) {
    if (id !== generation) return;
    busy = false;
    render();
    $("analysisNote").textContent = "Move review is unavailable. Try again.";
  }
}
async function analyseGame(autoReport = false) {
  const history = game.history({ verbose: true });
  if (history.length < 2) {
    $("analysisNote").textContent =
      "Play at least two moves before starting a game review.";
    return;
  }
  if (busy) return;
  busy = true;
  moveReviews = [];
  const id = ++generation;
  try {
    await configPromise;
    if (id !== generation) return;
    const url = config[settings.build] || config.lite,
      time = autoReport ? 300 : Math.min(700, Math.max(250, +settings.think));
    for (let index = 0; index < history.length; index++) {
      if (id !== generation) return;
      const move = history[index];
      if (autoReport && move.color !== player) continue;
      const
        prior = history.slice(0, index).map((item) => item.lan),
        afterGame = new Chess(move.before);
      afterGame.move(move.lan);
      const beforeResult = await engine.search(url, {
          fen: move.before,
          startFen,
          moves: prior,
          time,
          skill: 20,
          multi: 1,
        }),
        afterResult = await engine.search(url, {
          fen: afterGame.fen(),
          startFen,
          moves: [...prior, move.lan],
          time,
          skill: 20,
          multi: 1,
        });
      if (id !== generation) return;
      const best = beforeResult.lines[0],
        after = afterResult.lines[0],
        bestWhite =
          best?.kind === "cp"
            ? whiteScore(best, move.before.split(" ")[1])
            : null,
        afterWhite =
          after?.kind === "cp" ? whiteScore(after, afterGame.turn()) : null;
      const bestMove = best?.pv?.[0]
        ? new Chess(move.before).move(best.pv[0])?.san || best.pv[0]
        : null;
      if (bestWhite !== null && afterWhite !== null)
        recordMoveReview(
          move,
          Math.max(
            0,
            move.color === "w"
              ? bestWhite - afterWhite
              : afterWhite - bestWhite,
          ),
          index + 1,
          afterWhite,
          bestMove,
          move.before,
        );
      $("analysisNote").textContent =
        `Reviewing move ${index + 1} of ${history.length}…`;
      renderReviewSummary();
      renderMaterialGraph();
      if (autoReport) renderGrandmasterReport({ preparing: true });
    }
    busy = false;
    if (resultInfo()) archiveGame();
    renderReviewSummary();
    if (autoReport) scheduleImprovementPlan();
    renderGrandmasterReport();
    render();
    save();
    $("analysisNote").textContent =
      `Game review complete · ${reviewStats()?.accuracy ?? "—"}% accuracy.`;
  } catch (e) {
    if (id !== generation) return;
    busy = false;
    render();
    $("analysisNote").textContent = "Game review is unavailable. Try again.";
  }
}
function maybeEngine() {
  if (
    (["engine", "sparring", "grandmaster"].includes(settings.mode) ||
      training?.kind === "guidedGame") &&
    game.turn() !== player &&
    !ended &&
    !clock.paused &&
    !game.isGameOver() &&
    !busy
  )
    search();
}
function save() {
  if (settings.mode === "training") return;
  try {
    localStorage.setItem(
      KEY,
      JSON.stringify({
        pgn: game.pgn(),
        fen: game.fen(),
        startFen,
        settings,
        player,
        orientation,
        clock,
        snapshots,
        ended,
        reviews: moveReviews,
      }),
    );
  } catch {}
}
function restore() {
  try {
    const data = JSON.parse(localStorage.getItem(KEY));
    if (!data) throw Error("No saved game");
    const next = new Chess();
    if (data.pgn) next.loadPgn(data.pgn);
    else next.load(data.fen);
    if (next.fen() !== data.fen) throw Error("Saved position mismatch");
    cancel();
    settings = { ...readSettings(), ...(data.settings || {}) };
    for (const k of SETUP)
      if ([...$(k).options].some((option) => option.value === settings[k]))
        $(k).value = settings[k];
    applyGrandmasterMode();
    applyBoardTheme();
    applyPieceSet();
    applyAccessibility();
    updateSoundToggle();
    saveSettings();
    game = next;
    player = ["w", "b"].includes(data.player) ? data.player : settings.side === "b" ? "b" : "w";
    orientation = ["w", "b"].includes(data.orientation) ? data.orientation : player;
    startFen =
      data.startFen || game.history({ verbose: true })[0]?.before || game.fen();
    clock = {
      w: Number.isFinite(data.clock?.w) ? data.clock.w : 0,
      b: Number.isFinite(data.clock?.b) ? data.clock.b : 0,
      inc: Number.isFinite(data.clock?.inc) ? data.clock.inc : 0,
      enabled: !!data.clock?.enabled,
      last: performance.now(),
      paused: !!data.clock?.enabled,
    };
    snapshots = data.snapshots || [];
    training = null;
    moveReviews = Array.isArray(data.reviews) ? data.reviews : [];
    reviewPly = null;
    resultShownFor = null;
    completedGameKey = null;
    grandmasterReportKey = null;
    ended = data.ended;
    resetSelection();
    clearAnalysis();
    render();
    maybeEngine();
  } catch (e) {
    $("status").textContent = e.message;
  }
}
function undo() {
  if (settings.mode === "training") return;
  cancel();
  reviewPly = null;
  let count = 0;
  do {
    if (!game.undo()) break;
    const snap = snapshots.pop();
    if (snap) {
      clock.w = snap.w;
      clock.b = snap.b;
    }
    count++;
  } while (
    ["engine", "sparring", "grandmaster"].includes(settings.mode) &&
    game.turn() !== player &&
    game.history().length &&
    count < 2
  );
  ended = null;
  clock.last = performance.now();
  resetSelection();
  clearAnalysis();
  render();
  save();
  maybeEngine();
}
function load(kind = "auto") {
  try {
    const text = $("importText").value.trim();
    if (!text) throw Error("Paste a FEN position or PGN game first");
    const next = new Chess();
    let detected = kind.toUpperCase();
    if (kind === "fen") next.load(text);
    else if (kind === "pgn") next.loadPgn(text);
    else {
      try {
        next.load(text);
        detected = "FEN";
      } catch {
        next.loadPgn(text);
        detected = "PGN";
      }
    }
    if ($("mode").value === "training") $("mode").value = "local";
    closeGameTools();
    begin(next);
    $("importFeedback").textContent =
      `Loaded ${detected} · ${COLORS[next.turn()]} to move.`;
    $("importFeedback").className = "import-feedback success";
  } catch (e) {
    const message =
      "Could not load this position. Check the FEN or PGN and try again.";
    $("importFeedback").textContent = message;
    $("importFeedback").className = "import-feedback error";
    $("status").textContent = message;
  }
}
function keyboardShortcuts(event) {
  if (
    event.ctrlKey ||
    event.metaKey ||
    event.altKey ||
    event.target.matches("input,textarea,select,button")
  )
    return;
  const key = event.key.toLowerCase();
  if (key === "arrowleft") {
    event.preventDefault();
    review(-1);
  } else if (key === "arrowright") {
    event.preventDefault();
    review(1);
  } else if (key === "home") {
    event.preventDefault();
    reviewTo(0);
  } else if (key === "end") {
    event.preventDefault();
    reviewTo(game.history().length);
  } else if (key === "f") $("flip").click();
  else if (key === "h" && !$("hint").disabled) $("hint").click();
  else if (key === "u" && !$("undo").disabled) $("undo").click();
  else if (key === "m") toggleSound();
}
async function exportPgn() {
  const hist = game.pgn();
  if (!hist.trim()) {
    $("status").textContent = "Make a move before exporting a PGN.";
    return;
  }
  const result = await saveTextFile(
    "grandmaster-arena.pgn",
    "application/x-chess-pgn",
    hist,
  );
  if (result !== "cancelled")
    $("status").textContent =
      result === "shared" ? "PGN ready to share or save." : "PGN downloaded.";
}
function closeGameMenu() {
  $("gameMenu").open = false;
}
function closeGameSettings() {
  const panel = $("gameSettings");
  if (panel.open) panel.close();
}
function openGameSettings() {
  closeGameMenu();
  const panel = $("gameSettings");
  if (!panel.open) panel.showModal();
  $("newGame").focus();
}
function closeGameTools() {
  const tools = $("gameTools");
  if (tools.open) tools.close();
}
function openGameTools() {
  closeGameMenu();
  const tools = $("gameTools");
  if (!tools.open) tools.showModal();
}
function closeTrainingArena() {
  if (loadingFreshPuzzle) generation++;
  const arena = $("trainingArena");
  if (arena.open) arena.close();
}
function openTrainingArena() {
  closeGameMenu();
  const arena = $("trainingArena");
  if (!arena.open) arena.showModal();
}
$("newGame").onclick = () => {
  begin();
  closeGameSettings();
};
$("closeSettings").onclick = closeGameSettings;
$("closeTools").onclick = closeGameTools;
$("closeTraining").onclick = closeTrainingArena;
$("flip").onclick = () => {
  orientation = orientation === "w" ? "b" : "w";
  render();
  save();
};
$("undo").onclick = undo;
$("trainingNext").onclick = nextTrainingDrill;
$("resign").onclick = () => {
  if (confirm("Resign this game?")) {
    cancel();
    ended = `${COLORS[player]} resigned. ${COLORS[player === "w" ? "b" : "w"]} wins.`;
    render();
    save();
  }
};
$("pause").onclick = () => {
  if (!clock.paused) {
    tick();
    if (ended) return;
    cancel();
    clock.paused = true;
  } else {
    clock.paused = false;
    clock.last = performance.now();
  }
  render();
  save();
  maybeEngine();
};
$("loadAny").onclick = () => load();
$("loadFen").onclick = () => load("fen");
$("loadPgn").onclick = () => load("pgn");
$("export").onclick = exportPgn;
$("restore").onclick = restore;
$("copyFen").onclick = async () => {
  const fen = game.fen();
  $("importText").value = fen;
  try {
    await navigator.clipboard.writeText(fen);
      $("importFeedback").textContent =
        "FEN copied. Paste it wherever you need it.";
    } catch {
      $("importFeedback").textContent =
        "FEN is ready in the import field. Copy it manually if needed.";
    }
};
$("cancelPromotion").onclick = () => $("promotion").close();
$("soundToggle").onclick = toggleSound;
restoreSettings();
applyGrandmasterMode();
applyBoardTheme();
applyPieceSet();
applyAccessibility();
settings = readSettings();
updateSoundToggle();
for (const key of SETUP)
  $(key).addEventListener("change", () => {
    if (key === "mode") applyGrandmasterMode();
    if (key === "boardTheme") applyBoardTheme();
    if (key === "pieceSet") applyPieceSet();
    if (["contrast", "pieceSize", "motion"].includes(key)) applyAccessibility();
    if (key === "trainingTheme") updateCoach();
    if (key === "sound") {
      settings.sound = $("sound").value;
      updateSoundToggle();
    }
    saveSettings();
  });
setClock();
render();
renderLibrary();
updateCoach();
$("hint").onclick = () =>
  reviewPly !== null
    ? null
    : settings.mode === "training"
      ? trainingHint()
      : search(true);
$("bestMoveCheck").onclick = bestMoveCheck;
$("reviewLast").onclick = reviewLastMove;
$("tablebase").onclick = checkTablebase;
$("analyseGame").onclick = analyseGame;
$("reviewFirstBoard").onclick = () => reviewTo(0);
$("reviewPrevBoard").onclick = () => review(-1);
$("reviewNextBoard").onclick = () => review(1);
$("reviewLastBoard").onclick = () => reviewTo(game.history().length);
$("rematch").onclick = () => {
  if (training?.kind === "guidedGame") startGuidedGame();
  else begin();
  closeGameMenu();
};
$("newGameMenu").onclick = openGameSettings;
$("openTraining").onclick = openTrainingArena;
$("flipMenu").onclick = () => {
  $("flip").click();
  closeGameMenu();
};
$("openTools").onclick = openGameTools;
for (const id of ["undo", "pause", "resign"])
  $(id).addEventListener("click", closeGameMenu);
document.addEventListener("pointerdown", (event) => {
  const menu = $("gameMenu");
  if (menu.open && !menu.contains(event.target)) closeGameMenu();
});
$("closeResult").onclick = () => $("gameResult").close();
$("rematchResult").onclick = () => {
  $("gameResult").close();
  if (training?.kind === "guidedGame") startGuidedGame();
  else begin();
};
$("newGameResult").onclick = () => {
  $("gameResult").close();
  openGameSettings();
};
$("analyseResult").onclick = analyseGame;
$("practiceKeyMoment").onclick = practiceKeyMoment;
$("reviewResult").onclick = () => {
  $("gameResult").close();
  reviewTo(0);
};
$("choosePgn").onclick = () => $("pgnFile").click();
$("pgnFile").onchange = async (e) => {
  const file = e.target.files?.[0];
  if (!file) return;
  const request = generation;
  const text = await file.text();
  if (request !== generation) return;
  $("importText").value = text;
  load("pgn");
  e.target.value = "";
};
$("nextDrill").onclick = () => {
  const report = coachReport(trainer);
  $("trainingTheme").value = report.weakest;
  startTraining(report.weakest, trainingFormat);
};
$("loadFreshPuzzle").onclick = startFreshPuzzle;
$("startGuidedGame").onclick = startGuidedGame;
$("practiceMyMistake").onclick = practicePersonalMistake;
$("whiteRepertoire").onclick = () => startRepertoire("w");
$("blackRepertoire").onclick = () => startRepertoire("b");
for (const button of document.querySelectorAll("[data-master-lesson]"))
  button.onclick = () => startMasterLesson(button.dataset.masterLesson);
$("trainChallengeFocus").onclick = () => {
  $("gameResult").close();
  startImprovementPlan();
};
$("trainingHint").onclick = trainingHint;
$("trainingRestart").onclick = () => {
  if (training?.kind === "guidedGame") startGuidedGame();
  else if (training) startTraining(training.puzzle.theme, training.format);
};
$("backupTraining").onclick = backupTraining;
$("restoreTrainingBackup").onclick = () => $("trainingBackupFile").click();
$("trainingBackupFile").onchange = async (event) => {
  await restoreTrainingBackup(event.target.files?.[0]);
  event.target.value = "";
};
for (const button of document.querySelectorAll("[data-training-track]"))
  button.onclick = () => {
    const theme = button.dataset.trainingTrack;
    $("trainingTheme").value = theme;
    startTraining(theme, trainingFormat);
  };
for (const button of document.querySelectorAll("[data-training-format]"))
  button.onclick = () => {
    trainingFormat = button.dataset.trainingFormat;
    updateCoach();
  };
$("resetTraining").onclick = () => {
  if (confirm("Reset all local training progress?")) {
    trainer = blankStats();
    saveTrainer();
    localStorage.removeItem(PERSONAL_PUZZLES_KEY);
    localStorage.removeItem(IMPROVEMENT_PLAN_KEY);
    training = null;
    ended = null;
    settings = readSettings();
    resetSelection();
    clearAnalysis();
    render();
    updateCoach();
  }
};
document.addEventListener("keydown", keyboardShortcuts);
setEngineStatus();
if ("serviceWorker" in navigator)
  navigator.serviceWorker.register("/sw.js").catch(() => {});
setInterval(tick, 100);
