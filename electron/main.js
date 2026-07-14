const { app, BrowserWindow } = require("electron");
const { spawn } = require("node:child_process");
const path = require("node:path");

const REPO_ROOT = path.join(__dirname, "..");
const BACKEND_URL = "http://127.0.0.1:8765";
const DEV_URL = process.env.ELECTRON_START_URL;

let backendProcess = null;
let mainWindow = null;

function startBackend() {
  const pythonCmd = process.platform === "win32" ? "python" : "python3";
  backendProcess = spawn(
    pythonCmd,
    ["-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8765"],
    { cwd: REPO_ROOT }
  );
  backendProcess.stdout.on("data", (d) => process.stdout.write(`[backend] ${d}`));
  backendProcess.stderr.on("data", (d) => process.stderr.write(`[backend] ${d}`));
  backendProcess.on("exit", (code) => {
    console.log(`[backend] exited with code ${code}`);
    backendProcess = null;
  });
}

async function waitForBackend(timeoutMs = 20000) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    try {
      const res = await fetch(BACKEND_URL + "/api/health");
      if (res.ok) return true;
    } catch (err) {
      // not up yet
    }
    await new Promise((r) => setTimeout(r, 300));
  }
  return false;
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1440,
    height: 940,
    backgroundColor: "#0f1420",
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
    },
  });

  if (DEV_URL) {
    mainWindow.loadURL(DEV_URL);
    mainWindow.webContents.openDevTools();
  } else {
    mainWindow.loadFile(path.join(REPO_ROOT, "dist", "index.html"));
  }

  mainWindow.webContents.on("console-message", (_event, level, message) => {
    console.log(`[renderer] ${message}`);
  });
}

app.whenReady().then(async () => {
  if (!DEV_URL) {
    startBackend();
    const up = await waitForBackend();
    if (!up) {
      console.error("Backend did not become ready in time - launching UI anyway.");
    }
  }
  createWindow();

  app.on("activate", () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on("window-all-closed", () => {
  if (backendProcess) backendProcess.kill();
  if (process.platform !== "darwin") app.quit();
});

app.on("before-quit", () => {
  if (backendProcess) backendProcess.kill();
});
