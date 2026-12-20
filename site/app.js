const THEME_WORDS = {
  "love and romantic attachment": ["love", "loved", "lover", "heart", "kiss", "beloved", "romance", "affection"],
  "betrayal and broken trust": ["betray", "betrayed", "betrayal", "trust", "trusted", "lied", "lie", "cheat", "deceived", "false"],
  "identity and self-discovery": ["myself", "identity", "who", "become", "self", "name"],
  "exile and isolation": ["alone", "lonely", "exile", "abandoned", "isolated", "away", "lost"],
  "death and mortality": ["death", "dead", "die", "dying", "grave", "mortal", "kill"],
  "guilt and moral responsibility": ["guilt", "guilty", "shame", "blame", "sorry", "wrong", "sin"],
  "desire and obsession": ["desire", "want", "obsessed", "lust", "crave", "hunger", "longing"],
  "fear and uncertainty": ["fear", "afraid", "scared", "terror", "dread", "uncertain", "worry"],
  "hope and redemption": ["hope", "forgive", "redemption", "mercy", "save", "light"],
  "suffering and grief": ["pain", "suffer", "grief", "cry", "tears", "sorrow", "hurt", "mourn"],
  "power and corruption": ["power", "corrupt", "money", "greed", "control", "bribe"],
  "faith and spirituality": ["god", "faith", "pray", "prayer", "soul", "heaven", "church"],
  "freedom and imprisonment": ["free", "freedom", "prison", "trapped", "cage", "bound", "chains"],
  "memory and nostalgia": ["remember", "memory", "past", "once", "nostalgia", "forgot"],
  "transformation and personal growth": ["change", "changed", "grew", "become", "transform", "learn"],
};

const EMOTION_WORDS = {
  sadness: ["sad", "grief", "cry", "tears", "sorrow", "mourn", "lonely"],
  fear: ["fear", "afraid", "scared", "terror", "dread", "anxious", "worry"],
  anger: ["anger", "angry", "rage", "hate", "furious", "mad"],
  disgust: ["disgust", "shame", "sick", "vile", "filthy", "revolted"],
  joy: ["joy", "happy", "glad", "delight", "hope"],
  surprise: ["shock", "sudden", "wonder", "amazed"],
};

const STOP = new Set("a an the and or but if of to in on for with as at by from is was were be been being it this that these those i me my we our you your he she they them his her their not no so than then there here what which who whom whose into over after before about now live kept someone".split(" "));

let passages = [];

function esc(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function tokens(text) {
  return text
    .toLowerCase()
    .replace(/[^a-z\s']/g, " ")
    .split(/\s+/)
    .filter((word) => word.length > 2 && !STOP.has(word));
}

function inferLabels(text, table) {
  const words = new Set(
    text.toLowerCase().replace(/[^a-z\s']/g, " ").split(/\s+/).filter(Boolean)
  );
  return Object.entries(table)
    .map(([label, keys]) => [label, keys.filter((key) => words.has(key)).length])
    .filter(([, hits]) => hits > 0)
    .sort((a, b) => b[1] - a[1])
    .map(([label]) => label);
}

function distinct(list) {
  const best = new Map();
  for (const passage of list) {
    const id = `${passage.canto}:${passage.start}`;
    const prev = best.get(id);
    if (
      !prev ||
      Number(passage.curated) > Number(prev.curated) ||
      (passage.curated === prev.curated && passage.score > prev.score) ||
      (passage.curated === prev.curated && passage.score === prev.score && passage.end > prev.end)
    ) {
      best.set(id, passage);
    }
  }
  return [...best.values()];
}

function matchConfession(confession) {
  const querySet = new Set(tokens(confession));
  const themes = inferLabels(confession, THEME_WORDS);
  const emotions = inferLabels(confession, EMOTION_WORDS);

  return distinct(passages)
    .map((passage) => {
      const passageSet = new Set(tokens(passage.text));
      let overlap = 0;
      for (const word of querySet) {
        if (passageSet.has(word)) overlap += 1;
      }
      const themeHits = passage.themes.filter((theme) => themes.includes(theme)).length;
      const emotionHit = emotions.includes(passage.emotion) ? 1 : 0;
      const score =
        themeHits * 4.2 +
        emotionHit * 2.1 +
        overlap * 1.3 +
        (passage.curated ? 0.6 : 0) +
        passage.score / 100;
      return { passage, score, themeHits, overlap };
    })
    .filter((row) => row.themeHits > 0 || row.overlap > 0)
    .sort((a, b) => b.score - a.score)
    .slice(0, 3);
}

function verseHtml(passage) {
  return `<div class="verse">${passage.lines.map((line) => `<p>${esc(line)}</p>`).join("")}</div>`;
}

function renderReply(results) {
  const reply = document.getElementById("reply");

  if (!results.length) {
    reply.innerHTML = `<p class="silence">No verse comes through. Try naming the feeling more plainly.</p>`;
    return;
  }

  const [first, ...rest] = results;
  reply.innerHTML = `
    <p class="silence">A voice answers from the other side.</p>
    ${verseHtml(first.passage)}
    <p class="canto">Inferno, canto ${first.passage.canto}</p>
    ${rest.length ? `<div class="more">${rest.map((row) => `
      <p>${esc(row.passage.lines[0])}</p>
    `).join("")}</div>` : ""}
  `;
}

async function load() {
  const response = await fetch("data/passages.json");
  passages = await response.json();
  passages.forEach((passage) => {
    passage.text = passage.lines.join(" ");
  });

  const form = document.getElementById("confess-form");
  const field = document.getElementById("confession");
  field.value = sessionStorage.getItem("confession") || "";

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const text = field.value.trim();
    if (!text) return;
    sessionStorage.setItem("confession", text);
    renderReply(matchConfession(text));
  });
}

load().catch(() => {
  document.getElementById("reply").innerHTML =
    `<p class="silence">The book will not open unless this folder is served locally.</p>`;
});
