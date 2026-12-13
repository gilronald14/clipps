// Run with node tools/phase23-feedback-screen.mjs
// A retrieval control. Labels and held-out cases were authored together and require independent review.
import { performance } from 'node:perf_hooks';
const corpus = [
  [
    "highlight",
    "Illuminate every spoken token as the mouth utters it",
    "fix the caption make it like every word that is talk about is being highlighted",
    "keep the entire subtitle visible but colour the syllable he's saying"
  ],
  [
    "progressive",
    "uncover each word as speech happens",
    "The caption is stationary what I mean is it put all the captions instead follow what it says also the graphical output its so simple",
    "let bits of the sentence pop up when she says them"
  ],
  [
    "plain",
    "make subtitles remain still and stop the animation",
    "I don't want the letters dancing around any more",
    "leave the whole line up without effects"
  ],
  [
    "small",
    "reduce the size of the subtitles",
    "the text is massive can we tone that down",
    "make the writing less huge"
  ],
  [
    "large",
    "increase size of the captions",
    "cant read the tiny writing on my phone",
    "could the words be bigger"
  ],
  [
    "full",
    "wide shot show the full frame",
    "stop chopping his hands out of the shot",
    "pull the camera back"
  ],
  [
    "neutral",
    "remove the blurry padding use a solid background",
    "that smeared stuff behind him is distracting",
    "solid bars instead of that fuzz"
  ],
  [
    "no_graphics",
    "remove all motion graphics",
    "ditch the diagram",
    "can we lose those floating charts"
  ],
  [
    "no_broll",
    "remove the cutaway footage",
    "stay on the person talking dont cut to other footage",
    "lose the stock inserts"
  ],
  [
    "no_music",
    "remove the background music",
    "kill the soundtrack just keep the talking",
    "no tune underneath please"
  ],
  [
    "quiet_music",
    "lower the volume of the music bed",
    "the track drowns him out",
    "keep the tune but turn it down"
  ],
  [
    "graphics",
    "make the diagram more detailed",
    "give that chart a clearer visual explanation",
    "the graphic looks too basic"
  ],
  [
    "unsupported",
    "apply color correction and remove dialogue noise",
    "make the colors warmer",
    "replace the background with a beach"
  ],
  [
    "ambiguous",
    "make it better",
    "this feels off",
    "make it more professional"
  ],
  [
    "conflict",
    "turn the music off but also keep the music",
    "lose the subtitles actually keep them",
    "make the words bigger and smaller"
  ],
  [
    "mixed",
    "make subtitles bigger and take off the music",
    "turn the tune down and leave the camera wide",
    "grow the lettering and colour each word in time"
  ]
];
function grams(text) {
    const words = text.toLowerCase().match(/[a-z]+/g) || [];
    return new Set(words.flatMap(word => Array.from({length: word.length - 2}, (_, i) => word.slice(i, i + 3))));
}
const index = corpus.map(([label, example]) => [label, grams(example)]);
const threshold = 0.18;
const margin = 0.035;
const rows = [];
const started = performance.now();
for (const [expected, , ...cases] of corpus) {
    for (const feedback of cases) {
        const query = grams(feedback);
        const scores = index.map(([label, reference]) => [
            label,
            [...query].filter(gram => reference.has(gram)).length / Math.sqrt(query.size * reference.size)
        ]).sort((a, b) => b[1] - a[1]);
        const [[winner, score], [, second]] = scores;
        const actual = score >= threshold && score - second >= margin ? winner : 'abstain';
        rows.push({feedback, expected, actual});
    }
}
console.log(JSON.stringify({cases: rows.length, correct: rows.filter(row => row.expected === row.actual).length,
    incorrect: rows.filter(row => row.expected !== row.actual && row.actual !== 'abstain').length,
    abstained: rows.filter(row => row.actual === 'abstain').length, elapsedMs: performance.now() - started, rows}, null, 2));
