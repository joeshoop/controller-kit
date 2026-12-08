import { execFile } from "node:child_process";
import { promisify } from "node:util";
import type { PluginServerContext } from "@getpaseo/plugin/server";
import type { PluginHookAgent, PluginHookContext } from "@getpaseo/plugin/server";

const run = promisify(execFile);
const ISSUE_KEY = /\b({{ISSUE_PREFIXES}})-\d+\b/i;
const notified = new Map<string, number>();
const DEDUPE_MS = 10 * 60 * 1000;

async function controllerId() {
  const { stdout } = await run("paseo", ["ls", "-g", "--label", "park=never", "--json"], { timeout: 30_000 });
  const agents: { id: string; name?: string; title?: string }[] = JSON.parse(stdout || "[]");
  return agents.find((a) => (a.name ?? a.title) === "Controller")?.id ?? null;
}

async function branchOf(cwd: string) {
  try {
    const { stdout } = await run("git", ["-C", cwd, "symbolic-ref", "--quiet", "--short", "HEAD"], { timeout: 10_000 });
    return stdout.trim();
  } catch {
    return "";
  }
}

async function notify(agent: PluginHookAgent, how: "closed" | "archived", context: PluginHookContext) {
  const now = Date.now();
  if (now - (notified.get(agent.id) ?? 0) < DEDUPE_MS) return;
  const controller = await controllerId();
  if (!controller || controller === agent.id) return;
  if (agent.parentAgentId && agent.parentAgentId !== controller) return;
  const key = (agent.title ?? "").match(ISSUE_KEY)?.[0] ?? (await branchOf(agent.cwd)).match(ISSUE_KEY)?.[0];
  if (!key && !agent.title?.trim()) return;
  const what = key ? key.toUpperCase() : "aside";
  notified.set(agent.id, now);
  await context.paseo.agents
    .ref(controller)
    .send(`Ended ${what} (${how}): ${agent.title ?? agent.cwd}. Follow ~/.claude/controller/up-next.md.`);
}

export default function contribute(server: PluginServerContext) {
  const offClosed = server.on("agent.closed", ({ agent }, context) => notify(agent, "closed", context));
  const offArchived = server.on("agent.archived", ({ agent }, context) => notify(agent, "archived", context));
  return () => {
    offClosed();
    offArchived();
  };
}
