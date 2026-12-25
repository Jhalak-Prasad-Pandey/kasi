// Runs functions of web/kasi.js for the Python tests. Reads [[name, ...arguments], ...] from
// standard input and writes the list of results; a thrown error becomes { error: message }.
const Kasi = require("../web/kasi.js");
const EXAMPLES = require("../web/examples.js");

const functions = {
  ...Kasi,
  readBytes(hex) {
    const bytes = Uint8Array.from(Buffer.from(hex, "hex"));
    return Kasi.readCases(Kasi.decodeText(bytes.buffer));
  },
  exampleCases(name) {
    const { labelled, unlabelled } = EXAMPLES[name];
    return { labelled: labelled.map(([score, right]) => [score, Boolean(right)]), unlabelled };
  },
};

const calls = JSON.parse(require("fs").readFileSync(0, "utf8"));
const results = calls.map(([name, ...args]) => {
  try {
    return functions[name](...args);
  } catch (error) {
    return { error: error.message };
  }
});
process.stdout.write(JSON.stringify(results));
