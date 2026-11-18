// Live check of what a CLIENT is sent for a sealed Pokemon capsule, over the real protocol (a mineflayer bot against a dev server).
//
// A sealed capsule is a Polymer item on the server (ascensiondungeons:capsule_<tier>); the point of Polymer is that a client with nothing
// installed is sent a vanilla netherite scrap carrying the tier's custom model number, which the resource pack draws as the lab tank.
// The server's own tests cannot see that rewrite; this bot can, because it only knows vanilla items: if the server leaked the real id the
// bot could not name the item at all.
//
// How to run (the bot library cannot parse Cobblemon's packets, so the server runs without Cobblemon):
//   1. npm install mineflayer@4 in some folder; copy this file there.
//   2. In build.gradle, temporarily change Cobblemon's `modImplementation` to `modCompileOnly` (do not commit that).
//   3. run/server.properties: online-mode=false, enforce-secure-profile=false. run/ops.json: op "RunBot"
//      (offline UUID 221e52a3-45e9-3caa-ab49-a8d5537a85c0, level 4). run/eula.txt: eula=true.
//   4. ./gradlew runServer -PwithPolymer -PcobbleRaidsJar=<CobbleRaids jar>      (without -PwithPolymer it checks the fallback)
//   5. node capsule_bot.js [polymer|fallback]   (prints PASS/FAIL lines and "N/N passed", then stops the server)
const mineflayer = require('mineflayer');
const sleep = ms => new Promise(r => setTimeout(r, ms));
const mode = process.argv[2] || 'polymer';           // both modes send the same thing to a client; the mode only labels the run
const results = [];
function check(name, ok, detail) { results.push(ok); console.log((ok ? 'PASS ' : 'FAIL ') + name + (detail ? '  -> ' + String(detail).slice(0, 300) : '')); }

const bot = mineflayer.createBot({ host: '127.0.0.1', port: 25565, username: 'RunBot', version: '1.21.1' });
const log = [];
bot.on('message', m => log.push(m.toString()));
bot.on('kicked', r => console.log('KICKED', JSON.stringify(r).slice(0, 200)));
bot.on('error', e => console.log('ERROR', e && e.message));
// With Polymer the server asks each joining client for a pack it hosts itself; like a real client, answer it, or joining never finishes.
let packRequests = 0;
bot.on('resourcePack', () => { packRequests++; bot.acceptResourcePack(); });

// Everything the client holds that is a capsule: the netherite scrap, as the vanilla client would be told.
const held = () => bot.inventory.slots.filter(i => i && i.name === 'netherite_scrap');
// One component of the item as the CLIENT holds it. (Polymer also tucks the server's whole original stack into custom_data, so a search of
// the entire item would match text a player never sees.)
const comp = (item, type) => { const c = (item.components || []).find(x => x.type === type); return c ? JSON.stringify(c.data) : ''; };

bot.once('spawn', async () => {
  try {
    await sleep(2500);
    bot.chat('/clear @s');                       // a world kept from an earlier run may hold its capsule
    await sleep(1000);
    bot.chat('/dungeon capsule give dratini pseudo hard');
    await sleep(1800);
    const sealed = held();
    check(`capsule (${mode}): a client is sent a vanilla netherite scrap, never the server's own item id`, sealed.length === 1, sealed.length + ' scrap(s); gave: ' + log.slice(-2).join(' | '));
    const s = sealed[0];
    if (s) {
      check(`capsule (${mode}): it carries the Pseudo-legendary tank's model number 9203`, comp(s, 'custom_model_data') === '9203', comp(s, 'custom_model_data'));
      const lore = comp(s, 'lore'), name = comp(s, 'custom_name');
      const named = /Dratini/.test(name), warned = /At risk/.test(lore), graded = /Rare or better/.test(lore);
      check(`capsule (${mode}): the name and the at-risk tooltip reach the client`, named && warned && graded, `name ${named}, at-risk ${warned}, rarity ${graded}`);
      if (!(named && warned && graded)) console.log('LORE ' + lore.slice(0, 1500));
    }
    bot.chat('/dungeon capsule bank');
    await sleep(1500);
    const cleared = held();
    const after = cleared[0] ? comp(cleared[0], 'lore') : '';
    check(`capsule (${mode}): banked, the same capsule says it can be released`, cleared.length === 1 && /Right-click to release Dratini/.test(after) && !/At risk/.test(after),
      cleared.length ? after.slice(0, 160) : 'no capsule');
  } catch (e) { console.log('SCENARIO ERROR', e); results.push(false); }
  const failed = results.filter(x => !x).length;
  if (failed) console.log('CHAT SEEN: ' + JSON.stringify(log.slice(-6)));
  console.log(`\n${results.length - failed}/${results.length} passed`);
  if (process.env.STOP_SERVER) { bot.chat('/stop'); await sleep(2000); }
  process.exit(failed ? 1 : 0);
});
setTimeout(() => { console.log('TIMEOUT'); process.exit(2); }, 120000);
