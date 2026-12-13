const crypto = require("node:crypto");
const { put } = require("@vercel/blob");

const REDIRECT_URI = process.env.X_OAUTH_REDIRECT_URI;
const SCOPES = ["tweet.read", "tweet.write", "users.read", "offline.access", "media.write"];

function unauthorized(res) {
  res.setHeader("WWW-Authenticate", 'Basic realm="NewestPicks X connection"');
  return res.status(401).send("Authentication required.");
}
function isAdmin(req) {
  const header = req.headers.authorization || "";
  if (!header.startsWith("Basic ")) return false;
  let pair;
  try { pair = Buffer.from(header.slice(6), "base64").toString("utf8"); } catch { return false; }
  const i = pair.indexOf(":");
  if (i < 0) return false;
  const user = pair.slice(0, i), pass = pair.slice(i + 1);
  const a = Buffer.from(user), b = Buffer.from(process.env.X_CONNECT_USER || "");
  const c = Buffer.from(pass), d = Buffer.from(process.env.X_CONNECT_PASSWORD || "");
  return a.length === b.length && c.length === d.length &&
    crypto.timingSafeEqual(a,b) && crypto.timingSafeEqual(c,d);
}
function sign(value) {
  return crypto.createHmac("sha256", process.env.X_OAUTH_STATE_SECRET).update(value).digest("base64url");
}
module.exports = async function handler(req,res) {
  if (req.method !== "GET") return res.status(405).send("Method not allowed.");
  if (!isAdmin(req)) return unauthorized(res);
  const required = ["X_OAUTH_CLIENT_ID","X_OAUTH_STATE_SECRET","X_OAUTH_REDIRECT_URI","BLOB_READ_WRITE_TOKEN","X_CONNECT_USER","X_CONNECT_PASSWORD"];
  if (required.some(k => !process.env[k])) return res.status(503).send("X OAuth service is not fully configured. Check Vercel environment variables.");
  const state = crypto.randomBytes(32).toString("base64url");
  const verifier = crypto.randomBytes(48).toString("base64url");
  const challenge = crypto.createHash("sha256").update(verifier).digest("base64url");
  const payload = Buffer.from(JSON.stringify({state,verifier,createdAt:Date.now()})).toString("base64url");
  const cookieValue = payload + "." + sign(payload);
  try {
    await put("x-oauth/pending.json", JSON.stringify({state,verifier,createdAt:Date.now()}), {
      access:"private", addRandomSuffix:false, allowOverwrite:true, token:process.env.BLOB_READ_WRITE_TOKEN,
      contentType:"application/json"
    });
  } catch (e) { return res.status(500).send("Could not store the secure OAuth session. Check private Blob configuration."); }
  const url = new URL("https://x.com/i/oauth2/authorize");
  url.searchParams.set("response_type","code");
  url.searchParams.set("client_id",process.env.X_OAUTH_CLIENT_ID);
  url.searchParams.set("redirect_uri",REDIRECT_URI);
  url.searchParams.set("scope",SCOPES.join(" "));
  url.searchParams.set("state",state);
  url.searchParams.set("code_challenge",challenge);
  url.searchParams.set("code_challenge_method","S256");
  res.setHeader("Set-Cookie", "np_x_oauth="+cookieValue+"; Path=/api/x/callback; HttpOnly; Secure; SameSite=Lax; Max-Age=600");
  res.setHeader("Cache-Control","no-store");
  return res.redirect(302,url.toString());
};
