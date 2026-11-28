/* User-owned Python runs in this browser worker, never on the FastAPI server. */
self.onmessage = async ({data}) => {
  let output = '';
  const append = line => { if (output.length < 20000) output += String(line).slice(0, 20000-output.length) + '\n'; };
  try {
    importScripts('https://cdn.jsdelivr.net/pyodide/v0.27.7/full/pyodide.js');
    const py = await loadPyodide();
    const lines = data.input ? data.input.replace(/\r\n/g, '\n').split('\n') : [];
    py.setStdout({batched: append});
    py.setStderr({batched: append});
    py.setStdin({stdin: () => lines.length ? lines.shift() : null});
    self.postMessage({type:'ready'});
    await py.runPythonAsync(data.code);
    self.postMessage({type:'done',output});
  } catch (e) { self.postMessage({type:'done',output:output + String(e).slice(0, 20000)}); }
};
