const crypto = require("node:crypto");
const { put } = require("@vercel/blob");

function safeEqual(a,b) {
  const x=Buffer.from(a||""), y=Buffer.from(b||"");
  return x.length===y.length && crypto.timingSafeEqual(x,y);
}
function readCookie(req,name) {
  const raw=req.headers.cookie||"";
  const item=raw.split(";").map(s=>s.trim()).find(s=>s.startsWith(name+"="));
  return item ? decodeURIComponent(item.slice(name.length+1)) : "";
}
function sign(value) {
  return crypto.createHmac("sha256",(process.env.X_OAUTH_STATE_SECRET_ENC || process.env.X_OAUTH_STATE_SECRET)).update(value).digest("base64url");
}
module.exports = async function handler(req,res) {
  if (req.method!=="GET") return res.status(405).send("Method not allowed.");
  res.setHeader("Cache-Control","no-store");
  const clear="np_x_oauth=; Path=/api/x/callback; HttpOnly; Secure; SameSite=Lax; Max-Age=0";
  const {code,state,error}=req.query||{};
  if (error) { res.setHeader("Set-Cookie",clear); return res.status(400).send("X authorization was not completed: "+String(error).slice(0,100)); }
  try {
    const cookie=readCookie(req,"np_x_oauth");
    const [payload,signature]=cookie.split(".");
    if (!payload || !signature || !safeEqual(signature,sign(payload))) throw new Error("Invalid OAuth session cookie.");
    const pending=JSON.parse(Buffer.from(payload,"base64url").toString("utf8"));
    if (!state || !safeEqual(state,pending.state) || Date.now()-pending.createdAt>10*60*1000) throw new Error("OAuth state expired or did not match.");
    if (!code) throw new Error("Missing authorization code.");
    const body=new URLSearchParams({grant_type:"authorization_code",code,redirect_uri:process.env.X_OAUTH_REDIRECT_URI,code_verifier:pending.verifier});
    const auth=Buffer.from(process.env.X_OAUTH_CLIENT_ID+":"+process.env.X_OAUTH_CLIENT_SECRET).toString("base64");
    const tokenResponse=await fetch("https://api.x.com/2/oauth2/token",{method:"POST",headers:{"Content-Type":"application/x-www-form-urlencoded","Authorization":"Basic "+auth},body});
    const tokens=await tokenResponse.json();
    if(!tokenResponse.ok || !tokens.access_token) throw new Error("X token exchange failed: "+JSON.stringify(tokens).slice(0,400));
    const profileResponse=await fetch("https://api.x.com/2/users/me?user.fields=username,name",{headers:{Authorization:"Bearer "+tokens.access_token}});
    const profile=await profileResponse.json();
    if(!profileResponse.ok || !profile.data?.id) throw new Error("Could not verify the authorized X profile.");
    const record={connected:true,connectedAt:new Date().toISOString(),user:{id:profile.data.id,username:profile.data.username,name:profile.data.name},tokens};
    await put("x-oauth/account.json",JSON.stringify(record),{access:"private",addRandomSuffix:false,allowOverwrite:true,token:process.env.BLOB_READ_WRITE_TOKEN,contentType:"application/json"});
    res.setHeader("Set-Cookie",clear);
    return res.status(200).send("<!doctype html><meta charset=utf-8><title>NewestPicks X connected</title><main style='font:16px system-ui;max-width:640px;margin:12vh auto;padding:24px'><h1>X connected</h1><p>Authorized account: @"+String(profile.data.username).replace(/[<>&"]/g,"")+"</p><p>Your tokens are stored in private Vercel Blob storage. You can close this tab. Posting is not enabled automatically.</p></main>");
  } catch(e) {
    res.setHeader("Set-Cookie",clear);
    return res.status(400).send("X connection failed. "+String(e.message||e).slice(0,350));
  }
};
