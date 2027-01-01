/**
 * ReadAnyDoc as a parser in Parse Judge (https://github.com/reductoai/parsejudge), Reducto's open-source benchmark
 * that scores parsers on your own documents with a blind AI judge.
 *
 * Parse Judge takes extra parsers as plugins, in a copy you run yourself:
 *
 *   1. readanydoc serve                                  (with ANTHROPIC_API_KEY set; listens on port 8000)
 *   2. in your Parse Judge clone, replace packages/core/src/plugins.ts with this file
 *   3. add to apps/api/.dev.vars:  READANYDOC_URL=http://localhost:8000
 *                                  READANYDOC_API_KEY=none        (or the key your server asks for)
 *   4. start Parse Judge as its README says, and pick "ReadAnyDoc" on the upload page
 *
 * Parse Judge sends every parser the same picture of each page, so ReadAnyDoc reads each page as a scan here and
 * cannot use the text inside the PDF. The cost shown is the model's list price for the tokens used.
 */
import { Effect, Option, Schema } from "effect";
import { HttpClientRequest } from "effect/http";
import { decodeBody, sendJson } from "./http.ts";
import { joinNonEmpty, number, record } from "./json.ts";
import type { Plugin } from "./plugin.ts";
import { type Credentials, credential, failure, jobFailure, type ProviderAdapter, pending } from "./provider.ts";

const ID = "readanydoc";
const RUNNING = new Set(["Idle", "Pending", "InProgress", "Completing"]);
/** USD per 1M tokens (input, output), by model family: the same list as readanydoc/readers/usage.py. */
const PRICES: ReadonlyArray<readonly [string, number, number]> = [
  ["haiku", 0.1, 0.5],
  ["sonnet", 2, 10],
  ["opus", 4, 20],
];

const Created = Schema.Struct({ job_id: Schema.String });
const Job = Schema.Struct({ status: Schema.String, reason: Schema.optional(Schema.NullOr(Schema.String)) });
const Parsed = Schema.Struct({
  result: Schema.Struct({
    warnings: Schema.optional(Schema.NullOr(Schema.Array(Schema.String))),
    result: Schema.Struct({ chunks: Schema.Array(Schema.Struct({ content: Schema.String })) }),
  }),
});

/** Undefined when a model has no listed price, e.g. one you host yourself. */
export const costUsd = (usage: unknown): number | undefined => {
  const models = Object.entries(record(record(record(usage).model_usage).models));
  if (models.length === 0) return undefined;
  let usd = 0;
  for (const [name, used] of models) {
    const price = PRICES.find(([family]) => name.toLowerCase().includes(family));
    if (price === undefined) return undefined;
    usd += ((number(record(used).input_tokens) ?? 0) * price[1] + (number(record(used).output_tokens) ?? 0) * price[2]) / 1e6;
  }
  return usd;
};

const send = Effect.fn("readanydoc.send")(function* (
  credentials: Credentials,
  build: (url: string) => HttpClientRequest.HttpClientRequest,
) {
  const url = yield* credential(ID, credentials, "READANYDOC_URL");
  const key = yield* credential(ID, credentials, "READANYDOC_API_KEY");
  return (yield* sendJson(ID, build(url.replace(/\/+$/, "")).pipe(HttpClientRequest.bearerToken(key)))).body;
});

export const readanydoc: ProviderAdapter = {
  id: ID,
  credentialKeys: ["READANYDOC_URL", "READANYDOC_API_KEY"],
  maxConcurrency: 4,
  submit: Effect.fn("readanydoc.submit")(function* (page, config, credentials) {
    const body = yield* send(credentials, (url) =>
      HttpClientRequest.post(`${url}/parse_async`).pipe(
        HttpClientRequest.bodyJsonUnsafe({ ...config, input: page.imageUrl }),
      ),
    );
    return pending((yield* decodeBody(ID, Created, body)).job_id);
  }),
  poll: Effect.fn("readanydoc.poll")(function* (job, credentials) {
    const body = yield* send(credentials, (url) => HttpClientRequest.get(`${url}/job/${job}`));
    const { status, reason } = yield* decodeBody(ID, Job, body);
    if (RUNNING.has(status)) return Option.none();
    if (status !== "Completed") return yield* jobFailure(ID, status, reason);
    const { result } = yield* decodeBody(ID, Parsed, body);
    const markdown = joinNonEmpty(result.result.chunks.map((chunk) => chunk.content));
    // A page the model could not be asked about (no key, no credit) comes back as completed but empty.
    // Report that as an error, so the judge does not score it as a bad read.
    const unread = result.warnings?.some((warning) => warning.includes("gave no usable output"));
    if (markdown.trim() === "" && unread) return yield* failure(ID, result.warnings?.join("; ").slice(0, 500) ?? "page not read");
    const usd = costUsd(record(record(body).result).usage);
    return Option.some({
      markdown,
      raw: record(body).result,
      ...(usd === undefined ? {} : { reportedCost: { usd, source: "provider" as const } }),
    });
  }),
};

export const plugins: ReadonlyArray<Plugin> = [
  {
    providers: [readanydoc],
    presets: [
      {
        id: "readanydoc",
        provider: ID,
        label: "ReadAnyDoc",
        mode: "Claude Haiku 5.5",
        config: { formatting: { merge_tables: false } },
        /** Used only when the server reports no tokens. */
        listPriceUsdPerPage: 0.005,
        hosted: true,
      },
    ],
  },
];
