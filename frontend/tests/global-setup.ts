import { spawn } from "node:child_process";
import fs from "node:fs";
import { execFileSync } from "node:child_process";
import path from "node:path";
import { phase13hPorts } from "./phase13h-ports";

async function waitFor(url: string) {
  const deadline = Date.now() + 120_000;
  while (Date.now() < deadline) {
    try {
      const response = await fetch(url);
      if (response.ok || response.status < 500) return;
    } catch { /* server is still starting */ }
    await new Promise((resolve) => setTimeout(resolve, 500));
  }
  throw new Error(`Phase 13H server did not become ready: ${url}`);
}

export default async function globalSetup() {
  const projectRoot = path.resolve(__dirname, "../..");
  console.log("[phase13h] preparing isolated fixtures");
  execFileSync(path.join(projectRoot, ".venv", "Scripts", "python.exe"), [path.join(projectRoot, "scripts", "phase13h_backend.py"), "--prepare"], { cwd: projectRoot, stdio: "pipe" });
  const resultDirectory = path.join(__dirname, "../test-results");
  fs.mkdirSync(resultDirectory, { recursive: true });
  const backendOut = fs.openSync(path.join(resultDirectory, "phase13h-backend.log"), "a");
  const frontendOut = fs.openSync(path.join(resultDirectory, "phase13h-frontend.log"), "a");
  const { backendPort, frontendPort } = phase13hPorts();
  const backendUrl = `http://127.0.0.1:${backendPort}`;
  const frontendUrl = `http://127.0.0.1:${frontendPort}`;
  const experimentalEnvironment = process.env.PHASE14H2_EXPERIMENTAL === "1"
    ? { EXPERIMENTAL_CORE_AI_ENABLED: "true", EXPERIMENTAL_SCREENING_ENABLED: "true", EXPERIMENTAL_INTEGRITY_ENABLED: "true" }
    : {};
  const backend = spawn(path.join(projectRoot, ".venv", "Scripts", "python.exe"), [path.join(projectRoot, "scripts", "phase13h_backend.py"), "--server", "--host", "127.0.0.1", "--port", String(backendPort)], { cwd: projectRoot, detached: true, windowsHide: true, env: { ...process.env, ...experimentalEnvironment }, stdio: ["ignore", backendOut, backendOut] });
  const frontend = spawn(process.execPath, [path.join(projectRoot, "frontend", "node_modules", "next", "dist", "bin", "next"), "start", "-H", "127.0.0.1", "-p", String(frontendPort)], { cwd: path.join(projectRoot, "frontend"), windowsHide: true, env: { ...process.env, BACKEND_API_BASE_URL: backendUrl }, stdio: ["ignore", frontendOut, frontendOut] });
  frontend.on("error", (error) => console.error(`[phase13h] frontend server failed to spawn: ${error.message}`));
  backend.unref();
  fs.writeFileSync(path.join(resultDirectory, "phase13h-servers.json"), JSON.stringify({ backendPid: backend.pid, frontendPid: frontend.pid, backendPort, frontendPort }), "utf8");
  await waitFor(`${backendUrl}/health`);
  await waitFor(`${frontendUrl}/`);
  console.log("[phase13h] isolated fixtures ready");
}
