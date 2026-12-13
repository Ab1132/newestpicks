'use strict';
// Resolve country from Vercel's request metadata without storing or exposing IPs.
module.exports = function(req,res) {
  res.setHeader('Cache-Control','private, no-store, max-age=0');
  res.setHeader('Vary','X-Vercel-IP-Country');
  if(req.method !== 'GET') { res.setHeader('Allow','GET'); return res.status(405).json({error:'method_not_allowed'}); }
  const raw = req.headers['x-vercel-ip-country'];
  const country = typeof raw === 'string' && /^[A-Z]{2}$/.test(raw) && !['XX','ZZ'].includes(raw) ? raw : null;
  return res.status(200).json({country,market:country==='BR'?'br':country?'us':null});
};
