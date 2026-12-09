// modules/index.js · the shell's own modules, in the order the picker lists them. A sim adds its own through sim.json "modules":
// ["<id>", …], each at <sim folder>/modules/<id>.js (read through the /file door). The contract is MODULES.md.
import about from './about.js';
import readouts from './readouts.js';
import plot from './plot.js';
import params from './params.js';
import checks from './checks.js';
import presets from './presets.js';
import hardware from './hardware.js';
import livereads from './livereads.js';
import liveplot from './liveplot.js';
import livekeys from './livekeys.js';
import simmove from './simmove.js';
export const SHELL = [about, readouts, plot, params, checks, presets, hardware, livereads, liveplot, livekeys, simmove];
