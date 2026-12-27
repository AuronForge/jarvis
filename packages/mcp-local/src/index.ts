#!/usr/bin/env node
/**
 * Jarvis Local MCP Server (stdio transport).
 *
 * Bridges MCP clients (Antigravity, Claude Code, Gemini CLI, Codex, Cursor) over stdio
 * to the Jarvis Core Engine Streamable HTTP MCP endpoint (`/api/mcp`).
 *
 * - If `JARVIS_ENGINE_URL` is set, connects directly to that remote/local Jarvis server.
 * - Otherwise auto-detects or spawns the local Python Core Engine cleanly and stops it on exit.
 * - NEVER writes non-JSON-RPC output to stdout (all diagnostics go to stderr).
 */

import { ChildProcess, spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import readline from "node:readline";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

interface ManagedEngine {
  baseUrl: string;
  spawnedByMcp: boolean;
  stop: () => void;
}

function logErr(msg: string): void {
  process.stderr.write(`[jarvis-mcp] ${msg}\n`);
}

function findMonorepoRoot(): string {
  // packages/mcp-local/dist -> ../../..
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

async function connectOrSpawnEngine(): Promise<ManagedEngine> {
  const explicitUrl = process.env.JARVIS_ENGINE_URL?.trim();
  if (explicitUrl) {
    const normalized = explicitUrl.replace(/\/+$/, "");
    return { baseUrl: normalized, spawnedByMcp: false, stop: () => {} };
  }

  const host = process.env.PF_ENGINE_HOST || "127.0.0.1";
  const port = Number(process.env.PF_ENGINE_PORT || "8765");
  const baseUrl = `http://${host}:${port}`;

  if (await isHealthy(baseUrl)) {
    return { baseUrl, spawnedByMcp: false, stop: () => {} };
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

  child.stdout?.resume();
  child.stderr?.on("data", (chunk: Buffer) => {
    stderrTail = (stderrTail + chunk.toString("utf-8")).slice(-2000);
  });

  const stop = () => {
    if (!child.killed) {
      try {
        child.kill();
      } catch {
        // ignore cleanup errors
      }
    }
  };

  const deadline = Date.now() + 25_000;
  while (Date.now() < deadline) {
    if (child.exitCode !== null) {
      throw new Error(`Jarvis Core Engine exited early (code ${child.exitCode}).\n${stderrTail}`);
    }
    if (await isHealthy(baseUrl)) {
      return { baseUrl, spawnedByMcp: true, stop };
    }
    await new Promise((r) => setTimeout(r, 350));
  }

  stop();
  throw new Error(`Timed out waiting for Jarvis Core Engine at ${baseUrl}.\n${stderrTail}`);
}

let enginePromise: Promise<ManagedEngine> | null = null;
let resolvedEngine: ManagedEngine | null = null;

function getEngine(): Promise<ManagedEngine> {
  if (!enginePromise) {
    enginePromise = connectOrSpawnEngine().then((eng) => {
      resolvedEngine = eng;
      return eng;
    });
  }
  return enginePromise;
}

function writeJsonRpc(payload: unknown): void {
  process.stdout.write(`${JSON.stringify(payload)}\n`);
}

async function handleLine(line: string): Promise<void> {
  const trimmed = line.trim();
  if (!trimmed) return;

  let parsed: Record<string, unknown>;
  try {
    parsed = JSON.parse(trimmed) as Record<string, unknown>;
  } catch (err) {
    writeJsonRpc({
      jsonrpc: "2.0",
      id: null,
      error: { code: -32700, message: `Parse error: ${err instanceof Error ? err.message : String(err)}` },
    });
    return;
  }

  const reqId = Object.prototype.hasOwnProperty.call(parsed, "id") ? parsed.id : undefined;

  try {
    const engine = await getEngine();
    const headers: Record<string, string> = {
      "Content-Type": "application/json",
      Accept: "application/json",
    };
    const apiToken = process.env.JARVIS_API_TOKEN?.trim();
    if (apiToken) {
      headers.Authorization = `Bearer ${apiToken}`;
    }

    const rpcEndpoint =
      engine.baseUrl.endsWith("/api/mcp") || engine.baseUrl.endsWith("/api/jsonrpc")
        ? engine.baseUrl
        : `${engine.baseUrl}/api/jsonrpc`;

    const res = await fetch(rpcEndpoint, {
      method: "POST",
      headers,
      body: JSON.stringify(parsed),
    });

    if (res.status === 202 || res.status === 204) {
      // Notification accepted; MCP spec expects no stdout response
      return;
    }

    const text = await res.text();
    if (!text.trim()) {
      return;
    }

    try {
      const jsonResp = JSON.parse(text);
      writeJsonRpc(jsonResp);
    } catch {
      if (reqId !== undefined) {
        writeJsonRpc({
          jsonrpc: "2.0",
          id: reqId,
          error: { code: -32603, message: `Invalid response from engine (${res.status}): ${text.slice(0, 300)}` },
        });
      }
    }
  } catch (err) {
    const msg = err instanceof Error ? err.message : String(err);
    logErr(`Request failed: ${msg}`);
    if (reqId !== undefined) {
      writeJsonRpc({
        jsonrpc: "2.0",
        id: reqId,
        error: { code: -32603, message: msg },
      });
    }
  }
}

let queue: Promise<void> = Promise.resolve();
let closing = false;

function cleanupAndExit(code = 0): void {
  if (closing) return;
  closing = true;
  if (resolvedEngine?.spawnedByMcp) {
    resolvedEngine.stop();
  }
  process.exit(code);
}

process.on("SIGINT", () => cleanupAndExit(0));
process.on("SIGTERM", () => cleanupAndExit(0));

const rl = readline.createInterface({
  input: process.stdin,
  crlfDelay: Infinity,
});

rl.on("line", (line) => {
  queue = queue.then(() => handleLine(line));
});

rl.on("close", () => {
  queue.finally(() => cleanupAndExit(0));
});
