// Planning only. No access to study packets, ratings or model APIs.
import assert from 'node:assert/strict';
import { pathToFileURL } from 'node:url';

const trials = 2000, draws = 1000, seed = 20261226;
const support = [-2.5, -1.5, -0.5, 0.5, 1.5, 2.5];
const probabilities = [.12, .15, .23, .23, .15, .12];

function generator(start) {
  let state = start >>> 0;
  return () => {
    state = (state + 0x6D2B79F5) >>> 0;
    let t = Math.imul(state ^ state >>> 15, 1 | state);
    t ^= t + Math.imul(t ^ t >>> 7, 61 | t);
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}

function noise(rng) {
  let p = rng();
  for (let i = 0; i < support.length - 1; i++) {
    p -= probabilities[i];
    if (p < 0) return support[i];
  }
  return support.at(-1);
}

export function retention(output, rating, packets) {
  // Two contrasted arms. Each requires one output and both original ratings.
  return (output * rating ** 2) ** (2 * packets);
}

export function interval(values, rng, n = draws) {
  if (values.length < 2) return null;
  const means = new Float64Array(n);
  const size = values.length;
  for (let b = 0; b < n; b++) {
    let sum = 0;
    for (let j = 0; j < size; j++) sum += values[Math.floor(rng() * size)];
    means[b] = sum / size;
  }
  means.sort();
  const quantile = p => {
    const pos = p * (n - 1), left = Math.floor(pos);
    return means[left] + (pos - left) * (means[Math.ceil(pos)] - means[left]);
  };
  return [quantile(.025), quantile(.975)];
}

const round = x => Number(x.toFixed(5));

function scenario(types, icc, rating, selective) {
  // Common random numbers within a scenario. Translation by 0.5 gives
  // the alternative with exactly the same ranks and missingness.
  const sample = generator(seed), boot = generator(seed + 1);
  let singles = 0, pairs = 0;
  const stats = [{}, {}];
  for (let i = 0; i < trials; i++) {
    const families = [], groups = [];
    for (let g = 0; g < types; g++) {
      const packets = g % 2 + 1;
      const shared = noise(sample);
      let total = 0, count = 0;
      for (let j = 0; j < 3; j++) {
        // Two families share the type draw with probability ICC.
        const common = sample() < Math.sqrt(icc);
        const independent = noise(sample);
        const diff = common ? shared : independent;
        const r = selective ? (diff < 0 ? .96 : 1) : rating;
        if (sample() >= retention(.99, r, packets)) continue;
        if (packets === 1) singles++;
        else pairs++;
        families.push(diff);
        // Multiples of six keep all group means exact until final division.
        total += 6 * diff;
        count++;
      }
      if (count) groups.push(total / count);
    }
    for (const [index, values] of [families, groups].entries()) {
      const scale = index === 0 ? 1 : 6;
      const ci = interval(values, boot);
      assert.ok(ci);
      const row = stats[index];
      const add = (k, v) => { row[k] = (row[k] ?? 0) + Number(v); };
      add('retained_units', values.length);
      add('bias', values.reduce((x, y) => x + y, 0) / values.length / scale);
      add('coverage_95', ci[0] <= 0 && ci[1] >= 0);
      add('null_positive', ci[0] > 0);
      add('positive_at_half_point', ci[0] > -.5 * scale);
    }
  }
  const summarize = s => Object.fromEntries(Object.entries(s).map(([k,v]) => [k, round(v/trials)]));
  return {types, families: 3 * types, icc, rating: selective ? 'selective' : rating,
    retained_singles: round(singles / trials), retained_pairs: round(pairs / trials),
    family: summarize(stats[0]), equal_type: summarize(stats[1])};
}

export function checks() {
  assert.equal(retention(1,1,2), 1);
  assert.equal(retention(1,0,1), 0);
  assert.ok(Math.abs(retention(.99,.98,1)**2 - retention(.99,.98,2)) < 1e-12);
  assert.equal(interval([1], generator(seed)), null);
  assert.deepEqual(interval([1,1,1],generator(seed)), [1,1]);
  assert.deepEqual(interval([-1,1],generator(seed)), [-1,1]);
  assert.ok(Math.abs(probabilities.reduce((a,b)=>a+b) - 1) < 1e-12);
  assert.ok(Math.abs(support.reduce((s,x,i)=>s + probabilities[i]*x*x,0) - 2.29) < 1e-12);
  for (const x of support) assert.ok(x >= -4 && x + .5 <= 4);
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  checks();
  if (!process.argv.includes('--check')) {
    const cells = [[26,0,.99,false],[26,.25,.99,false],[26,.5,.99,false],
      [26,.25,.98,false],[26,.25,.98,true],[48,.25,.99,false]];
    console.log(JSON.stringify({scope:'Synthetic design sensitivity only', seed, trials, draws,
      support, probabilities, output_probability:.99, cells:cells.map(args => scenario(...args))}, null, 2));
  }
}
