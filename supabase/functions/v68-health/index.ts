// How the private archive's copy of V68 is doing: counts and times alone, for the "Database health" part of the V68 page.
// It answers one caller: a job of this repository's main branch, proved by the short-lived identity that GitHub signs for it.
// So no password or key is stored anywhere. It takes no input, gives out no record and no error text, and cannot write.
import { createRemoteJWKSet, jwtVerify } from "npm:jose@5.9.6";
import postgres from "npm:postgres@3.4.5";

const ISSUER = "https://token.actions.githubusercontent.com";
const REPOSITORY = "1450733753";                    // ZicZac-hub/scorepredict-ai, by its number: a name could be taken over
const keys = createRemoteJWKSet(new URL(ISSUER + "/.well-known/jwks"));
const sql = postgres(Deno.env.get("SUPABASE_DB_URL")!, { max: 1, idle_timeout: 5, connect_timeout: 8, prepare: false });
const answer = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json", "cache-control": "no-store" } });

async function known(request: Request): Promise<boolean> {
  const token = (request.headers.get("authorization") ?? "").replace(/^Bearer /, "");
  if (!token) return false;
  try {
    const { payload } = await jwtVerify(token, keys, { issuer: ISSUER, audience: "v68-health", algorithms: ["RS256"] });
    return payload.repository_id === REPOSITORY && payload.ref === "refs/heads/main";
  } catch (_) {
    return false;
  }
}

Deno.serve(async (request: Request) => {
  if (request.method !== "GET") return answer({ state: "only GET" }, 405);
  if (!await known(request)) return answer({ state: "not allowed" }, 401);
  try {
    const [row] = await sql`select ziczac_archive.v68_health() as health`;
    return answer(row.health);
  } catch (_) {
    return answer({ state: "the database did not answer" }, 503);
  }
});
