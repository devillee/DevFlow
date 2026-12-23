import { setTimeout as delay } from "node:timers/promises";
import { parseArgs as parseOptions } from "node:util";
import {
  GhGitHubReader,
  WatcherQueryError,
  discoverStack,
  resolveContext,
} from "./github.ts";
import {
  runQueued,
  runSimple,
  statusQueryVerdict,
  verdictFactory,
  type WatchClock,
} from "./policy.ts";
import { renderJson, renderPretty } from "./render.ts";
import type * as T from "./types.ts";
import { nonEmpty, parsePrNumber } from "./types.ts";
export interface CliOptions {
  readonly owner: string | null;
  readonly repo: string | null;
  readonly pr: T.PrNumber | null;
  readonly mode: T.WatchMode;
  readonly stackPrs: readonly T.PrNumber[];
  readonly statusOnly: boolean;
  readonly pretty: boolean;
  readonly polling: T.PollingOptions;
}
class InvalidArgumentError extends Error {}

function positiveNumber(value: string, option: string): number {
  const parsed = Number(value);
  if (!Number.isFinite(parsed) || parsed <= 0)
    throw new InvalidArgumentError(
      `option '--${option} <seconds>' argument '${value}' is invalid: must be greater than zero`
    );
  return parsed;
}
function nonNegativeNumber(value: string): number {
  const parsed = Number(value);
  if (!Number.isFinite(parsed) || parsed < 0)
    throw new InvalidArgumentError("must be zero or greater");
  return parsed;
}
function positiveInteger(value: string): number {
  const parsed = Number(value);
  if (!Number.isInteger(parsed) || parsed <= 0)
    throw new InvalidArgumentError("must be a positive integer");
  return parsed;
}
function prNumber(value: string): T.PrNumber {
  try {
    return parsePrNumber(Number(value.replace(/^#/, "")));
  } catch {
    throw new InvalidArgumentError("must be a positive integer");
  }
}
function stackPrList(value: string): T.NonEmpty<T.PrNumber> {
  const numbers = value.split(",").map((part) => prNumber(part.trim()));
  if (new Set(numbers).size !== numbers.length)
    throw new InvalidArgumentError("contains a duplicate PR");
  const parsed = nonEmpty(numbers);
  if (parsed === null) throw new InvalidArgumentError("cannot be empty");
  return parsed;
}
const HELP = `Usage: watch-pr [options]
Watch one pull request, a connected stack, or an immutable queued stack.
JSON (NDJSON while polling) is the default; --pretty renders human text.

  --owner <owner> --repo <repo> --pr <number>  Select a GitHub PR
  --stack                                      Watch the connected open stack
  --queued-stack [--stack-prs <n,...>]         Watch a frozen bottom-to-top queue
  --interval <seconds>                         Poll interval (default 60)
  --sweep-interval <seconds>                   Whole-stack sweep (default 300)
  --timeout <seconds>                          Deadline (default 0, disabled)
  --max-query-errors <count>                   Consecutive error budget (default 5)
  --status-only                                Print one status and exit
  --allow-draft                                Ignore the draft merge gate
  --pretty                                     Render human-readable output
  -h, --help                                   Show this help
`;

export function parseArgs(
  argv: readonly string[],
  io: Pick<CliRuntime, "stdout" | "stderr">
): CliOptions | null {
  const flag = { type: "boolean", default: false } as const;
  const value = { type: "string" } as const;
  const { values } = parseOptions({
    args: [...argv],
    options: {
      owner: value,
      repo: value,
      pr: value,
      stack: flag,
      "queued-stack": flag,
      "stack-prs": value,
      interval: value,
      "sweep-interval": value,
      timeout: value,
      "max-query-errors": value,
      "status-only": flag,
      "allow-draft": flag,
      pretty: flag,
      help: { type: "boolean", short: "h" },
    },
  });
  if (values.help) {
    io.stdout(HELP);
    return null;
  }
  if (values.stack && values["queued-stack"])
    throw new InvalidArgumentError("--stack conflicts with --queued-stack");
  if (values["stack-prs"] !== undefined && !values["queued-stack"])
    throw new InvalidArgumentError("--stack-prs requires --queued-stack");

  return {
    owner: values.owner ?? null,
    repo: values.repo ?? null,
    pr: values.pr === undefined ? null : prNumber(values.pr),
    mode: values["queued-stack"] ? "queued-stack" : values.stack ? "stack" : "single",
    stackPrs: values["stack-prs"] === undefined ? [] : stackPrList(values["stack-prs"]),
    statusOnly: values["status-only"],
    pretty: values.pretty,
    polling: {
      interval: positiveNumber(values.interval ?? "60", "interval"),
      sweepInterval: positiveNumber(values["sweep-interval"] ?? "300", "sweep-interval"),
      timeout: nonNegativeNumber(values.timeout ?? "0"),
      maxQueryErrors: positiveInteger(values["max-query-errors"] ?? "5"),
      allowDraft: values["allow-draft"],
    },
  };
}
export interface CliRuntime {
  readonly reader: T.GitHubReader;
  readonly clock: WatchClock;
  readonly stdout: (value: string) => void;
  readonly stderr: (value: string) => void;
}
function realRuntime(): CliRuntime {
  return {
    reader: new GhGitHubReader(),
    clock: {
      now: () => performance.now() / 1_000,
      observedAt: () => new Date().toISOString(),
      sleep: async (seconds) => {
        await delay(seconds * 1_000);
      },
    },
    stdout: (value) => process.stdout.write(value),
    stderr: (value) => process.stderr.write(value),
  };
}
export async function main(
  argv: readonly string[],
  runtime: CliRuntime = realRuntime()
): Promise<number> {
  let options: CliOptions | null;
  try {
    options = parseArgs(argv, runtime);
  } catch (error) {
    if (!(error instanceof InvalidArgumentError || error instanceof TypeError))
      throw error;
    runtime.stderr(`error: ${error.message}\n`);
    return 64;
  }
  if (options === null) return 0;
  const render = options.pretty ? renderPretty : renderJson;
  const emit = (verdict: T.ProgressVerdict): void =>
    runtime.stdout(render(verdict));
  let contexts: T.NonEmpty<T.PrContext>;
  try {
    const seed = await resolveContext({
      reader: runtime.reader,
      owner: options.owner,
      repo: options.repo,
      pr: options.pr ?? options.stackPrs[0] ?? null,
    });
    contexts =
      nonEmpty(options.stackPrs.map((number) => ({ ...seed, number }))) ??
      (options.mode === "single"
        ? [seed]
        : await discoverStack(runtime.reader, seed));
  } catch (error) {
    if (!(error instanceof WatcherQueryError)) throw error;
    const verdict = statusQueryVerdict(
      verdictFactory(runtime.clock, options.mode),
      1,
      error.failure
    );
    runtime.stdout(render(verdict));
    return verdict.exitCode;
  }
  const dependencies = { reader: runtime.reader, clock: runtime.clock, emit };
  const verdict =
    options.mode === "queued-stack" && !options.statusOnly
      ? await runQueued({ dependencies, contexts, options: options.polling })
      : await runSimple({
          dependencies,
          contexts,
          mode: options.mode,
          statusOnly: options.statusOnly,
          options: options.polling,
        });
  runtime.stdout(render(verdict));
  return verdict.exitCode;
}
