const assert = require('node:assert/strict')
const dgram = require('node:dgram')
const net = require('node:net')
const { once } = require('node:events')
const { after, before, test } = require('node:test')

const { knockApp } = require('../src/app')

let api, base, tcpServer, openTcp, closedTcp, udpServer, openUdp, silentUdpServer, silentUdp

before(async () => {
  api = knockApp.listen(0, '127.0.0.1')
  await once(api, 'listening')
  base = `http://127.0.0.1:${api.address().port}`

  tcpServer = net.createServer((socket) => socket.end()).listen(0, '127.0.0.1')
  await once(tcpServer, 'listening')
  openTcp = tcpServer.address().port

  const unused = net.createServer().listen(0, '127.0.0.1')
  await once(unused, 'listening')
  closedTcp = unused.address().port
  unused.close()

  udpServer = dgram.createSocket('udp4')
  udpServer.on('message', (msg, from) => udpServer.send('PONG', from.port, from.address))
  udpServer.bind(0, '127.0.0.1')
  await once(udpServer, 'listening')
  openUdp = udpServer.address().port

  silentUdpServer = dgram.createSocket('udp4').bind(0, '127.0.0.1')
  await once(silentUdpServer, 'listening')
  silentUdp = silentUdpServer.address().port
})

after(() => {
  api.close()
  tcpServer.close()
  udpServer.close()
  silentUdpServer.close()
})

function post(body, path = '/v2/knock') {
  return fetch(base + path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: typeof body === 'string' ? body : JSON.stringify(body)
  })
}

async function assertError(res, status, code) {
  assert.equal(res.status, status)
  assert.equal((await res.json()).error.code, code)
}

test('v2 reports the status of each port, once per port', async () => {
  const res = await post({ tcp: [openTcp, closedTcp, openTcp], udp: [openUdp, silentUdp] })

  assert.equal(res.status, 200)
  assert.deepEqual(await res.json(), {
    ip: '127.0.0.1',
    results: [
      { protocol: 'tcp', port: openTcp, status: 'open' },
      { protocol: 'tcp', port: closedTcp, status: 'refused' },
      { protocol: 'udp', port: openUdp, status: 'open' },
      { protocol: 'udp', port: silentUdp, status: 'no_response' }
    ]
  })
})

test('v2 rejects invalid requests', async () => {
  await assertError(await post('{'), 400, 'INVALID_BODY')
  await assertError(await post({}), 400, 'INVALID_BODY')
  await assertError(await post({ tcp: 80 }), 400, 'INVALID_BODY')
  await assertError(await post({ tcp: null, udp: [53] }), 400, 'INVALID_BODY')
  await assertError(await post({ tcp: [0] }), 400, 'INVALID_PORT')
  await assertError(await post({ udp: ['80'] }), 400, 'INVALID_PORT')
  await assertError(await post({ tcp: Array(65).fill(1), udp: Array(64).fill(1) }), 400, 'TOO_MANY_PORTS')
  await assertError(await post({ tcp: [80] }, '/v2/nope'), 404, 'NOT_FOUND')
})

test('v1 keeps its status codes and bodies', async () => {
  const get = (path) => fetch(base + path)

  assert.equal((await get(`/knock/tcp/${openTcp}`)).status, 200)
  assert.equal((await get(`/knock/udp/${openUdp}`)).status, 200)

  const closed = await get(`/knock/tcp/${closedTcp}`)
  assert.equal(closed.status, 444)
  assert.deepEqual(await closed.json(), { message: 'PORT_KNOCKED_SUCCESSFULLY' })

  assert.equal((await (await get('/knock/tcp/abc')).json()).error, 'INVALID_PARAMETERS')
  assert.equal((await (await get('/knock/tcp/70000')).json()).error, 'INVALID_PORT')
  assert.deepEqual(await (await get('/nope')).json(), { error: 'Not found' })
})

test('health reports the version', async () => {
  const res = await fetch(`${base}/health`)

  assert.equal(res.status, 200)
  assert.deepEqual(await res.json(), { status: 'ok', version: require('../package.json').version })
})

// Last: it uses up the quota shared by every test in this file.
test('rate limit applies to both versions, each in its own format', async () => {
  for (let i = 0; i < 20; i++) await fetch(`${base}/nope`)

  await assertError(await post({ tcp: [openTcp] }), 429, 'RATE_LIMITED')

  const v1 = await fetch(`${base}/knock/tcp/${openTcp}`)
  assert.equal(v1.status, 429)
  assert.deepEqual(await v1.json(), { error: 'Too many requests, please try again later.' })
})
