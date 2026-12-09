import { execFileSync, spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";

export default function globalTeardown() {
  const projectRoot = path.resolve(__dirname, "../..");
  const serverFile = path.join(__dirname, "../test-results/phase13h-servers.json");
  if (fs.existsSync(serverFile)) {
    const servers = JSON.parse(fs.readFileSync(serverFile, "utf8")) as { backendPid?: number; frontendPid?: number };
    for (const pid of [servers.backendPid, servers.frontendPid]) {
      if (pid) spawnSync(process.env.ComSpec ?? "cmd.exe", ["/d", "/c", "taskkill", "/PID", String(pid), "/T", "/F"], { stdio: "ignore" });
    }
  }
  console.log("[phase13h] cleaning isolated fixtures");
  execFileSync(path.join(projectRoot, ".venv", "Scripts", "python.exe"), [path.join(projectRoot, "scripts", "phase13h_backend.py"), "--cleanup"], { cwd: projectRoot, stdio: "pipe" });
  console.log("[phase13h] isolated fixtures cleaned");
}
