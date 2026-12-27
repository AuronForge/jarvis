import { ChildProcess, spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

export interface ManagedEngine {
  baseUrl: string;
  spawnedByCli: boolean;
  stop: () => void;
}

function findMonorepoRoot(): string {
  // packages/cli/dist -> ../../..
  const candidate = path.resolve(__dirname, "..", "..", "..");
  if (fs.existsSync(path.join(candidate, "engine"))) {
    return candidate;
  }
  return process.cwd();
}

function resolvePythonExecutable(repoRoot: string): string {
  const candidates =
    process.platform === "win32"
      ? [
          path.join(repoRoot, "engine", ".venv", "Scripts", "python.exe"),
          path.join(repoRoot, ".venv", "Scripts", "python.exe"),
          "python",
        ]
      : [
          path.join(repoRoot, "engine", ".venv", "bin", "python"),
          path.join(repoRoot, ".venv", "bin", "python"),
          "python3",
          "python",
        ];

  for (const candidate of candidates) {
    if (candidate === "python" || candidate === "python3" || fs.existsSync(candidate)) {
      return candidate;
    }
  }
  return "python";
}

async function isHealthy(baseUrl: string): Promise<boolean> {
  try {
    const res = await fetch(`${baseUrl}/api/health`, { signal: AbortSignal.timeout(1500) });
    return res.ok;
  } catch {
    return false;
  }
}

export async function ensureEngineRunning(portOverride?: number): Promise<ManagedEngine> {
  const host = process.env.PF_ENGINE_HOST || "127.0.0.1";
  const port = portOverride || Number(process.env.PF_ENGINE_PORT || "8765");
  const baseUrl = `http://${host}:${port}`;

  if (await isHealthy(baseUrl)) {
    return { baseUrl, spawnedByCli: false, stop: () => {} };
  }

  const repoRoot = findMonorepoRoot();
  const engineSrc = path.join(repoRoot, "engine", "src");
  const pythonExe = resolvePythonExecutable(repoRoot);

  const env: NodeJS.ProcessEnv = {
    ...process.env,
    PF_ENGINE_HOST: host,
    PF_ENGINE_PORT: String(port),
    PYTHONPATH: process.env.PYTHONPATH ? `${engineSrc}${path.delimiter}${process.env.PYTHONPATH}` : engineSrc,
  };

  let stderrTail = "";
  const child: ChildProcess = spawn(
    pythonExe,
    ["-m", "uvicorn", "productforge_engine.api.app:app", "--host", host, "--port", String(port)],
    {
      cwd: repoRoot,
      env,
      stdio: ["ignore", "pipe", "pipe"],
    }
  );

  child.stderr?.on("data", (chunk: Buffer) => {
    stderrTail = (stderrTail + chunk.toString("utf-8")).slice(-2000);
  });

  const stop = () => {
    if (!child.killed) {
      child.kill();
    }
  };

  const deadline = Date.now() + 20_000;
  while (Date.now() < deadline) {
    if (child.exitCode !== null) {
      throw new Error(`Engine Python encerrou inesperadamente (exit ${child.exitCode}).\n${stderrTail}`);
    }
    if (await isHealthy(baseUrl)) {
      return { baseUrl, spawnedByCli: true, stop };
    }
    await new Promise((r) => setTimeout(r, 350));
  }

  stop();
  throw new Error(`Timeout aguardando Core Engine em ${baseUrl}.\n${stderrTail}`);
}

export function openInBrowser(url: string): void {
  if (process.platform === "win32") {
    spawn("cmd", ["/c", "start", "", url], { detached: true, stdio: "ignore" }).unref();
  } else if (process.platform === "darwin") {
    spawn("open", [url], { detached: true, stdio: "ignore" }).unref();
  } else {
    spawn("xdg-open", [url], { detached: true, stdio: "ignore" }).unref();
  }
}
