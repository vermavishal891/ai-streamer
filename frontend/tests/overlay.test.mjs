import assert from "node:assert/strict";

import { formatTimer, overlayViewModel, shouldSpeakCommentary } from "../lib/overlay.mjs";

assert.equal(formatTimer(3725), "01:02:05");

const vm = overlayViewModel({
  personality: { name: "The Tryhard Coach" },
  game: { title: "Neon Runner" },
  games_played: 3,
  deaths: 9,
  best_score: 200,
  chat_highlights: ["viewer: !game"],
});

assert.equal(vm.personalityName, "The Tryhard Coach");
assert.equal(vm.gameTitle, "Neon Runner");
assert.equal(vm.stats, "3 games | 9 deaths | best 200");
assert.deepEqual(vm.chatHighlights, ["viewer: !game"]);
assert.equal(shouldSpeakCommentary("", "Fresh commentary"), true);
assert.equal(shouldSpeakCommentary("Fresh commentary", "Fresh commentary"), false);
assert.equal(shouldSpeakCommentary("", ""), false);

console.log("frontend overlay tests passed");
