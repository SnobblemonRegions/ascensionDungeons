// Joins as <name>, then logs every parse error with the failing packet's id/name and a hex head. Usage: node bot_debug.js PlayerOne 25583
const mineflayer = require('mineflayer');
const [, , name, port] = process.argv;
const bot = mineflayer.createBot({ host: '127.0.0.1', port: Number(port), username: name, version: '1.21.1', auth: 'offline', hideErrors: false, checkTimeoutInterval: 900000, customPackets: { '1.21': { play: { toClient: { types: { packet_advancements: ['container', [{ name: 'raw', type: 'restBuffer' }]] } } } } } });
const mcData = require('minecraft-data')('1.21.1');
bot._client.on('error', (e) => {
  let info = '';
  if (e.buffer) { const id = e.buffer[0]; const names = Object.entries(mcData.protocol.play.toClient.types.packet[1][0].type[1].mappings).find(([k]) => parseInt(k) === id); info = ' id=0x' + id.toString(16) + ' name=' + (names ? names[1] : '?') + ' len=' + e.buffer.length + ' head=' + e.buffer.slice(0, 40).toString('hex'); }
  console.log('PARSE_ERROR ' + e.message + info);
});
bot._client.on('end', (r) => console.log('END ' + r));
bot.on('kicked', (r) => console.log('KICKED ' + JSON.stringify(r)));
bot.on('spawn', () => console.log('SPAWN'));
bot.on('messagestr', (m) => { if (/entered|stirs/.test(m)) console.log('CHAT ' + m); });
setTimeout(() => { console.log('DONE'); process.exit(0); }, Number(process.argv[4] || 60000));
