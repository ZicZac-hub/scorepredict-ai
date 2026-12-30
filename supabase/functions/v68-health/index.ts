// How the private archive's copy of V68 is doing: counts and times alone, for the "Database health" part of the V68 page.
// It takes no input, gives out no record and no error text, and cannot write. The database address is Supabase's own secret.
import postgres from "npm:postgres@3.4.5";

const sql = postgres(Deno.env.get("SUPABASE_DB_URL")!, { max: 1, idle_timeout: 5, connect_timeout: 8, prepare: false });
const answer = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json", "cache-control": "public, max-age=60" } });

Deno.serve(async (request: Request) => {
  if (request.method !== "GET") return answer({ state: "only GET" }, 405);
  try {
    const [row] = await sql`select ziczac_archive.v68_health() as health`;
    return answer(row.health);
  } catch (_) {
    return answer({ state: "the database did not answer" }, 503);
  }
});
