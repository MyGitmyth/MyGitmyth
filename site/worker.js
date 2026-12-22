"use strict";
const runtimeURL = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/";
const ready = (async () => {
  importScripts(runtimeURL + "pyodide.js");
  const py = await loadPyodide({indexURL:runtimeURL});
  await py.loadPackage("sqlite3");
  const response = await fetch(new URL("python_bundle.json", self.location.href));
  if (!response.ok) throw new Error("Could not load project code");
  const bundle = await response.json();
  for (const [name, content] of Object.entries(bundle)) {
    const path = "/portfolio/" + name;
    py.FS.mkdirTree(path.slice(0,path.lastIndexOf("/")));
    py.FS.writeFile(path,content);
  }
  py.runPython("import sys; sys.path.insert(0, '/portfolio'); import browser_runtime");
  self.postMessage({ready:true});
  return py;
})();
ready.catch(e => self.postMessage({fatal:String(e)}));
let queue = Promise.resolve();
self.onmessage = e => {
  const request = e.data;
  queue = queue.then(async () => {
    try {
      const py = await ready;
      py.globals.set("_request_json",JSON.stringify(request));
      const result = JSON.parse(py.runPython("browser_runtime.dispatch_json(_request_json)"));
      self.postMessage({id:request.id,...result});
    } catch (error) {
      self.postMessage({id:request.id,status:500,body:{detail:"Browser runtime error: " + String(error)}});
    }
  });
};
